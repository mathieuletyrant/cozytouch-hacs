"""Calendars for Atlantic Cozytouch integration."""

from __future__ import annotations

from datetime import datetime, time, timedelta
import logging
import re
from typing import Any

from homeassistant.components.calendar import (
    CalendarEntity,
    CalendarEntityFeature,
    CalendarEvent,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from ..account.const import UNIQUE_ID_PREFIX
from ..account.entry import CozytouchConfigEntry
from .const import (
    HOT_WATER_RANGES,
    PROGRAM_BLOCKS,
    PROGRAM_DAYS,
    WRITABLE_PROGRAM_BLOCKS,
    period_programs,
)
from .hub import CozytouchDeviceEntity, Hub
from .program import (
    OCCUPANCY_DAYS,
    OccupancyWeek,
    RangeWeek,
    build_matrix,
    held_program,
    in_charge_at,
    occupancy_levels,
    parse_occupancy,
    parse_periods,
    parse_slots,
    slot_limit,
    where_stored,
)

_LOGGER = logging.getLogger(__name__)

# How far either side of now to look when answering "what is running", which
# is a day each way rather than from midnight. See docs/decisions.md.
CURRENT_EVENT_WINDOW = timedelta(days=1)


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a calendar per weekly program a device holds."""
    for subentry_id in config_entry.subentries:
        hub = config_entry.runtime_data.hubs[subentry_id]

        calendars = [
            CozytouchProgramCalendar(
                coordinator=hub,
                subentry_id=subentry_id,
                program=program,
                first=first,
            )
            for program, first in (
                (program, where_stored(hub, program))
                for program in PROGRAM_BLOCKS
            )
            if first is not None
        ]

        # A program already held as setpoints keeps its calendar ; no device
        # has been seen holding both shapes.
        held = {calendar._program for calendar in calendars}
        calendars += [
            CozytouchPeriodCalendar(
                coordinator=hub,
                subentry_id=subentry_id,
                program=program,
                zone=zone,
                week=week,
            )
            for program, zone, week in period_programs(
                lambda capabilityId, hub=hub: hub.get_capability_value(
                    capabilityId, None
                )
            )
            if not (zone == 1 and program in held)
        ]

        if isinstance(held_program(hub, "heating"), OccupancyWeek):
            calendars.append(
                CozytouchOccupancyCalendar(coordinator=hub, subentry_id=subentry_id)
            )

        if held_program(hub, HOT_WATER_RANGES):
            calendars.append(
                CozytouchRangeCalendar(coordinator=hub, subentry_id=subentry_id)
            )

        if calendars:
            async_add_entities(calendars, True, config_subentry_id=subentry_id)


def _temperature_of(summary: str | None) -> float:
    """The setpoint somebody typed as an event title, however they spelt it."""
    try:
        return float(re.sub(r"[^0-9.,-]", "", summary or "").replace(",", "."))
    except ValueError:
        raise HomeAssistantError(
            f"{summary!r} carries no temperature: name the event after the "
            "setpoint it holds, for instance '19 °C'"
        ) from None


class CozytouchProgramCalendar(CozytouchDeviceEntity, CalendarEntity):
    """A weekly program, as the week it actually is.

    Editable where the device lets it be written : an event is one slot, and
    every edit lands on that weekday for good, since the week repeats. See
    docs/decisions.md.
    """

    def __init__(
        self,
        coordinator: Hub,
        subentry_id: str,
        program: str,
        first: int,
    ) -> None:
        """Initialize a program calendar."""
        super().__init__(coordinator, subentry_id)

        self._program = program
        self._first_capability = first
        # The service's words for these blocks, so one vocabulary covers all
        # three. See docs/decisions.md.
        self._attr_translation_key = f"{program}_program"
        self._attr_unique_id = f"{UNIQUE_ID_PREFIX}_{subentry_id}_{program}_program"

        if program in WRITABLE_PROGRAM_BLOCKS:
            self._attr_supported_features = (
                CalendarEntityFeature.CREATE_EVENT
                | CalendarEntityFeature.DELETE_EVENT
                | CalendarEntityFeature.UPDATE_EVENT
            )

    @property
    def event(self) -> CalendarEvent | None:
        """The setpoint the program is holding right now."""
        now = dt_util.now()
        window = self._events_between(
            now - CURRENT_EVENT_WINDOW, now + CURRENT_EVENT_WINDOW
        )
        for event in window:
            if event.start <= now < event.end:
                return event

        return None

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Every setpoint the program holds between two dates."""
        return self._events_between(start_date, end_date)

    def _events_between(
        self, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Expand the seven stored days over a range of real dates.

        Each slot becomes an event running until the next one, the last of a
        day until the next day's first. Local time throughout. See
        docs/decisions.md.
        """
        zone = dt_util.DEFAULT_TIME_ZONE
        # A day before the range, whose last slot may run into it.
        day = dt_util.as_local(start_date).date() - timedelta(days=1)
        last = dt_util.as_local(end_date).date()

        # Once, not once per date : a card can ask for a year.
        programs = [self._slots_for(weekday) for weekday in range(7)]

        events: list[CalendarEvent] = []
        while day <= last:
            slots = programs[day.weekday()]
            for index, slot in enumerate(slots):
                start = datetime.combine(day, slot["time"], tzinfo=zone)

                if index + 1 < len(slots):
                    end = datetime.combine(day, slots[index + 1]["time"], tzinfo=zone)
                else:
                    # Held until the next day's first slot. See
                    # docs/decisions.md.
                    following = programs[(day.weekday() + 1) % 7]
                    end = datetime.combine(
                        day + timedelta(days=1),
                        following[0]["time"] if following else time(0, 0),
                        tzinfo=zone,
                    )

                # Overlapping, not contained. See docs/decisions.md.
                if end > start_date and start < end_date:
                    events.append(
                        CalendarEvent(
                            start=start,
                            end=end,
                            summary=self._summary(slot),
                            uid=self._uid(day.weekday(), slot["time"]),
                        )
                    )

            day += timedelta(days=1)

        return events

    def _summary(self, slot: dict) -> str:
        """What an event is called, which is what its slot asks for."""
        return f"{slot['temperature']:g} °C"

    def _slots_for(self, weekday: int) -> list[dict]:
        """One day's slots, in time order, as times rather than strings."""
        capabilityId = self._first_capability + weekday
        stored = self.coordinator.get_capability_value(capabilityId, None)

        slots = []
        for slot in parse_slots(stored, capabilityId):
            try:
                hours, minutes = (int(part) for part in slot["time"].split(":"))
                slots.append(
                    {
                        "time": time(hours, minutes),
                        # A float here so a string setpoint raises here and
                        # not in the summary. See docs/decisions.md.
                        "temperature": float(slot["temperature"]),
                    }
                )
            except (TypeError, ValueError):
                # Dropped, so the rest of the day still renders.
                _LOGGER.debug(
                    "Unusable slot in program %s: %s", self._program, slot
                )

        return sorted(slots, key=lambda slot: slot["time"])

    def _carried_into(self, weekday: int) -> float | None:
        """What the previous day ends on, which holds before this one's first slot."""
        previous = self._slots_for((weekday - 1) % 7)
        return previous[-1]["temperature"] if previous else None

    def _uid(self, weekday: int, start: time) -> str:
        """Which slot an event is, which is a weekday and a start time."""
        return f"{self._program}-{weekday}-{start.hour * 60 + start.minute}"

    def _slot_of(self, uid: str) -> tuple[int, time]:
        """Read a uid back, refusing one this calendar did not write."""
        try:
            program, weekday, minute = uid.rsplit("-", 2)
            if program != self._program:
                raise ValueError
            hours, minutes = divmod(int(minute), 60)
            return int(weekday), time(hours, minutes)
        except ValueError:
            raise HomeAssistantError(
                f"{uid} is not a slot of the {self._program} program"
            ) from None

    async def async_create_event(self, **kwargs: Any) -> None:
        """Add a slot, and restore what ran after it at the event's end."""
        start = dt_util.as_local(kwargs["dtstart"])
        end = dt_util.as_local(kwargs["dtend"])
        temperature = _temperature_of(kwargs.get("summary"))

        weekday = start.weekday()
        stored = self._slots_for(weekday)
        # Read before the edit : it is what the day held where this event
        # stops, and what the next slot has to put back.
        after = in_charge_at(stored, end.time(), self._carried_into(weekday))

        slots = [slot for slot in stored if slot["time"] != start.time()]
        slots.append({"time": start.time(), "temperature": temperature})

        # An event ending mid-day means the drawn block ends there; midnight
        # or the next day means it runs to the end of the day, which is what
        # the last slot already does.
        ends_today = end.date() == start.date() and end.time() != time(0, 0)
        if (
            ends_today
            and after is not None
            and end.time() > start.time()
            and not any(slot["time"] == end.time() for slot in slots)
        ):
            slots.append({"time": end.time(), "temperature": after})

        await self._write(weekday, slots)

    async def async_delete_event(
        self,
        uid: str,
        recurrence_id: str | None = None,
        recurrence_range: str | None = None,
    ) -> None:
        """Drop a slot. A day keeps at least one. See docs/decisions.md."""
        weekday, start = self._slot_of(uid)
        slots = [
            slot for slot in self._slots_for(weekday) if slot["time"] != start
        ]
        if not slots:
            raise HomeAssistantError(
                "This is the day's only slot; change its temperature rather "
                "than deleting it"
            )
        await self._write(weekday, slots)

    async def async_update_event(
        self,
        uid: str,
        event: dict[str, Any],
        recurrence_id: str | None = None,
        recurrence_range: str | None = None,
    ) -> None:
        """Rewrite a slot, moving it off its old day first when it moved."""
        weekday, start = self._slot_of(uid)
        moved = dt_util.as_local(event["dtstart"])

        if (moved.weekday(), moved.time().replace(second=0, microsecond=0)) != (
            weekday,
            start,
        ):
            await self.async_delete_event(uid)

        await self.async_create_event(**event)

    async def _write(self, weekday: int, slots: list[dict]) -> None:
        """Store one day, refusing what the device would not hold."""
        limit = slot_limit(self.coordinator)
        if len(slots) > limit:
            raise HomeAssistantError(
                f"This device holds {limit} slots a day at most, "
                f"{len(slots)} would be written"
            )

        capabilityId = self._first_capability + weekday
        # build_matrix is set_schedule's, checks included : at least one
        # slot, no two at the same time.
        matrix = build_matrix(slots, self._first_capability)
        await self.coordinator.write([(capabilityId, matrix)])


class CozytouchOccupancyCalendar(CozytouchProgramCalendar):
    """A week of occupancy states, each drawn with the setpoint it stands for.

    Read-only : an event's title is a state and a temperature, and only the
    state is the program's. set_schedule and the card write it. See
    docs/decisions.md, *issue #278*.
    """

    def __init__(self, coordinator: Hub, subentry_id: str) -> None:
        """Initialize an occupancy calendar."""
        super().__init__(coordinator, subentry_id, "heating", OCCUPANCY_DAYS[0])
        self._attr_supported_features = CalendarEntityFeature(0)

    def _summary(self, slot: dict) -> str:
        state = slot["state"].replace("_", " ").capitalize()
        if slot["temperature"] is None:
            return state

        return f"{state} · {slot['temperature']:g} °C"

    def _slots_for(self, weekday: int) -> list[dict]:
        stored = self.coordinator.get_capability_value(OCCUPANCY_DAYS[weekday], None)
        slots = [
            {**slot, "time": time.fromisoformat(slot["time"])}
            for slot in parse_occupancy(stored, occupancy_levels(self.coordinator))
        ]
        return sorted(slots, key=lambda slot: slot["time"])


class CozytouchPeriodCalendar(CozytouchDeviceEntity, CalendarEntity):
    """A week of comfort periods, the program of the Alfea heat pumps, read-only.

    An event is a period, when the device holds its comfort setpoint ; the
    rest of the day is eco and shows as nothing. The cloud refuses every write
    to it. See docs/decisions.md, *issue #229* and *issue #236*.
    """

    _summary = "Comfort"

    def __init__(
        self,
        coordinator: Hub,
        subentry_id: str,
        program: str,
        zone: int,
        week: int,
    ) -> None:
        """Initialize a period calendar."""
        super().__init__(coordinator, subentry_id)

        self._program = program
        self._week = week
        # Zone 1 shares the setpoint calendars' key, so a heat pump's
        # heating program reads the same as anybody else's.
        key = f"{program}_program" if zone == 1 else f"{program}_program_z{zone}"
        self._key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{UNIQUE_ID_PREFIX}_{subentry_id}_{key}"

    @property
    def event(self) -> CalendarEvent | None:
        """The comfort period running now, if one is."""
        now = dt_util.now()
        for event in self._events_between(
            now - CURRENT_EVENT_WINDOW, now + CURRENT_EVENT_WINDOW
        ):
            if event.start <= now < event.end:
                return event

        return None

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Every comfort period between two dates."""
        return self._events_between(start_date, end_date)

    def _stored(self) -> dict[str, list[dict]]:
        return parse_periods(self.coordinator.get_capability_value(self._week, None))

    def _events_between(
        self, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Expand the stored week over a range of real dates, local time."""
        zone = dt_util.DEFAULT_TIME_ZONE
        week = self._stored()
        day = dt_util.as_local(start_date).date() - timedelta(days=1)
        last = dt_util.as_local(end_date).date()

        events: list[CalendarEvent] = []
        while day <= last:
            for period in week.get(PROGRAM_DAYS[day.weekday()], []):
                start_time = time.fromisoformat(period["start"])
                end_time = time.fromisoformat(period["end"])
                start = datetime.combine(day, start_time, tzinfo=zone)
                # 00:00 as an end is midnight, the end of the day.
                end = datetime.combine(
                    day + timedelta(days=1) if end_time == time(0, 0) else day,
                    end_time,
                    tzinfo=zone,
                )

                if end > start_date and start < end_date:
                    events.append(
                        CalendarEvent(
                            start=start,
                            end=end,
                            summary=self._summary,
                            uid=self._uid(day.weekday(), start_time),
                        )
                    )

            day += timedelta(days=1)

        return events

    def _uid(self, weekday: int, start: time) -> str:
        return f"{self._key}-{weekday}-{start.hour * 60 + start.minute}"


class CozytouchRangeCalendar(CozytouchPeriodCalendar):
    """The time ranges a tank may heat in, an event each, read-only.

    set_schedule and the card write them : a day has a minimum to keep, which
    an event edited alone breaks. See docs/decisions.md, *A tank's time
    ranges are written*.
    """

    _summary = "Heating allowed"

    def __init__(self, coordinator: Hub, subentry_id: str) -> None:
        """Initialize a tank's calendar."""
        super().__init__(coordinator, subentry_id, HOT_WATER_RANGES, 1, 0)
        self._key = HOT_WATER_RANGES
        self._attr_translation_key = HOT_WATER_RANGES
        self._attr_unique_id = f"{UNIQUE_ID_PREFIX}_{subentry_id}_{HOT_WATER_RANGES}"

    def _stored(self) -> dict[str, list[dict]]:
        return RangeWeek().read(self.coordinator)["periods"]

"""The weekly program of an Overkiz zone as a calendar, read-only.

See docs/decisions.md.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .. import program
from ..coordinator import OverkizCoordinator
from ..devices import is_zone, main_of
from .entity import OverkizEntity

SUMMARY = "Comfort"
# Wide enough to hold a period that started yesterday and runs to midnight.
AROUND_NOW = timedelta(days=1)


class OverkizProgramCalendar(OverkizEntity, CalendarEntity):
    """The comfort periods of the program a zone follows on one side."""

    def __init__(self, coordinator: OverkizCoordinator, url: str, side: str) -> None:
        """Bind to a zone and a side, heating or cooling."""
        super().__init__(coordinator, url, url, f"{side}_program")
        self._side = side
        self._attr_translation_key = f"{side}_program"

    def _week(self) -> program.Week:
        zone = self.device
        main = main_of(self._url, self.coordinator.data)
        if zone is None or main is None:
            return {}
        number = program.number_of(zone, main, self._side)
        return program.week_of(main, number) if number else {}

    @property
    def event(self) -> CalendarEvent | None:
        """The comfort period running now, if one is."""
        now = dt_util.now()
        for event in self._between(now - AROUND_NOW, now + AROUND_NOW):
            if event.start <= now < event.end:
                return event
        return None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Every comfort period between two dates."""
        return self._between(start_date, end_date)

    def _between(self, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        zone = dt_util.DEFAULT_TIME_ZONE
        week = self._week()
        day = dt_util.as_local(start_date).date() - timedelta(days=1)
        last = dt_util.as_local(end_date).date()

        events = []
        while day <= last:
            for period in week.get(program.DAYS[day.weekday()], []):
                starts = time.fromisoformat(period["start"])
                ends = time.fromisoformat(period["end"])
                start = datetime.combine(day, starts, tzinfo=zone)
                end = datetime.combine(
                    day + timedelta(days=1) if ends == program.MIDNIGHT else day,
                    ends,
                    tzinfo=zone,
                )
                if end > start_date and start < end_date:
                    events.append(
                        CalendarEvent(
                            start=start,
                            end=end,
                            summary=SUMMARY,
                            uid=f"{self._side}-{day.weekday()}-{period['start']}",
                        )
                    )
            day += timedelta(days=1)
        return events


def build_calendars(coordinator: OverkizCoordinator) -> list[OverkizProgramCalendar]:
    """A calendar per zone and side that follows a program."""
    return [
        OverkizProgramCalendar(coordinator, url, side)
        for url, device in coordinator.data.items()
        if is_zone(device)
        for side in program.SIDES
        if program.has_program(device, main_of(url, coordinator.data), side)
    ]

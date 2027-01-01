"""The weekly program a Magellan device holds : its shapes, read and written.

Slots are the ten `[minutes, temperature]` pairs or triplets a day stores ;
periods are the comfort periods of the devices that keep those instead ; an
occupancy week stores `[minutes, state]` and three setpoints beside it. Each
shape is a class at the end of this file, and `held_program` says which one a
device keeps. See docs/decisions.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from itertools import pairwise
import json
from typing import Any

from homeassistant.exceptions import ServiceValidationError

from .capability import read_setpoint
from .const import PROGRAM_DAYS, period_programs, program_block, stored_in

# The device always stores ten slots, unused ones being [0,0].
MAX_SLOTS = 10
EXTENDED_PROGRAM_FIRSTS = (100320, 100327)

# The device advertises how many slots a day may hold. Its encoding has never
# been confirmed against a capture, so it is only ever allowed to tighten the
# check, never to change the matrix that gets written.
SLOTS_PER_DAY_CAPABILITY = 306


def _as_time(value: time | str) -> time:
    """A slot time, however the caller holds it.

    `parse_slots` renders "HH:MM" because that is what a service response and
    the card speak; `build_matrix` and the calendar hold a `time`.
    """
    return value if isinstance(value, time) else time.fromisoformat(value)


def stores_extended(first: int) -> bool:
    """Whether a program run stores [minute, setpoint, state] triplets.

    The 100320 and 100327 runs hold the extended state of each transition ; the
    app writes a triplet there and the device refuses a pair (state 4).
    """
    return first in EXTENDED_PROGRAM_FIRSTS


def build_matrix(slots: list[dict], extended: bool = False) -> str:
    """Turn slots into the [[minutes,temperature],...] string the device stores.

    Public because calendar.py writes programs through it too, so the two
    cannot disagree about what a day may hold. `extended` adds the third,
    zero element the 100320 runs store per slot.
    """
    entries = sorted(
        (
            (slot["time"].hour * 60 + slot["time"].minute, slot["temperature"])
            for slot in slots
        ),
        key=lambda entry: entry[0],
    )

    minutes = [entry[0] for entry in entries]
    # Unreachable through the service, which requires one slot, but reachable
    # from anything else that calls this: minutes[0] below is indexed blind.
    if not minutes:
        raise ServiceValidationError("A day program needs at least one slot")

    if len(set(minutes)) != len(minutes):
        raise ServiceValidationError("Two slots share the same time")

    matrix = [
        [minute, int(temperature) if temperature == int(temperature) else temperature]
        for minute, temperature in entries
    ]
    if extended:
        matrix = [[*entry, 0] for entry in matrix]
    matrix += [[0, 0, 0] if extended else [0, 0]] * (MAX_SLOTS - len(matrix))

    return json.dumps(matrix, separators=(",", ":"))


def parse_slots(value: str | None, capabilityId: int | None = None) -> list[dict]:
    """Read a stored program back into the slots set_schedule takes.

    Public because calendar.py reads programs through it too, so the two cannot
    disagree about what a day holds. A pair of zeroes ends the day : a real
    midnight slot carries a target temperature, never 0 °C.
    """
    try:
        entries = json.loads(value)
    except (TypeError, ValueError):
        return []

    if not isinstance(entries, list):
        return []

    slots: list[dict] = []
    for entry in entries:
        if not isinstance(entry, list) or len(entry) < 2:
            continue

        minute, temperature = entry[0], read_setpoint(capabilityId, entry[1])
        if minute == 0 and temperature == 0:
            break

        hours, minutes = divmod(int(minute), 60)
        slots.append({"time": f"{hours:02d}:{minutes:02d}", "temperature": temperature})

    return slots


def parse_periods(value: str | None) -> dict[str, list[dict]]:
    """Read a week of periods back, day by day, the empty ones left out.

    The device stores `[{"monday": [{"start": "06:00","end": "22:00"}, ...]},
    ...]`, three periods a day, an unused one being 00:00 to 00:00. A period
    ending at 00:00 runs to midnight. Whatever cannot be read is dropped, so
    one bad day does not take the week with it.
    """
    try:
        entries = json.loads(value)
    except (TypeError, ValueError):
        return {}

    if not isinstance(entries, list):
        return {}

    week: dict[str, list[dict]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue

        for day, periods in entry.items():
            if day not in PROGRAM_DAYS or not isinstance(periods, list):
                continue

            kept = []
            for period in periods:
                try:
                    start = time.fromisoformat(period["start"])
                    end = time.fromisoformat(period["end"])
                except (KeyError, TypeError, ValueError):
                    continue

                if start != end:
                    kept.append({"start": f"{start:%H:%M}", "end": f"{end:%H:%M}"})

            week[day] = sorted(kept, key=lambda period: period["start"])

    return week


def period_week_of(hub, program: str) -> int | None:
    """The capability a device holds a zone 1 period program in, or None."""
    for found, zone, week in period_programs(
        lambda capabilityId: hub.get_capability_value(capabilityId, None)
    ):
        if found == program and zone == 1:
            return week

    return None


def in_charge_at(
    slots: list[dict], moment: time, carried: float | None = None
) -> float | None:
    """The setpoint a day holds at a time, which is the last slot before it.

    Before a day's first slot that is `carried`, the previous day's last
    setpoint : a day need not start at 00:00. See docs/decisions.md.
    """
    started = [slot for slot in slots if _as_time(slot["time"]) <= moment]
    if not started:
        return carried

    return max(started, key=lambda slot: _as_time(slot["time"]))["temperature"]


def apply_period(
    slots: list[dict],
    start: time | str,
    end: time | str,
    temperature: float,
    carried: float | None = None,
) -> list[dict]:
    """Hold one temperature between two times, leaving the rest of the day.

    A device stores a whole day and a person asks about a stretch of one, so
    what this is really for is the slots *outside* the stretch : they have to
    survive being asked about the ones inside it. The slot that closes the
    stretch carries whatever was in charge there before, which is what makes
    "24 degrees until 17:00" leave 17:00 onwards alone.

    Midnight as an end means the end of the day, since a stretch that runs to
    00:00 is the last one and has nothing to put back after it.

    `carried` is what the previous day ended on, which is what holds before
    a day's first slot when that slot is not at 00:00.
    """
    started, ended = _as_time(start), _as_time(end)
    closes_the_day = ended == time(0, 0)
    if not closes_the_day and ended <= started:
        raise ServiceValidationError(
            f"A period has to end after it starts, and {ended:%H:%M} is not "
            f"after {started:%H:%M}"
        )

    # Read before the edit : it is what the day held where the period stops.
    held = in_charge_at(slots, ended, carried)

    kept = [
        {"time": _as_time(slot["time"]), "temperature": slot["temperature"]}
        for slot in slots
        if not (
            _as_time(slot["time"]) >= started
            and (closes_the_day or _as_time(slot["time"]) < ended)
        )
    ]
    kept.append({"time": started, "temperature": temperature})
    # A day that already turns at the end of the period needs nothing put
    # back, and a second slot at that time is what build_matrix refuses.
    if (
        not closes_the_day
        and held is not None
        and not any(slot["time"] == ended for slot in kept)
    ):
        kept.append({"time": ended, "temperature": held})

    ordered = sorted(kept, key=lambda slot: slot["time"])

    # A day holds ten slots, so a slot asking for what is already running is
    # not free : it is one fewer left for a period that would change
    # something. The first slot is never the redundant one -- the day keeps
    # at least one.
    return [
        slot
        for index, slot in enumerate(ordered)
        if index == 0 or slot["temperature"] != ordered[index - 1]["temperature"]
    ]


def slot_limit(hub) -> int:
    """How many slots a day may hold on this device.

    Public for the same reason as build_matrix above.

    Capability 306 is self-describing and its encoding is unverified, so it is
    trusted only when it reads as a plain count, and only to lower the ceiling.
    Anything else leaves the ten slots every working install writes today.
    """
    value = hub.get_capability_value(SLOTS_PER_DAY_CAPABILITY, None)

    try:
        limit = int(value)
    except (TypeError, ValueError):
        return MAX_SLOTS

    if limit < 2:
        return MAX_SLOTS

    return min(limit, MAX_SLOTS)


def where_stored(hub, program: str) -> int | None:
    """Which run of seven this device holds a program in, or None."""
    return stored_in(
        program,
        lambda capabilityId: hub.get_capability_value(capabilityId, None) is not None,
    )


# The week of occupancy states a thermostat keeps in place of setpoints, and
# the three setpoints its states stand for. See docs/decisions.md, *issue
# #278*.
OCCUPANCY_DAYS = (100334, 100335, 100336, 100337, 100338, 100339, 100341)
OCCUPANCY_STATES = {1: "presence", 2: "absence", 3: "night", 4: "forced_absence"}
OCCUPANCY_SETPOINTS = {"presence": 100198, "night": 100197, "absence": 100196}
# What the room declares, and what the vendor app assumes where it does not.
OCCUPANCY_LIMITS = {
    "slots": (SLOTS_PER_DAY_CAPABILITY, 8),
    "step": (295, 15),
    "gap": (296, 60),
}


def occupancy_limit(hub, name: str) -> int:
    """One limit of an occupancy day, the device's own where it declares one."""
    capabilityId, assumed = OCCUPANCY_LIMITS[name]
    try:
        declared = int(float(hub.get_capability_value(capabilityId, None)))
    except (TypeError, ValueError):
        return assumed

    if declared < 1:
        return assumed

    return min(declared, MAX_SLOTS) if name == "slots" else declared


def occupancy_levels(hub) -> list[dict]:
    """The setpoint each occupancy state stands for, as the device holds it.

    Each is stored as `[temperature, offState]` ; one that cannot be read
    keeps its state and loses its temperature, so the state stays choosable.
    """
    levels = []
    for state, capabilityId in OCCUPANCY_SETPOINTS.items():
        temperature, off = None, False
        try:
            stored = json.loads(hub.get_capability_value(capabilityId, None))
            temperature = float(stored[0])
            off = str(stored[1]) not in ("0", "0.0", "False", "false")
        except (TypeError, ValueError, IndexError, KeyError):
            pass

        levels.append({"state": state, "temperature": temperature, "off": off})

    return levels


def parse_occupancy(value: str | None, levels: list[dict]) -> list[dict]:
    """Read a day of occupancy states back, each with the setpoint it asks for."""
    try:
        entries = json.loads(value)
    except (TypeError, ValueError):
        return []

    if not isinstance(entries, list):
        return []

    temperatures = {level["state"]: level["temperature"] for level in levels}

    slots: list[dict] = []
    for entry in entries:
        if not isinstance(entry, list) or len(entry) < 2:
            continue

        try:
            minute, number = int(entry[0]), int(entry[1])
        except (TypeError, ValueError):
            continue

        if minute == 0 and number == 0:
            break

        state = OCCUPANCY_STATES.get(number)
        if state is None or not 0 <= minute < 24 * 60:
            continue

        hours, minutes = divmod(minute, 60)
        slots.append(
            {
                "time": f"{hours:02d}:{minutes:02d}",
                "state": state,
                "temperature": temperatures.get(state),
            }
        )

    return slots


def build_occupancy(slots: list[dict], hub) -> str:
    """Turn slots into the [[minutes,state],...] string the device stores.

    The limits are the ones the device declares. See docs/decisions.md.
    """
    limit, step, gap = (
        occupancy_limit(hub, name) for name in ("slots", "step", "gap")
    )
    numbers = {state: number for number, state in OCCUPANCY_STATES.items()}

    entries = []
    for slot in slots:
        if slot.get("state") not in numbers:
            raise ServiceValidationError(
                "This program holds occupancy states, not temperatures : give "
                f"each slot a `state` among {', '.join(numbers)}"
            )
        moment = _as_time(slot["time"])
        entries.append((moment.hour * 60 + moment.minute, numbers[slot["state"]]))

    entries.sort()
    minutes = [minute for minute, _ in entries]

    if not minutes:
        raise ServiceValidationError("A day program needs at least one slot")

    if len(minutes) > limit:
        raise ServiceValidationError(
            f"A day of occupancy holds {limit} slots at most, "
            f"{len(minutes)} were given"
        )

    if any(minute % step for minute in minutes):
        raise ServiceValidationError(
            f"An occupancy slot starts on a {step} minute step"
        )

    if any(later - earlier < gap for earlier, later in pairwise(minutes)):
        raise ServiceValidationError(
            f"Two occupancy slots are {gap} minutes apart at least"
        )

    matrix = [list(entry) for entry in entries]
    matrix += [[0, 0]] * (MAX_SLOTS - len(matrix))

    return json.dumps(matrix, separators=(",", ":"))


@dataclass(frozen=True)
class SetpointWeek:
    """Seven days of `[minutes, temperature]`, one capability a day."""

    first: int
    kind = "setpoints"
    writable = True

    def capability(self, day: str) -> int:
        """The capability one day is stored in."""
        return self.first + PROGRAM_DAYS.index(day)

    def limit(self, hub) -> int:
        """How many slots a day may hold."""
        return slot_limit(hub)

    def read(self, hub) -> dict[str, Any]:
        """What get_schedule answers for this program, its kind aside."""
        days = {}
        for day, capabilityId in zip(
            PROGRAM_DAYS, program_block(self.first), strict=True
        ):
            # None is what makes a device that does not have this day
            # tellable from one whose day is empty.
            value = hub.get_capability_value(capabilityId, None)
            if value is not None:
                days[day] = parse_slots(value, capabilityId)

        return {"limit": self.limit(hub), "days": days}

    def encode(self, hub, slots: list[dict]) -> str:
        """The value one day is written as, refusing what it cannot hold."""
        if any(slot.get("temperature") is None for slot in slots):
            raise ServiceValidationError(
                "This program holds setpoints : give each slot a `temperature`"
            )

        return build_matrix(slots, stores_extended(self.first))


@dataclass(frozen=True)
class OccupancyWeek:
    """Seven days of `[minutes, state]`, and a setpoint for each state."""

    kind = "occupancy"
    writable = True

    def capability(self, day: str) -> int:
        """The capability one day is stored in."""
        return OCCUPANCY_DAYS[PROGRAM_DAYS.index(day)]

    def limit(self, hub) -> int:
        """How many slots a day may hold."""
        return occupancy_limit(hub, "slots")

    def read(self, hub) -> dict[str, Any]:
        """What get_schedule answers for this program, its kind aside."""
        levels = occupancy_levels(hub)
        return {
            "limit": self.limit(hub),
            "levels": levels,
            "days": {
                day: parse_occupancy(
                    hub.get_capability_value(capabilityId, None), levels
                )
                for day, capabilityId in zip(PROGRAM_DAYS, OCCUPANCY_DAYS, strict=True)
            },
        }

    def encode(self, hub, slots: list[dict]) -> str:
        """The value one day is written as, refusing what it cannot hold."""
        return build_occupancy(slots, hub)


@dataclass(frozen=True)
class PeriodWeek:
    """A week of comfort periods in one capability, which nobody here writes."""

    week: int
    kind = "periods"
    writable = False

    def read(self, hub) -> dict[str, Any]:
        """What get_schedule answers for this program, its kind aside."""
        return {"periods": parse_periods(hub.get_capability_value(self.week, None))}


def held_program(hub, program: str) -> SetpointWeek | PeriodWeek | OccupancyWeek | None:
    """The shape a device keeps a program in, None when it keeps none.

    Setpoints first, as every reader assumed before the other two existed ;
    no device has been seen holding two shapes of one program.
    """
    first = where_stored(hub, program)
    if first is not None:
        return SetpointWeek(first)

    week = period_week_of(hub, program)
    if week is not None:
        return PeriodWeek(week)

    if program == "heating" and all(
        hub.get_capability_value(capabilityId, None) is not None
        for capabilityId in OCCUPANCY_DAYS
    ):
        return OccupancyWeek()

    return None

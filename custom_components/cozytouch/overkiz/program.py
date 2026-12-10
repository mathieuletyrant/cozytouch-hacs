"""The weekly program of a zone : comfort periods, three a day at most.

The heat pump holds the programs, numbered ; a zone names the one it follows
on each side. See docs/decisions.md.
"""

from __future__ import annotations

from datetime import time
import json
import re

from .commands import Command
from .devices import commands, state
from .writes import COOLING, HEATING, NotPossible, Step, is_zone_control

DAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
SIDES = {"heating": HEATING, "cooling": COOLING}
PERIODS_A_DAY = 3
UNUSED = {"start": "00:00", "end": "00:00"}
MIDNIGHT = time(0, 0)

SCHEDULING_MODE = "io:ThermalSchedulingModeState"
COMMON = "heatingAndCoolingCommonScheduling"
SET = Command.SET_TIME_PROGRAM_BY_ID
REFRESH = Command.REFRESH_TIME_PROGRAM_BY_ID

Week = dict[str, list[dict[str, str]]]


def has_program(zone: dict, main: dict | None, side: str) -> bool:
    """Whether a zone follows a program on a side, one the heat pump holds."""
    return (
        state(zone, f"io:{SIDES[side]}InternalSchedulingAvailabilityState")
        == "available"
        and number_of(zone, main, side) is not None
    )


def is_common(main: dict) -> bool:
    """Whether one program serves heating and cooling alike."""
    return state(main, SCHEDULING_MODE) == COMMON


def held(main: dict) -> list[str]:
    """The numbers of the programs a heat pump holds, in order."""
    found = [
        re.fullmatch(r"core:TimeProgram(\d+)State", entry.get("name") or "")
        for entry in main.get("states") or []
    ]
    return sorted((match.group(1) for match in found if match), key=int)


def number_of(zone: dict, main: dict | None, side: str) -> str | None:
    """Which of the heat pump's programs a zone follows on a side."""
    if main is None:
        return None
    if is_common(main) or is_zone_control(main):
        side = "heating"
    number = state(zone, f"core:Active{SIDES[side]}TimeProgramState")
    if number is None or state(main, f"core:TimeProgram{number}State") is None:
        return None
    return str(number)


def _periods(stored: object) -> list[dict[str, str]]:
    kept = []
    for period in stored if isinstance(stored, list) else []:
        try:
            start = time.fromisoformat(period["start"])
            end = time.fromisoformat(period["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if start != end:
            kept.append({"start": f"{start:%H:%M}", "end": f"{end:%H:%M}"})
    return sorted(kept, key=lambda period: period["start"])


def week_of(main: dict, number: str) -> Week:
    """A program day by day, the unused periods left out."""
    stored = state(main, f"core:TimeProgram{number}State")
    if isinstance(stored, str):
        try:
            stored = json.loads(stored)
        except ValueError:
            return {}

    week: Week = {}
    for entry in stored if isinstance(stored, list) else []:
        if not isinstance(entry, dict):
            continue
        for day, periods in entry.items():
            if day in DAYS:
                week[day] = _periods(periods)
    return week


def _minutes(moment: time, ends: bool = False) -> int:
    if ends and moment == MIDNIGHT:
        return 24 * 60
    return moment.hour * 60 + moment.minute


def day_of(periods: list[dict]) -> list[dict[str, str]]:
    """A day's periods as the device holds them, checked and in order."""
    if len(periods) > PERIODS_A_DAY:
        raise NotPossible(
            f"a day holds {PERIODS_A_DAY} periods at most, {len(periods)} were given"
        )

    spans = sorted(
        (period["start"], period["end"]) for period in periods
    )
    ended = 0
    for start, end in spans:
        # start == end is how the device holds a period it does not use
        if start == end or _minutes(end, ends=True) <= _minutes(start):
            raise NotPossible(
                f"a period has to end after it starts, and {end:%H:%M} is not "
                f"after {start:%H:%M}"
            )
        if _minutes(start) < ended:
            raise NotPossible(f"the period starting at {start:%H:%M} overlaps another")
        ended = _minutes(end, ends=True)

    return [
        {"start": f"{start:%H:%M}", "end": f"{end:%H:%M}"} for start, end in spans
    ]


def stored(week: Week) -> list[dict]:
    """A week in the shape the device reports it : every day, three periods."""
    return [
        {
            day: [
                *week.get(day, []),
                *[dict(UNUSED)] * (PERIODS_A_DAY - len(week.get(day, []))),
            ]
        }
        for day in DAYS
    ]


def set_days(
    main: dict, number: str, days: list[str], periods: list[dict]
) -> list[Step]:
    """Give some days of a program the same periods, the others kept."""
    if SET not in commands(main):
        raise NotPossible("this appliance takes no program")

    week = week_of(main, number)
    if set(week) != set(DAYS):
        raise NotPossible("the program could not be read, so it is not rewritten")

    day = day_of(periods)
    return [(SET, [number, stored(week | dict.fromkeys(days, day))])]


def refresh(main: dict, number: str) -> list[Step]:
    """Ask the heat pump to report a program again."""
    return [(REFRESH, [number])] if REFRESH in commands(main) else []

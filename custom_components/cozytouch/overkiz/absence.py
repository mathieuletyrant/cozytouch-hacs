"""An absence on an Overkiz appliance, from the entity a service call names."""

from __future__ import annotations

from datetime import datetime

from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from . import writes
from .commands import Command
from .coordinator import OverkizCoordinator
from .devices import commands, main_url, state, url_of

# see docs/decisions.md, *The override's time left and the absence's dates*
STATES = {
    "start": "core:AbsenceStartDateTimeState",
    "end": "core:AbsenceEndDateTimeState",
}

PREFIX = "overkiz_"
NOT_LISTED = "That appliance is no longer listed"


def is_ours(unique_id: str | None) -> bool:
    """Whether a unique id is one this half made."""
    return bool(unique_id) and unique_id.startswith(PREFIX)


def absence_date(value: object) -> datetime | None:
    """The moment an absence date names, None for one that names no day."""
    if not isinstance(value, dict):
        return None
    try:
        day, month = int(value.get("day") or 0), int(value.get("month") or 0)
        if not day or not month:
            return None
        return datetime(
            int(value.get("year") or 0) or dt_util.now().year,
            month,
            day,
            int(value.get("hour") or 0),
            int(value.get("minute") or 0),
            int(value.get("second") or 0),
            tzinfo=dt_util.get_default_time_zone(),
        )
    except (TypeError, ValueError):
        return None


def is_dated_here(main: dict) -> bool:
    """Whether an appliance takes the two dates and their cancelling."""
    return (
        state(main, "io:AbsenceSchedulingAvailabilityState") == "available"
        and state(main, "io:AbsenceSchedulingModeState") == "dateScheduling"
        and {
            Command.SET_ABSENCE_START_DATE_TIME,
            Command.SET_ABSENCE_END_DATE_TIME,
            Command.CANCEL_ABSENCE,
        }
        <= commands(main)
    )


def is_away(main: dict) -> bool:
    """Whether an absence runs or is still to come : its end is ahead."""
    end = absence_date(state(main, STATES["end"]))
    return end is not None and dt_util.now() < end


def reported(
    coordinator: OverkizCoordinator, unique_id: str
) -> tuple[str, datetime | None, datetime | None]:
    """An entity's appliance's absence in a word, with the dates it holds."""
    main = coordinator.data.get(main_url(url_of(unique_id)))
    if main is None or not is_away(main):
        return "off", None, None

    start = absence_date(state(main, STATES["start"]))
    end = absence_date(state(main, STATES["end"]))
    ahead = start is not None and dt_util.now() < start
    return ("programmed" if ahead else "on"), start, end


def chosen(coordinator: OverkizCoordinator, url: str, bound: str) -> datetime | None:
    """A date picked here and not sent yet, else the appliance's own."""
    held = coordinator.absence_dates.get(url, {}).get(bound)
    if held is not None:
        return held
    main = coordinator.data.get(url)
    return absence_date(state(main, STATES[bound])) if main else None


def _steps(
    coordinator: OverkizCoordinator,
    url: str,
    start: datetime | None,
    end: datetime | None,
) -> list[writes.Step]:
    """What dates an absence on an appliance, or ends it with no dates."""
    main = coordinator.data.get(url)
    if main is None:
        raise ServiceValidationError(NOT_LISTED)
    try:
        if start is None or end is None:
            return writes.cancel_absence(main)
        return writes.absence(main, start, end)
    except writes.NotPossible as err:
        raise ServiceValidationError(f"Not possible: {err}") from err


async def _send(coordinator: OverkizCoordinator, steps: dict) -> None:
    """Send, then forget the dates picked here : the appliance's are newer."""
    await coordinator.async_execute(steps)
    for url in steps:
        coordinator.absence_dates.pop(url, None)


async def async_start(coordinator: OverkizCoordinator, url: str) -> None:
    """Send the absence the two dates describe, starting now without a start."""
    if url not in coordinator.data:
        raise ServiceValidationError(NOT_LISTED)

    now = dt_util.now()
    start, end = chosen(coordinator, url, "start"), chosen(coordinator, url, "end")
    if end is None or end <= now:
        raise ServiceValidationError("Set the end of the absence first")
    if start is None or start < now:
        start = now
    if end <= start:
        raise ServiceValidationError("The absence has to end after it starts")

    steps = _steps(coordinator, url, dt_util.as_local(start), dt_util.as_local(end))
    await _send(coordinator, {url: steps})


async def async_cancel(coordinator: OverkizCoordinator, url: str) -> None:
    """End the absence of one appliance."""
    await _send(coordinator, {url: _steps(coordinator, url, None, None)})


async def async_set_absence(
    coordinator: OverkizCoordinator,
    unique_ids: list[str],
    start: datetime | None,
    end: datetime | None,
) -> None:
    """Date an absence on each appliance named, or end it with no dates.

    The dates are local, as the app's are.
    """
    urls = dict.fromkeys(main_url(url_of(unique_id)) for unique_id in unique_ids)
    await _send(
        coordinator, {url: _steps(coordinator, url, start, end) for url in urls}
    )

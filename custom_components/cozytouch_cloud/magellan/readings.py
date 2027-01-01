"""What a capability's raw string reads as, on a dashboard.

Plain functions of the string : None for one that says nothing, and never an
exception, since a reading is taken again at every state Home Assistant
writes.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
import json

from homeassistant.util import dt as dt_util

from . import faults
from .capability import read_setpoint

BETWEEN_SLOTS = " / "


def clock(minutes: float) -> str:
    """Minutes past midnight, or a duration, as HH:MM."""
    hours, rest = divmod(int(minutes), 60)
    return f"{hours:02d}:{rest:02d}"


def _each_slot(raw: str | None, show: Callable[[float, float], str]) -> str | None:
    """Every slot in use of a stored day ; one left at [0,0] is not."""
    try:
        return BETWEEN_SLOTS.join(
            show(first, second)
            for first, second, *_ in (slot for slot in json.loads(raw) if len(slot) > 1)
            if (first, second) != (0, 0)
        )
    except (TypeError, ValueError):
        return None


def setpoint_slots(capabilityId: int, raw: str | None) -> str | None:
    """A day of setpoints, each from its time on, in whole degrees."""
    return _each_slot(
        raw,
        lambda start, setpoint: (
            f"{clock(start)}  {int(read_setpoint(capabilityId, setpoint))}°C"
        ),
    )


def time_ranges(raw: str | None) -> str | None:
    """A day of ranges, each from a time to another."""
    return _each_slot(raw, lambda start, end: f"{clock(start)}-{clock(end)}")


def utc_offset(raw: str | None) -> str | None:
    """Seconds away from GMT, as whole hours cut towards zero."""
    try:
        seconds = int(float(raw))
    except (TypeError, ValueError):
        return None

    if seconds == 0:
        return "GMT"
    return f"GMT{'+' if seconds > 0 else '-'}{abs(seconds) // 3600}"


def absence_bound(raw: str | None, index: int) -> str | None:
    """One end of an absence, None while none is set.

    The timestamp is an instant already, no offset added. See
    docs/decisions.md.
    """
    try:
        window = [int(bound) for bound in raw.strip("[]").split(",")]
    except (AttributeError, ValueError):
        return None

    if len(window) != 2 or 0 in window:
        return None
    when = datetime.fromtimestamp(window[index], tz=dt_util.DEFAULT_TIME_ZONE)
    return when.strftime("%H:%M %d/%m/%Y")


def quantity(raw: str | None, factor: float = 1.0) -> float | None:
    """A measure in the unit it is shown in.

    Zero is a reading, and so is a string that is no number, as 0.0. See
    docs/decisions.md.
    """
    if raw is None or raw == "":
        return None
    try:
        return float(raw) * factor
    except ValueError:
        return 0.0


def decode_error_code(raw: str | None) -> str | None:
    """Turn a fault-code matrix into the codes that are actually active.

    The raw string comes back unchanged when it does not parse. See
    docs/decisions.md.
    """
    if raw is None:
        return None

    rows = faults.active_rows(raw)
    if rows is None:
        return raw

    return ", ".join(faults.code_of(row) for row in rows) or faults.HEALTHY

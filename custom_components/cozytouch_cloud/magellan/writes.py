"""Which capabilities a change writes, in order, and what a refusal does.

Nothing here talks to the cloud : each function answers the steps of one
change, and the device's coordinator carries them out, reads the device
back and lets the account settle. See docs/decisions.md.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from enum import Enum
from typing import Any, NamedTuple

from homeassistant.components.climate.const import (
    PRESET_ACTIVITY,
    PRESET_BOOST,
    PRESET_ECO,
    PRESET_NONE,
)

from .const import PRESET_BASIC, PRESET_OVERRIDE, PRESET_PROG

# A capability id and the value it takes.
Step = tuple[int, Any]
# The coordinator's `get_capability_value` : an id, and what an absent one reads.
Read = Callable[..., Any]


class Rule(Enum):
    """What a refused step does to the steps after it."""

    # The rest is not written.
    STOP = "stop"
    # Every step is tried, and the first refusal raised once they all were.
    ALL = "all"
    # The step is written once more, and the rest dropped if that fails too.
    TWICE = "twice"


class Setpoint(NamedTuple):
    """A setpoint's steps, and whether they take the room off its programme."""

    steps: list[Step]
    overrides: bool

    @property
    def rule(self) -> Rule:
        """Twice for an override, as the app writes one."""
        return Rule.TWICE if self.overrides else Rule.STOP


def setpoint(
    capability: Mapping[str, Any], setpointId: int, value: str, read: Read
) -> Setpoint:
    """A setpoint ; under the programme, the override around it.

    The programme's ids are the entity's own. In the vendor app's order :
    the override, the setpoint, then the duration.
    """
    progId = capability.get("progCapabilityId")
    overrideId = capability.get("progOverrideCapabilityId")
    if (
        progId is None
        or overrideId is None
        or read(progId, None) != "1"
        or read(overrideId, None) != "0"
    ):
        return Setpoint([(setpointId, value)], overrides=False)

    steps: list[Step] = [(overrideId, "1"), (setpointId, value)]
    if (durationId := capability.get("progOverrideTotalTimeCapabilityId")) and (
        duration := read(durationId, None)
    ) is not None:
        steps.append((durationId, duration))
    return Setpoint(steps, overrides=True)


def mode(
    capability: Mapping[str, Any],
    table: Mapping[Any, str],
    asked: str,
    overrideKey: str,
    override: str,
    modeKey: str,
) -> list[Step]:
    """A fan or swing mode, beside the switch that stands in for one of them.

    `override` is the mode the switch is : asked for, the switch goes on and
    nothing else ; any other mode turns it off before the mode is written.
    """
    if asked == override and overrideKey in capability:
        return [(capability[overrideKey], "1")]

    if modeKey not in capability:
        return []

    steps: list[Step] = []
    if overrideKey in capability:
        steps.append((capability[overrideKey], "0"))
    for value, name in table.items():
        if name == asked:
            steps.append((capability[modeKey], str(value)))
            break
    return steps


def preset(capability: Mapping[str, Any], asked: str, read: Read) -> list[Step]:
    """A preset : each switch the room has, set to what the preset means."""
    steps: list[Step] = []

    if activityId := capability.get("activityCapabilityId"):
        if asked == PRESET_ACTIVITY:
            steps.append((activityId, "1"))
        elif asked == PRESET_NONE:
            steps.append((activityId, "0"))

    # Eco and boost each turn the other off on the device.
    if ecoId := capability.get("ecoCapabilityId"):
        if asked == PRESET_ECO:
            steps.append((ecoId, "1"))
        elif asked in (PRESET_ACTIVITY, PRESET_NONE):
            steps.append((ecoId, "0"))

    if boostId := capability.get("boostCapabilityId"):
        if asked == PRESET_BOOST:
            steps.append((boostId, "1"))
        elif asked in (PRESET_ACTIVITY, PRESET_NONE):
            steps.append((boostId, "0"))

    if progId := capability.get("progCapabilityId"):
        if asked in (PRESET_BASIC, PRESET_NONE, PRESET_ACTIVITY):
            steps.append((progId, "0"))
        elif asked == PRESET_PROG:
            steps.append((progId, "1"))

        if overrideId := capability.get("progOverrideCapabilityId"):
            if asked != PRESET_OVERRIDE:
                # 159 is read-only. See docs/decisions.md.
                steps.append((overrideId, "0"))
            else:
                # The vendor app's order. See docs/decisions.md.
                steps.append((overrideId, "1"))
                totalId = capability.get("progOverrideTotalTimeCapabilityId")
                if capability.get("progOverrideTimeCapabilityId") and totalId:
                    steps.append((totalId, read(totalId)))

    return steps


def fan_speed(
    speed: Step | None, start: Step, running: bool, duration: Step | None = None
) -> list[Step]:
    """A speed where the fan has speeds, then what a stopped one needs to start.

    Starting is the duration, then the start itself.
    """
    steps: list[Step] = [speed] if speed else []
    if not running:
        if duration:
            steps.append(duration)
        steps.append(start)
    return steps


_ABSENT = object()


def _as_int(value: Any, fallback: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def fan_duration(
    capability: Mapping[str, Any], read: Read
) -> Step | None:
    """The duration a start writes first, as the app's launch does.

    The device's own duration when it holds one, otherwise the app's default :
    two steps, kept inside the device's bounds (30 minutes on a 15-300 grid).
    None for a device reporting no duration. See docs/decisions.md.
    """
    durationId = capability.get("durationCapabilityId")
    if durationId is None:
        return None
    value = read(durationId, _ABSENT)
    if value is _ABSENT:
        return None
    if (current := _as_int(value, 0)) > 0:
        return (durationId, str(current))

    def bound(idField: str, fallback: int) -> int:
        capabilityId = capability.get(idField)
        if capabilityId is None:
            return fallback
        return _as_int(read(capabilityId, None), fallback)

    step = bound("durationStepCapabilityId", 15)
    lowest = bound("durationMinCapabilityId", 15)
    highest = bound("durationMaxCapabilityId", 14400)
    return (durationId, str(min(max(step * 2, lowest), highest)))

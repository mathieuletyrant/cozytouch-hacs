"""What a room behind a hub offers, read off the masks the room reports.

`model.py` says what a device is. A room is the one device that then says
what it has, bit by bit, in `thermal_generator` (103026),
`ventilation_options_available` (100024) and `system_setpoint_mode` (217),
and the vendor app shows a room's options on those bits and nothing else.
This is that reading, and the flags it sets are the ones the capability
table asks for. See docs/decisions.md.
"""

from enum import IntFlag

from homeassistant.components.climate.const import HVACMode

from .infos import ModelInfos


class Generator(IntFlag):
    """What heats or cools the room : the members of `thermal_generator` (103026)."""

    SPLIT = 8
    PANEL_HEATER = 16
    TOWEL_DRYER = 32
    FLOOR_HEATER = 64
    PANEL_HEATER_I2G = 128
    TOWEL_DRYER_I2G = 256


class Estimation(IntFlag):
    """What the room can sense : `ventilation_options_available` (100024)."""

    TEMPERATURE = 1
    OPEN_WINDOW = 2
    PRESENCE = 4
    ADAPTIVE_PLANNING = 32


class SetpointMode(IntFlag):
    """How the room can be driven : `system_setpoint_mode` (217).

    `supported_system_modes` (100023) has the same members, for what the
    firmware knows at all.
    """

    LIFESTYLE_PROGRAM = 4
    SCHEDULE_ANTICIPATION = 8
    UNEXPECTED_EVENTS = 16
    ENERGY_SAVING = 256


# A room naming only these has no compressor, fan or louver to drive.
ELECTRIC_HEATERS = (
    Generator.PANEL_HEATER
    | Generator.TOWEL_DRYER
    | Generator.FLOOR_HEATER
    | Generator.PANEL_HEATER_I2G
    | Generator.TOWEL_DRYER_I2G
)
_HEATER_MODES = frozenset({HVACMode.OFF, HVACMode.HEAT})

# The capabilities that carry those masks.
THERMAL_GENERATOR = 103026
ESTIMATIONS = 100024
SETPOINT_MODES = 217
SUPPORTED_SETPOINT_MODES = 100023

# An option that is one member of one mask : the flag it sets, the capability
# that carries the mask, the member. Left at its default where the room does
# not report the mask.
ONE_BIT_OPTIONS = (
    ("openWindowDetectionAvailable", ESTIMATIONS, Estimation.OPEN_WINDOW),
    ("adaptivePlanningAvailable", ESTIMATIONS, Estimation.ADAPTIVE_PLANNING),
    ("unexpectedEventsAvailable", SETPOINT_MODES, SetpointMode.UNEXPECTED_EVENTS),
    ("anticipationAvailable", SETPOINT_MODES, SetpointMode.SCHEDULE_ANTICIPATION),
)

# The diagnostics that are switches where the room has the option.
ROOM_OPTIONS = {
    100102: "adaptivePlanningAvailable",  # adaptive_planning
    100103: "unexpectedEventsAvailable",  # unexpected_events
    104050: "openWindowDetectionAvailable",  # open_window_detection
}


def read_mask(value: str | None) -> int | None:
    """A bitmask capability as an int, None where it is absent or unreadable."""
    if value is None:
        return None
    try:
        return int(float(value))
    except (ValueError, OverflowError):
        return None


def heated_only(thermalGenerator: str | None) -> bool:
    """Whether a room's 103026 names electric heaters and nothing else."""
    mask = read_mask(thermalGenerator)
    return bool(mask) and not mask & ~ELECTRIC_HEATERS


def _as_a_heater(modelInfos: ModelInfos) -> None:
    modelInfos.HVACModes = {
        value: mode
        for value, mode in modelInfos.HVACModes.items()
        if mode in _HEATER_MODES
    }
    modelInfos.pop("fanModes", None)
    modelInfos.pop("swingModes", None)
    modelInfos.quietModeAvailable = False
    modelInfos.swingModeAvailable = False
    modelInfos.coolingAvailable = False
    modelInfos.powerfulModeAvailable = False


def apply_room(modelInfos: ModelInfos, capabilities: dict[int, str]) -> None:
    """Set what this room has, from what it reports."""
    heater = heated_only(capabilities.get(THERMAL_GENERATOR))
    if heater:
        _as_a_heater(modelInfos)

    generators = read_mask(capabilities.get(THERMAL_GENERATOR)) or 0
    if generators & Generator.SPLIT and not generators & ELECTRIC_HEATERS:
        modelInfos.heatingStatusAvailable = False
        modelInfos.boostModeAvailable = False

    options = read_mask(capabilities.get(ESTIMATIONS))
    controlModes = read_mask(capabilities.get(SETPOINT_MODES))
    masks = {ESTIMATIONS: options, SETPOINT_MODES: controlModes}

    if options is not None and not options & Estimation.TEMPERATURE:
        modelInfos.currentTemperatureAvailable = False

    for flag, maskId, bit in ONE_BIT_OPTIONS:
        if (mask := masks[maskId]) is not None:
            modelInfos[flag] = bool(mask & bit)

    if "ecoModeAvailable" in modelInfos and not heater:
        modelInfos.ecoModeAvailable = bool(
            (controlModes or 0) & SetpointMode.ENERGY_SAVING
        )

    if controlModes is None:
        return

    # Unexpected events take presence detection's place.
    modelInfos.presenceModeAvailable = bool(
        (options or 0) & Estimation.PRESENCE
        and not controlModes & SetpointMode.UNEXPECTED_EVENTS
    )
    supportedModes = read_mask(capabilities.get(SUPPORTED_SETPOINT_MODES))
    modelInfos.lifestyleProgAvailable = bool(
        controlModes & SetpointMode.LIFESTYLE_PROGRAM
        and (supportedModes is None or supportedModes & SetpointMode.LIFESTYLE_PROGRAM)
    )

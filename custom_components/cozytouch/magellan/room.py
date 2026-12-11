"""What a room behind a hub offers, read off the masks the room reports.

`model.py` says what a device is. A room is the one device that then says
what it has, bit by bit, in `thermal_generator` (103026),
`ventilation_options_available` (100024) and `system_setpoint_mode` (217),
and the vendor app shows a room's options on those bits and nothing else.
This is that reading, and the flags it sets are the ones the capability
table asks for. See docs/decisions.md.
"""

from homeassistant.components.climate.const import HVACMode

from .infos import ModelInfos

# The generators of 103026 that are electric heaters, I2G variants included,
# and the split among them. A room naming only heaters has no compressor,
# fan or louver to drive.
ELECTRIC_GENERATORS = 16 | 32 | 64 | 128 | 256
SPLIT_GENERATOR = 8
_HEATER_MODES = frozenset({HVACMode.OFF, HVACMode.HEAT})

GENERATORS, OPTIONS, CONTROL_MODES, SUPPORTED_MODES = 103026, 100024, 217, 100023

# The members of 100024 and of 217 the app's room screen reads.
TEMPERATURE_OPTION = 1
OPEN_WINDOW_OPTION = 2
PRESENCE_OPTION = 4
ADAPTIVE_PLANNING_OPTION = 32
LIFESTYLE_PROG_MODE = 4
HEATING_ANTICIPATION_MODE = 8
UNEXPECTED_EVENTS_MODE = 16
ENERGY_SAVING_MODE = 256

# An option that is one bit of one mask : the flag, where the bit is, and
# the bit. Left unset, and so at its default, where the mask is not reported.
ONE_BIT_OPTIONS = (
    ("openWindowDetectionAvailable", OPTIONS, OPEN_WINDOW_OPTION),
    ("adaptivePlanningAvailable", OPTIONS, ADAPTIVE_PLANNING_OPTION),
    ("unexpectedEventsAvailable", CONTROL_MODES, UNEXPECTED_EVENTS_MODE),
    ("anticipationAvailable", CONTROL_MODES, HEATING_ANTICIPATION_MODE),
)

# The diagnostics that are switches where the room has the option.
ROOM_OPTIONS = {
    100102: "adaptivePlanningAvailable",
    100103: "unexpectedEventsAvailable",
    104050: "openWindowDetectionAvailable",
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
    return bool(mask) and not mask & ~ELECTRIC_GENERATORS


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
    heater = heated_only(capabilities.get(GENERATORS))
    if heater:
        _as_a_heater(modelInfos)

    generators = read_mask(capabilities.get(GENERATORS)) or 0
    if generators & SPLIT_GENERATOR and not generators & ELECTRIC_GENERATORS:
        modelInfos.heatingStatusAvailable = False
        modelInfos.boostModeAvailable = False

    options = read_mask(capabilities.get(OPTIONS))
    controlModes = read_mask(capabilities.get(CONTROL_MODES))
    masks = {OPTIONS: options, CONTROL_MODES: controlModes}

    if options is not None and not options & TEMPERATURE_OPTION:
        modelInfos.currentTemperatureAvailable = False

    for flag, maskId, bit in ONE_BIT_OPTIONS:
        if (mask := masks[maskId]) is not None:
            modelInfos[flag] = bool(mask & bit)

    if "ecoModeAvailable" in modelInfos and not heater:
        modelInfos.ecoModeAvailable = bool((controlModes or 0) & ENERGY_SAVING_MODE)

    if controlModes is None:
        return

    # Unexpected events take presence detection's place.
    modelInfos.presenceModeAvailable = bool(
        (options or 0) & PRESENCE_OPTION
        and not controlModes & UNEXPECTED_EVENTS_MODE
    )
    supportedModes = read_mask(capabilities.get(SUPPORTED_MODES))
    modelInfos.lifestyleProgAvailable = bool(
        controlModes & LIFESTYLE_PROG_MODE
        and (supportedModes is None or supportedModes & LIFESTYLE_PROG_MODE)
    )

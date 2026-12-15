"""The modes and the speeds a device runs, read off what the device reports.

`model.py` says what a device is, and with it the modes and speeds its kind
can have. The device then narrows both : `supported_system_operating_modes`
(100022) is a mask over the mode values, and `available_fan_speeds` (100800)
and `air_circulation_supported_speeds` (350) each name one set of speeds.
This is that reading, as `room.py` is a room's options. See
docs/decisions.md.
"""

from homeassistant.components.climate.const import HVACMode

from .const import SERVICE_VALUES
from .infos import ModelInfos
from .masks import HVAC_MODE_BITS, AirControl

# The mode tables `model.py` and its overrides share. Shared objects, never
# mutated.
OFF_HEAT = {
    0: HVACMode.OFF,
    4: HVACMode.HEAT,
}

# The hubs and the Naviclim box, which report a mode and cannot heat.
OFF_ONLY = {
    0: HVACMode.OFF,
}

# The modes a room air conditioner offers.
AC_HVAC_MODES = {
    0: HVACMode.OFF,
    1: HVACMode.AUTO,
    3: HVACMode.COOL,
    4: HVACMode.HEAT,
    7: HVACMode.FAN_ONLY,
    8: HVACMode.DRY,
}

# The room control of a heating circuit : the app's OFF / ON / AUTO.
CIRCUIT_HVAC_MODES = {
    0: HVACMode.OFF,
    1: HVACMode.AUTO,
    4: HVACMode.HEAT,
}

# The same masks, keyed by the mode value 7 and 8 carry, so the modes a device
# offers can be read off capability 100022 rather than written per model.
# Derived rather than written out, so the two cannot drift apart ; a mode the
# bit table does not name is absent here and narrows nothing.
HVAC_MODE_MASKS = {
    int(value): mask
    for value, name in SERVICE_VALUES.items()
    for mask, bitName in HVAC_MODE_BITS
    if bitName == name
}


def narrowed_modes[T](modes: dict[int, T], supported: str | None) -> dict[int, T]:
    """The model's modes, minus those capability 100022 says the unit lacks.

    See docs/decisions.md.
    """
    if supported is None:
        return modes

    mask = int(float(supported))
    narrowed = {
        value: mode
        for value, mode in modes.items()
        if value not in HVAC_MODE_MASKS or HVAC_MODE_MASKS[value] & mask
    }
    return narrowed or modes


# What 100800 and 350 declare : one value naming a whole set of speeds, the
# same five sets on both. See docs/decisions.md.
SPEED_SETS: dict[int, tuple[str, ...]] = {
    0: ("low", "medium", "high"),
    1: ("low", "high"),
    2: ("low", "medium", "high", "auto"),
    3: ("low", "high", "auto"),
    4: ("auto",),
}

# Where each speed table's set is declared.
_SPEED_SET_IDS = {"fanModes": 100800, "AirCirculationSpeeds": 350}


def declared_speeds(table: dict[int, str], speedSet: str | None) -> dict[int, str]:
    """The speeds of a table that the device's speed set names.

    The table stays the vocabulary -- which value writes which speed -- and the
    device picks from it. A set the device does not report, or one outside
    0-4, leaves the table whole.
    """
    if speedSet is None:
        return table
    try:
        names = SPEED_SETS.get(int(float(speedSet)))
    except (ValueError, OverflowError):
        return table
    if names is None:
        return table
    return {value: speed for value, speed in table.items() if speed in names}


# `ventilation_controls_available` (100004), and the two boosts a heater
# with a fan chooses between. See docs/decisions.md.
AIR_CONTROLS = 100004
BOTH_BOOSTS = AirControl.BOOST_WITH_FAN | AirControl.BOOST_WITHOUT_FAN

# `boost_with_fan` (103114) : which of the two the next boost is, under the
# names the app gives them.
BOOST_WITH_FAN = 103114
BOOST_TYPES = {1: "boost", 0: "drying"}


def has_both_boosts(controls: str | None) -> bool:
    """Whether the device declares a boost with its fan and one without."""
    if controls is None:
        return False
    try:
        declared = int(float(controls))
    except (ValueError, OverflowError):
        return False
    return declared & BOTH_BOOSTS == BOTH_BOOSTS


def apply_air(modelInfos: ModelInfos, capabilities: dict[int, str]) -> None:
    """Keep the speeds and the modes the device says it runs.

    A device reporting none of the capabilities its modes would arrive on
    has no modes at all, whatever any table says.
    """
    if has_both_boosts(capabilities.get(AIR_CONTROLS)):
        modelInfos.boostTypes = dict(BOOST_TYPES)

    for key, capabilityId in _SPEED_SET_IDS.items():
        if key not in modelInfos:
            continue
        speeds = declared_speeds(modelInfos[key], capabilities.get(capabilityId))
        if speeds:
            modelInfos[key] = speeds
        else:
            modelInfos.pop(key)

    if not modelInfos.HVACModes:
        return

    if not modelInfos.HVACModesCapabilityId & capabilities.keys():
        # Nothing carries a mode here, so there is no climate entity to build.
        modelInfos.HVACModes = {}
        return

    modelInfos.HVACModes = narrowed_modes(
        modelInfos.HVACModes, capabilities.get(100022)
    )

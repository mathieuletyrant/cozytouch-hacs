"""The masks a device reports, each member written once.

A mask is used twice : to show it, as the labels of its diagnostic sensor
in `capability_table.py`, and to read it, for what a device has. Both start
from the enum here, the labels through `bits_of`. See docs/decisions.md.

The members carry the labels the capability table gives them. A mask not
listed here is still a literal tuple in that table.
"""

from enum import IntFlag


def bits_of(mask: type[IntFlag]) -> tuple[tuple[int, str], ...]:
    """A mask's members as the capability table lists them, bit then label."""
    return tuple((member.value, (member.name or "").lower()) for member in mask)


class Generator(IntFlag):
    """What heats or cools the room : the members of `thermal_generator` (103026)."""

    AIR_TO_WATER_HEAT_PUMP = 2
    BOILER = 4
    AIR_TO_AIR_SPLIT_HEAT_PUMP = 8
    ELECTRIC_PANEL_HEATER = 16
    ELECTRIC_TOWEL_DRYER = 32
    ELECTRIC_FLOOR_HEATER = 64
    ELECTRIC_PANEL_HEATER_I2G = 128
    ELECTRIC_TOWEL_DRYER_I2G = 256


class AirControl(IntFlag):
    """What the unit can be asked : `ventilation_controls_available` (100004)
    and `ventilation_controls_supported` (100021).
    """

    TEMPERATURE = 1
    HYGROMETRY = 2
    EMERGENCY_TEMPERATURE = 4
    POWERFUL_MODE = 8
    BOOST_WITH_FAN = 16
    BOOST_WITHOUT_FAN = 32
    HORIZONTAL_BLADE_POSITION = 64
    VERTICAL_BLADE_POSITION = 128


class Estimation(IntFlag):
    """What the room can sense : `ventilation_options_available` (100024)."""

    TEMPERATURE = 1
    OPEN_WINDOW_DETECTION = 2
    PRESENCE_DETECTION = 4
    RESERVED = 8  # the catalogue's own name ; see docs/decisions.md
    ADAPTIVE_PLANNING = 32


class SetpointMode(IntFlag):
    """How the room can be driven : `system_setpoint_mode` (217).

    `supported_system_modes` (100023) has the same members, for what the
    firmware knows at all.
    """

    BASIC = 1
    PROG = 2
    LIFESTYLE_PROG = 4
    HEATING_ANTICIPATION = 8
    UNEXPECTED_EVENTS = 16
    AUTO = 32
    ENERGY_SAVING = 256
    ABSENCE = 1024
    SCHEDULED_ABSENCE = 2048


class DhwHeatingRange(IntFlag):
    """When a tank may heat : `supported_dhw_system_operating_modes` (105012)
    and `dhw_system_operating_mode` (223).
    """

    HEAT = 1
    SCHEDULED_HEAT = 2
    OFF_PEAK_HEAT = 4
    SELF_CONSUMPTION_HEAT = 8


class DhwMode(IntFlag):
    """What a tank can do : `supported_dhw_modes` (105011) and
    `available_dhw_modes` (168), named as the vendor's catalogue names them.
    """

    MANUAL = 1
    ECO_COMFORT_SCHEDULE = 2
    AUTO = 4
    PROG = 8
    BOOST = 256
    SCHEDULED_BOOST = 512
    ABSENCE = 1024
    SCHEDULED_ABSENCE = 2048
    ANTILEGIONELLA = 4096
    SMART_GRID = 8192
    ON_OFF = 16384


# The modes a room's firmware knows : `supported_system_operating_modes`
# (100022). A literal and not an enum, since `auto` is two bits at once and
# an enum would list each alone.
HVAC_MODE_BITS = (
    (1, "off"),
    (6, "auto"),
    (8, "cool"),
    (16, "heat"),
    (128, "fan"),
    (256, "dry"),
)

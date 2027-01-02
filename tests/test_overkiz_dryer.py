"""A towel dryer driven over Overkiz, on its own element or on the boiler.

The dryer is the `naema` family's, a Thermor Riviera 2 mixed model (#353) :
heated by the boiler's water when `core:WinterModeState` is on, where its
box regulates nothing and its boost is the one thing the app leaves.

Pins what its climate entity shows in both cases and which command each
change is, as the Android app does (3.35.0). Nothing here was sent to a dryer
by this integration, so a green run says the sequences did not move, never
that a dryer obeys them.
"""

import asyncio
import copy
import json
import pathlib
from types import SimpleNamespace

import pytest

from custom_components.cozytouch_cloud.overkiz.climate import (
    OverkizTowelDryerClimate,
    build_climates,
)
from custom_components.cozytouch_cloud.overkiz.sensor import build_sensors, replaced
from homeassistant.components.climate import ClimateEntityFeature, HVACMode
from homeassistant.exceptions import HomeAssistantError

FIXTURE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "scripts"
    / "test_ha"
    / "families"
    / "naema.json"
)
DEVICES = json.loads(FIXTURE.read_text())["data"]["overkizSetup"]["devices"]
DRYER = "io://0000-0000-0001/1#1"
WINTER = "core:WinterModeState"
MODE = "core:OperatingModeState"
LEVEL = "io:TargetHeatingLevelState"
TARGET = "core:TargetTemperatureState"
TEMPORARY = "io:TowelDryerTemporaryStateState"


class Recorder(SimpleNamespace):
    """A coordinator that keeps what it is asked to execute."""

    def __init__(self, states):
        listed = {row["deviceURL"]: row for row in copy.deepcopy(DEVICES)}
        for row in listed[DRYER]["states"]:
            row["value"] = states.get(row["name"], row["value"])
        super().__init__(
            data=listed,
            domain="cozytouch",
            hass=None,
            config_entry=SimpleNamespace(entry_id="entry123"),
            last_update_success=True,
            sent=[],
        )

    async def async_execute(self, commands, refreshes=None, delay=1):
        self.sent.append((commands, refreshes))


def the_dryer(states=None):
    made = Recorder({WINTER: "off"} | (states or {}))
    (dryer,) = (
        entity
        for entity in build_climates(made)
        if isinstance(entity, OverkizTowelDryerClimate)
    )
    return dryer, made


def sent(made):
    ((commands, refreshes),) = made.sent
    assert ("refreshTowelDryerTemporaryState", []) in refreshes[DRYER]
    return commands[DRYER]


def test_on_central_heating_it_shows_no_temperature_and_offers_the_boost():
    dryer, _ = the_dryer(states={WINTER: "on"})

    assert dryer._target is None
    assert dryer._measured is None
    assert dryer.supported_features == ClimateEntityFeature.PRESET_MODE
    assert dryer.preset_modes == ["none", "boost"]
    assert dryer.hvac_mode == HVACMode.OFF
    assert dryer.hvac_modes == [HVACMode.OFF]


def test_on_central_heating_it_heats_while_boosted():
    dryer, _ = the_dryer(states={WINTER: "on", TEMPORARY: "boost"})
    assert dryer.hvac_mode == HVACMode.HEAT
    assert dryer.hvac_modes == [HVACMode.HEAT]
    assert dryer.preset_mode == "boost"


def test_on_central_heating_nothing_but_the_boost_is_sent():
    dryer, made = the_dryer(states={WINTER: "on"})
    for change in (
        dryer.async_set_hvac_mode(HVACMode.OFF),
        dryer.async_set_temperature(temperature=20),
        dryer.async_set_preset_mode("drying"),
    ):
        with pytest.raises(HomeAssistantError, match="central heating"):
            asyncio.run(change)
    assert made.sent == []

    asyncio.run(dryer.async_set_preset_mode("boost"))
    assert sent(made) == [("setTowelDryerTemporaryState", ["boost"])]


@pytest.mark.parametrize(
    ("mode", "shown", "target"),
    [
        ("external", HVACMode.HEAT, 21.0),
        ("internal", HVACMode.AUTO, 17.5),
        ("auto", HVACMode.AUTO, 21.0),
        ("standby", HVACMode.OFF, 21.0),
    ],
)
def test_on_its_own_element_it_shows_its_mode_and_setpoint(mode, shown, target):
    dryer, _ = the_dryer(states={MODE: mode})
    assert dryer.hvac_mode == shown
    assert dryer._target == target
    assert dryer._measured == 20.25
    assert dryer.preset_modes == ["none", "boost", "drying"]


def test_a_dryer_that_reports_no_winter_mode_is_on_its_own_element():
    dryer, made = the_dryer()
    made.data[DRYER]["states"] = [
        row for row in made.data[DRYER]["states"] if row["name"] != WINTER
    ]
    assert dryer.hvac_mode == HVACMode.HEAT


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        (HVACMode.OFF, "standby"),
        (HVACMode.HEAT, "external"),
        (HVACMode.AUTO, "internal"),
    ],
)
def test_a_mode_is_one_command(mode, expected):
    dryer, made = the_dryer()
    asyncio.run(dryer.async_set_hvac_mode(mode))
    assert sent(made) == [("setTowelDryerOperatingMode", [expected])]


@pytest.mark.parametrize(
    ("mode", "command"),
    [
        ("external", "setTargetTemperature"),
        ("internal", "setDerogatedTargetTemperature"),
    ],
)
def test_a_setpoint_is_an_override_on_the_program(mode, command):
    dryer, made = the_dryer(states={MODE: mode})
    asyncio.run(dryer.async_set_temperature(temperature=19.5))
    assert sent(made) == [(command, [19.5])]


PROG_ECO = {MODE: "internal", LEVEL: "eco"}


@pytest.mark.parametrize(
    ("states", "expected"),
    [
        ({MODE: "auto"}, [("setTargetTemperature", [19.5])]),
        ({MODE: "internal", LEVEL: "comfort"}, [("setTargetTemperature", [19.5])]),
        (PROG_ECO | {TARGET: 21.0}, [("setDerogatedTargetTemperature", [19.5])]),
        # Out of the frost protection.
        (
            {TARGET: 7.0},
            [
                ("cancelHeatingLevel", ["frostprotection"]),
                ("setTargetTemperature", [19.5]),
                ("refreshHeatingLevel", []),
            ],
        ),
    ],
)
def test_a_setpoint_is_written_as_the_app_writes_it(states, expected):
    dryer, made = the_dryer(states=states)
    asyncio.run(dryer.async_set_temperature(temperature=19.5))
    assert sent(made) == expected


def test_the_eco_setpoint_ends_the_override():
    dryer, made = the_dryer(states=PROG_ECO)
    asyncio.run(dryer.async_set_temperature(temperature=17.5))
    assert sent(made) == [("setDerogatedTargetTemperature", [0.0])]


@pytest.mark.parametrize(
    ("states", "shown"),
    [
        (PROG_ECO | {"core:DerogatedTargetTemperatureState": 20.0}, 20.0),
        ({MODE: "internal", LEVEL: "comfort"}, 21.0),
        (PROG_ECO | {TARGET: 7.0}, 7.0),
        (PROG_ECO | {TARGET: 24.0}, 19.0),
    ],
)
def test_on_its_program_it_shows_the_setpoint_in_force(states, shown):
    dryer, _ = the_dryer(states=states)
    assert dryer._target == shown


def test_winter_mode_counts_only_where_the_dryer_supports_it():
    dryer, _ = the_dryer(states={WINTER: "on", "io:WinterModeSupportedState": False})
    assert dryer.hvac_mode == HVACMode.HEAT


def test_ending_a_boost_puts_it_back_to_heating():
    dryer, made = the_dryer(states={TEMPORARY: "boost"})
    asyncio.run(dryer.async_set_preset_mode("none"))
    assert sent(made) == [("setTowelDryerTemporaryState", ["permanentHeating"])]


def test_its_sensors_name_the_room_and_leave_out_the_probe_that_reads_zero():
    made = Recorder({"core:BoostModeDurationState": 38})
    sensors = {
        sensor.unique_id.removeprefix("overkiz_io://0000-0000-0001/1"): sensor
        for sensor in build_sensors(made)
        if "0001/1#" in sensor.unique_id
    }

    room = sensors["#7_core:TemperatureState"]
    assert room.translation_key == "overkiz_room_temperature"
    assert room.native_value == 20.25
    assert "#5_core:TemperatureState" not in sensors

    left = sensors["#1_core:BoostModeDurationState"]
    assert left.native_value == 38
    assert left.native_unit_of_measurement == "min"


def test_the_probe_that_reads_zero_leaves_the_registry_and_the_room_stays():
    zero = "overkiz_io://0000-0000-0001/1#5_core:TemperatureState"
    room = "overkiz_io://0000-0000-0001/1#7_core:TemperatureState"
    assert replaced(Recorder({}), [zero, room]) == [zero]

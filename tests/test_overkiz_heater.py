"""A water heater that is on no heat pump, driven over Overkiz.

An account can hold nothing but a thermodynamic water heater : the setup
view lists no device, and the Overkiz side carries the heater and its
energy meter. Its states and commands are another family than a heat
pump's tank : a mode among three, one setpoint, a boost that is a flag and
a number of days. The devices are the `pagosa` family's fixture, a Sauter
Pagosa as gduteil/cozytouch#210 recorded it.

Pins what such a heater shows and which commands each change is. The
rules -- no setpoint in the automatic mode, 55 at most in eco, nothing
during an absence, the boost's days sent before its flag -- were measured
by that other integration on one heater ; nothing here was sent to a
device, so a green run says the sequences did not move, never that a
heater obeys them.
"""

import asyncio
import copy
import json
import pathlib
from types import SimpleNamespace

import pytest

from custom_components.cozytouch_cloud.overkiz import writes
from custom_components.cozytouch_cloud.overkiz.number import build_numbers
from custom_components.cozytouch_cloud.overkiz.select import build_selects
from custom_components.cozytouch_cloud.overkiz.sensor import build_sensors, slots
from custom_components.cozytouch_cloud.overkiz.switch import build_switches
from custom_components.cozytouch_cloud.overkiz.water_heater import (
    OverkizHeater,
    build_water_heaters,
)
from homeassistant.components.water_heater import WaterHeaterEntityFeature
from homeassistant.exceptions import HomeAssistantError

FIXTURE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "scripts"
    / "test_ha"
    / "families"
    / "pagosa.json"
)
DEVICES = json.loads(FIXTURE.read_text())["data"]["overkizSetup"]["devices"]
HEATER = "io://0000-1111-2222/1234567#1"
METER = "io://0000-1111-2222/1234567#2"
REFRESHES = [
    ("refreshDHWMode", []),
    ("refreshTargetTemperature", []),
    ("refreshBoostModeDuration", []),
    ("refreshCurrentOperatingMode", []),
]


class Recorder(SimpleNamespace):
    """A coordinator that keeps what it is asked to execute."""

    def __init__(self, **states):
        listed = copy.deepcopy(DEVICES)
        super().__init__(
            data={device["deviceURL"]: device for device in listed},
            domain="cozytouch",
            last_update_success=True,
            sent=[],
            override_hours={},
            boost_days={},
            absence_dates={},
        )
        for name, value in states.items():
            self.set(name.replace("__", ":"), value)

    def set(self, name, value):
        for row in self.data[HEATER]["states"]:
            if row["name"] == name:
                row["value"] = value
                return
        self.data[HEATER]["states"].append({"name": name, "value": value})

    async def async_execute(self, commands, refreshes=None, delay=1):
        self.sent.append((commands, refreshes))


def manual(**states):
    return Recorder(io__DHWModeState="manualEcoInactive", **states)


def by_key(entities):
    return {
        entity.unique_id.removeprefix("overkiz_").rpartition("_")[2]: entity
        for entity in entities
    }


def named(entities):
    return {
        entity.translation_key or entity.entity_description.key for entity in entities
    }


def the_heater(made) -> OverkizHeater:
    (heater,) = build_water_heaters(made)
    return heater


def sent(made):
    ((commands, refreshes),) = made.sent
    assert refreshes == {HEATER: REFRESHES}
    return commands[HEATER]


# --- what it shows ----------------------------------------------------------


def test_the_heater_is_told_by_its_mode_state():
    made = Recorder()
    assert writes.is_heater(made.data[HEATER])
    assert not writes.is_heater(made.data[METER])


def test_its_sensors_are_the_water_the_slots_and_what_nothing_else_controls():
    sensors = build_sensors(Recorder())

    assert named(sensors) == {
        "overkiz_water_temperature",
        "overkiz_boost_remaining",
        "overkiz_away_duration",
        "overkiz_heating_slots",
        "overkiz_operating_range",
        "overkiz_tank_capacity",
        "overkiz_heat_pump_time",
        "overkiz_booster_time",
        "overkiz_radio_signal",
        "core:ElectricEnergyConsumptionState",
    }
    assert all(
        sensor.device_info["identifiers"] == {("cozytouch", HEATER)}
        for sensor in sensors
    )


def test_the_water_is_not_called_the_outside_temperature():
    water = by_key(build_sensors(Recorder()))["core:TemperatureState"]
    assert water.translation_key == "overkiz_water_temperature"
    assert water.native_value == 52


def test_a_heater_that_reads_the_middle_of_its_tank_shows_it_beside_the_water():
    assert "io:MiddleWaterTemperatureState" not in by_key(build_sensors(Recorder()))

    middle = by_key(build_sensors(Recorder(io__MiddleWaterTemperatureState=53.0)))[
        "io:MiddleWaterTemperatureState"
    ]
    assert middle.translation_key == "overkiz_middle_water_temperature"
    assert middle.native_value == 53.0


def test_a_heater_that_reports_its_powers_shows_the_heat_pump_and_the_backup():
    assert not {"overkiz_heat_pump_power", "overkiz_booster_power"} & named(
        build_sensors(Recorder())
    )

    sensors = by_key(
        build_sensors(
            Recorder(
                io__PowerHeatPumpState=0,
                io__PowerHeatElectricalState=0,
                io__PowerConsumptionFanState=18,
            )
        )
    )
    assert sensors["io:PowerHeatPumpState"].native_unit_of_measurement == "W"
    assert sensors["io:PowerHeatElectricalState"].native_value == 0
    assert "io:PowerConsumptionFanState" not in sensors


def test_the_slots_read_as_one_line_and_an_unused_one_is_left_out():
    assert by_key(build_sensors(Recorder()))[
        "io:ProgrammingSlotsState"
    ].native_value == ("02:00-07:00, 14:00-18:00")
    assert (
        slots(
            {
                "slot1": {"start": "22:00", "end": "06:00"},
                "slot2": {"start": "00:00", "end": "00:00"},
            }
        )
        == "22:00-06:00"
    )
    assert slots("") is None


def test_the_device_is_named_as_the_heater_names_its_maker():
    info = the_heater(Recorder()).device_info
    assert info["manufacturer"] == "Sauter"
    assert info["name"] == "Pagosa"


def test_the_mode_and_the_setpoint_are_controls_and_no_longer_sensors():
    made = Recorder()
    (select,) = build_selects(made)
    numbers = by_key(build_numbers(made))

    assert select.translation_key == "overkiz_heater_mode"
    assert select.options == ["auto_mode", "manual_eco_inactive", "manual_eco_active"]
    assert select.current_option == "auto_mode"
    assert numbers["core:TargetTemperatureState"].native_value == 50
    assert numbers["days"].native_value == 1


def test_a_heater_that_takes_no_command_keeps_its_sensors():
    made = Recorder()
    made.data[HEATER]["definition"]["commands"] = []

    assert build_selects(made) == []
    assert build_numbers(made) == []
    assert build_switches(made) == []
    assert {"overkiz_heater_mode", "overkiz_target_temperature"} <= named(
        build_sensors(made)
    )


# --- the mode ---------------------------------------------------------------


def test_choosing_a_mode_is_one_command_as_the_device_names_it():
    made = Recorder()
    (select,) = build_selects(made)

    asyncio.run(select.async_select_option("manual_eco_active"))

    assert sent(made) == [("setDHWMode", ["manualEcoActive"])]


# --- the setpoint -----------------------------------------------------------


def test_a_setpoint_is_written_whole_in_a_manual_mode():
    made = manual()
    number = by_key(build_numbers(made))["core:TargetTemperatureState"]

    asyncio.run(number.async_set_native_value(58.0))

    assert sent(made) == [("setTargetTemperature", [58])]


def test_the_automatic_mode_takes_no_setpoint():
    made = Recorder()
    number = by_key(build_numbers(made))["core:TargetTemperatureState"]

    with pytest.raises(HomeAssistantError, match="automatic"):
        asyncio.run(number.async_set_native_value(58.0))
    assert made.sent == []


def test_eco_lowers_the_highest_setpoint():
    eco = Recorder(io__DHWModeState="manualEcoActive")
    number = by_key(build_numbers(eco))["core:TargetTemperatureState"]

    assert by_key(build_numbers(manual()))[
        "core:TargetTemperatureState"
    ].native_max_value == 62
    assert number.native_max_value == 55
    assert the_heater(eco).max_temp == 55
    with pytest.raises(HomeAssistantError, match="50 to 55"):
        asyncio.run(number.async_set_native_value(58.0))


# --- the boost --------------------------------------------------------------


def boost(made):
    (switch,) = build_switches(made)
    return switch


def test_the_boost_is_its_days_then_its_flag():
    made = Recorder()
    made.boost_days[HEATER] = 3

    asyncio.run(boost(made).async_turn_on())

    assert sent(made) == [
        ("setBoostModeDuration", [3]),
        ("setCurrentOperatingMode", [{"relaunch": "on", "absence": "off"}]),
    ]


def test_a_boost_nobody_gave_days_to_lasts_one():
    made = Recorder()
    asyncio.run(boost(made).async_turn_on())
    assert sent(made)[0] == ("setBoostModeDuration", [1])


def test_ending_the_boost_is_the_flag_alone():
    made = Recorder(core__OperatingModeState={"relaunch": "on", "absence": "off"})
    assert boost(made).is_on

    asyncio.run(boost(made).async_turn_off())

    assert sent(made) == [
        ("setCurrentOperatingMode", [{"relaunch": "off", "absence": "off"}])
    ]


def test_the_days_are_kept_here_and_nothing_is_sent_for_them():
    made = Recorder()
    days = by_key(build_numbers(made))["days"]
    days.async_write_ha_state = lambda: None

    asyncio.run(days.async_set_native_value(5))

    assert made.boost_days == {HEATER: 5}
    assert made.sent == []


# --- an absence -------------------------------------------------------------

AWAY = {"relaunch": "off", "absence": "on"}


def test_an_absence_is_the_flag_while_the_duration_is_not_back_to_zero():
    running = Recorder(
        core__OperatingModeState=AWAY, io__AwayModeDurationState="always"
    )
    over = Recorder(core__OperatingModeState=AWAY, io__AwayModeDurationState="0")

    assert writes.heater_is_away(running.data[HEATER])
    assert not writes.heater_is_away(over.data[HEATER])


def test_nothing_is_written_during_an_absence_but_the_end_of_a_boost():
    made = Recorder(
        core__OperatingModeState={"relaunch": "on", "absence": "on"},
        io__AwayModeDurationState="5",
        io__DHWModeState="manualEcoInactive",
    )
    (select,) = build_selects(made)
    number = by_key(build_numbers(made))["core:TargetTemperatureState"]

    for change in (
        select.async_select_option("auto_mode"),
        number.async_set_native_value(55.0),
        boost(made).async_turn_on(),
    ):
        with pytest.raises(HomeAssistantError, match="absence"):
            asyncio.run(change)
    assert made.sent == []

    asyncio.run(boost(made).async_turn_off())
    assert sent(made) == [
        ("setCurrentOperatingMode", [{"relaunch": "off", "absence": "on"}])
    ]


# --- the card ---------------------------------------------------------------


def test_the_card_offers_the_modes_the_boost_and_the_setpoint():
    heater = the_heater(Recorder())

    assert heater.supported_features == (
        WaterHeaterEntityFeature.OPERATION_MODE
        | WaterHeaterEntityFeature.TARGET_TEMPERATURE
    )
    assert heater.operation_list == [
        "auto_mode",
        "manual_eco_inactive",
        "manual_eco_active",
        "boost",
    ]
    assert heater.current_operation == "auto_mode"
    assert heater.current_temperature == 52
    assert heater.target_temperature == 50
    assert (heater.min_temp, heater.max_temp) == (50, 62)


def test_the_boost_is_read_before_the_mode():
    made = Recorder(core__OperatingModeState={"relaunch": "on", "absence": "off"})
    assert the_heater(made).current_operation == "boost"


def test_choosing_a_mode_on_the_card_ends_a_running_boost_first():
    made = Recorder(core__OperatingModeState={"relaunch": "on", "absence": "off"})

    asyncio.run(the_heater(made).async_set_operation_mode("manual_eco_inactive"))

    assert sent(made) == [
        ("setCurrentOperatingMode", [{"relaunch": "off", "absence": "off"}]),
        ("setDHWMode", ["manualEcoInactive"]),
    ]


def test_the_card_boosts_and_writes_the_setpoint_as_the_entities_do():
    made = manual()
    asyncio.run(the_heater(made).async_set_operation_mode("boost"))
    assert sent(made)[1][0] == "setCurrentOperatingMode"

    made = manual()
    asyncio.run(the_heater(made).async_set_temperature(temperature=57.0))
    assert sent(made) == [("setTargetTemperature", [57])]


def test_a_heat_pumps_tank_is_not_taken_for_a_heater():
    """The other family : it says on or off, and has no mode of this kind."""
    tank = {
        "deviceURL": "io://1/2#3",
        "uiClass": "WaterHeatingSystem",
        "states": [{"name": "core:DHWOnOffState", "value": "on"}],
    }
    assert not writes.is_heater(tank)
    assert writes.refreshes(tank, None) == []

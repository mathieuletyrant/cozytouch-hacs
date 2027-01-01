"""What a change made in Home Assistant sends to an Overkiz device.

The sequences are the Cozytouch app's (Android 3.35.0), read and not
captured : a zone follows the heat pump, so it is turned on and off by the
switch of whichever side the system is on -- heating, or cooling when it
cools or dries ; its mode is written after the switch that turns it on ; a
setpoint goes to the override while one runs, to comfort or eco by the
mode, and starts an override on a program. Eco as a zone's mode is the one
the app does not write on a heat pump : the device declares it (#337).
The heat pump's mode is one command, and every zone is asked to read
itself again afterwards.

The rest of what the app sends is here too : each setpoint as a number,
the absence setpoints written as the pair the app sends, an absence dated
in local time and cancelled by one command, the hot water's switch and
boost, and a boiler's hot water mode. The hot water setpoints are the one
thing the app does not write for these products ; the official
integration does.

None of it has been sent to a real device yet. What is pinned is the
order and the names, so a change to either is deliberate, and that a
command goes out as one execution that is waited for before the devices
are read again.
"""

import asyncio
from collections import deque
from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from test_overkiz_entities import (
    BASE,
    DENIED,
    OK,
    FakeResponse,
    FakeSession,
    connection,
    setup_devices,
)

from custom_components.cozytouch_cloud.overkiz import absence, coordinator as oc, writes
from custom_components.cozytouch_cloud.overkiz.client import Failed
from custom_components.cozytouch_cloud.overkiz.climate import build_climates
from custom_components.cozytouch_cloud.overkiz.datetime import build_datetimes
from custom_components.cozytouch_cloud.overkiz.dump import Addresses, describe_writes
from custom_components.cozytouch_cloud.overkiz.number import build_numbers
from custom_components.cozytouch_cloud.overkiz.select import build_selects
from custom_components.cozytouch_cloud.overkiz.sensor import build_sensors, replaced
from custom_components.cozytouch_cloud.overkiz.switch import build_switches
from custom_components.cozytouch_cloud.overkiz.water_heater import build_water_heaters
from homeassistant.components.climate import ClimateEntityFeature, HVACMode
from homeassistant.components.diagnostics import REDACTED
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

MAIN = f"{BASE}#1"
ZONE = f"{BASE}#8"

TANK = f"{BASE}#2"

MAIN_COMMANDS = [
    "setPassAPCOperatingMode",
    "refreshOperatingMode",
    "setAbsenceHeatingTargetTemperature",
    "setAbsenceCoolingTargetTemperature",
    "setAbsenceStartDateTime",
    "setAbsenceEndDateTime",
    "cancelAbsence",
]
TANK_COMMANDS = [
    "setDHWOnOffState",
    "setBoostOnOffState",
    "setPassAPCDHWMode",
    "setComfortTargetDHWTemperature",
    "setEcoTargetDHWTemperature",
    "refreshDHWOnOffState",
    "refreshTargetDHWTemperature",
]
ZONE_COMMANDS = [
    "setHeatingOnOffState",
    "setCoolingOnOffState",
    "setPassAPCHeatingMode",
    "setPassAPCCoolingMode",
    "setComfortHeatingTargetTemperature",
    "setEcoHeatingTargetTemperature",
    "setComfortCoolingTargetTemperature",
    "setEcoCoolingTargetTemperature",
    "setDerogatedTargetTemperature",
    "setDerogationOnOffState",
    "setDerogationTime",
    "refreshPassAPCHeatingMode",
    "refreshPassAPCHeatingProfile",
    "refreshPassAPCCoolingMode",
    "refreshPassAPCCoolingProfile",
    "refreshTargetTemperature",
    "refreshDerogationRemainingTime",
]


def set_state(device, name, value):
    for row in device["states"]:
        if row["name"] == name:
            row["value"] = value
            return
    device["states"].append({"name": name, "value": value})


def devices(system="heating", **zone_states):
    """The fixture account, its heat pump and zone declaring their commands."""
    listed = setup_devices()
    main, zone = listed[1], listed[6]
    main["definition"]["commands"] = [{"commandName": c} for c in MAIN_COMMANDS]
    zone["definition"]["commands"] = [{"commandName": c} for c in ZONE_COMMANDS]
    set_state(main, "io:PassAPCOperatingModeState", system)
    set_state(zone, "core:DerogationOnOffState", "off")
    for name, value in zone_states.items():
        set_state(zone, name.replace("__", ":"), value)
    return listed


class Recorder(SimpleNamespace):
    """A coordinator that keeps what it is asked to execute."""

    def __init__(self, listed):
        super().__init__(
            data={device["deviceURL"]: device for device in listed},
            domain="cozytouch",
            hass=None,
            config_entry=SimpleNamespace(entry_id="entry123"),
            last_update_success=True,
            sent=[],
            delays=[],
            override_hours={},
            absence_dates={},
        )

    async def async_execute(self, commands, refreshes=None, delay=1):
        self.sent.append((commands, refreshes))
        self.delays.append(delay)


def zone(listed):
    made = Recorder(listed)
    return build_climates(made)[0], made


def sent(made):
    """The one sequence a change sent to the zone."""
    ((commands, _),) = made.sent
    return commands[ZONE]


# --- what a zone offers ----------------------------------------------------


def test_a_zone_declaring_its_commands_is_written():
    climate, _ = zone(devices())

    assert climate.supported_features == (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )


@pytest.mark.parametrize(
    ("system", "modes"),
    [
        ("heating", [HVACMode.OFF, HVACMode.HEAT]),
        ("cooling", [HVACMode.OFF, HVACMode.COOL]),
        ("drying", [HVACMode.OFF, HVACMode.COOL]),
        ("stop", [HVACMode.OFF]),
    ],
)
def test_a_zone_offers_off_and_what_the_system_does(system, modes):
    climate, _ = zone(devices(system))

    assert climate.hvac_modes == modes


def test_the_presets_are_the_program_comfort_and_eco():
    climate, _ = zone(devices())

    assert climate.preset_modes == ["prog", "comfort", "eco"]
    assert climate.preset_mode == "prog"


def test_a_zone_without_a_program_on_this_side_offers_comfort_and_eco():
    climate, _ = zone(
        devices(
            io__HeatingInternalSchedulingAvailabilityState="unavailable",
            io__PassAPCHeatingModeState="comfort",
        )
    )

    assert climate.preset_modes == ["comfort", "eco"]


@pytest.mark.parametrize(
    ("mode", "preset"),
    [("manu", "manual"), ("comfort", "comfort"), ("eco", "eco"), ("stop", None)],
)
def test_a_mode_reads_as_its_preset(mode, preset):
    climate, _ = zone(devices(io__PassAPCHeatingModeState=mode))

    assert climate.preset_mode == preset


def test_a_running_override_is_the_preset_and_is_listed_while_it_runs():
    climate, _ = zone(devices(core__DerogationOnOffState="on"))

    assert climate.preset_mode == "override"
    assert climate.preset_modes == ["prog", "comfort", "eco", "override"]


# --- on and off ------------------------------------------------------------


@pytest.mark.parametrize(
    ("system", "mode", "command"),
    [
        ("heating", HVACMode.OFF, ("setHeatingOnOffState", ["off"])),
        ("heating", HVACMode.HEAT, ("setHeatingOnOffState", ["on"])),
        ("cooling", HVACMode.OFF, ("setCoolingOnOffState", ["off"])),
        ("cooling", HVACMode.COOL, ("setCoolingOnOffState", ["on"])),
        ("drying", HVACMode.COOL, ("setCoolingOnOffState", ["on"])),
    ],
)
def test_a_zone_is_switched_on_the_side_the_system_is_on(system, mode, command):
    climate, made = zone(devices(system))

    asyncio.run(climate.async_set_hvac_mode(mode))

    assert sent(made) == [command]


def test_a_zone_is_not_asked_for_the_side_the_system_is_not_on():
    climate, made = zone(devices("heating"))

    with pytest.raises(HomeAssistantError):
        asyncio.run(climate.async_set_hvac_mode(HVACMode.COOL))

    assert made.sent == []


def test_a_zone_is_not_turned_on_with_the_system_stopped():
    climate, made = zone(devices("stop"))

    with pytest.raises(HomeAssistantError):
        asyncio.run(climate.async_turn_on())

    assert made.sent == []


def test_turning_on_and_off_are_the_same_switch():
    climate, made = zone(devices(core__HeatingOnOffState="off"))

    asyncio.run(climate.async_turn_on())
    asyncio.run(climate.async_turn_off())

    assert [commands[ZONE] for commands, _ in made.sent] == [
        [("setHeatingOnOffState", ["on"])],
        [("setHeatingOnOffState", ["off"])],
    ]


# --- the mode --------------------------------------------------------------


@pytest.mark.parametrize(
    ("preset", "mode"),
    [("prog", "internalScheduling"), ("comfort", "comfort"), ("eco", "eco")],
)
def test_a_preset_is_the_mode_alone_on_a_zone_that_is_on(preset, mode):
    climate, made = zone(devices())

    asyncio.run(climate.async_set_preset_mode(preset))

    assert sent(made) == [("setPassAPCHeatingMode", [mode])]


def test_a_preset_turns_an_off_zone_on_first():
    climate, made = zone(devices(core__HeatingOnOffState="off"))

    asyncio.run(climate.async_set_preset_mode("prog"))

    assert sent(made) == [
        ("setHeatingOnOffState", ["on"]),
        ("setPassAPCHeatingMode", ["internalScheduling"]),
    ]


def test_a_preset_is_written_to_the_cooling_side_when_the_system_cools():
    climate, made = zone(devices("cooling"))

    asyncio.run(climate.async_set_preset_mode("comfort"))

    assert sent(made) == [
        ("setCoolingOnOffState", ["on"]),
        ("setPassAPCCoolingMode", ["comfort"]),
    ]


def test_a_preset_ends_a_running_override_first():
    climate, made = zone(devices(core__DerogationOnOffState="on"))

    asyncio.run(climate.async_set_preset_mode("comfort"))

    assert sent(made) == [
        ("setDerogationOnOffState", ["off"]),
        ("setPassAPCHeatingMode", ["comfort"]),
    ]


def test_a_preset_that_is_only_shown_is_not_written():
    climate, made = zone(devices(core__DerogationOnOffState="on"))

    with pytest.raises(HomeAssistantError):
        asyncio.run(climate.async_set_preset_mode("override"))

    assert made.sent == []


# --- the setpoint ----------------------------------------------------------


@pytest.mark.parametrize(
    ("system", "mode", "command"),
    [
        ("heating", "comfort", "setComfortHeatingTargetTemperature"),
        ("heating", "manu", "setComfortHeatingTargetTemperature"),
        ("heating", "eco", "setEcoHeatingTargetTemperature"),
        ("cooling", "comfort", "setComfortCoolingTargetTemperature"),
        ("cooling", "eco", "setEcoCoolingTargetTemperature"),
    ],
)
def test_a_setpoint_goes_to_the_one_the_mode_reads(system, mode, command):
    climate, made = zone(
        devices(
            system,
            io__PassAPCHeatingModeState=mode,
            io__PassAPCCoolingModeState=mode,
        )
    )

    asyncio.run(climate.async_set_temperature(temperature=21))

    assert sent(made) == [(command, [21.0])]


def test_a_setpoint_on_a_program_starts_an_override():
    climate, made = zone(devices())

    asyncio.run(climate.async_set_temperature(temperature=21.5))

    assert sent(made) == [
        ("setDerogatedTargetTemperature", [21.5]),
        ("setDerogationOnOffState", ["on"]),
    ]


def test_a_setpoint_during_an_override_moves_the_override():
    climate, made = zone(
        devices(core__DerogationOnOffState="on", io__PassAPCHeatingModeState="comfort")
    )

    asyncio.run(climate.async_set_temperature(temperature=22))

    assert sent(made) == [("setDerogatedTargetTemperature", [22.0])]


def test_a_mode_with_no_setpoint_of_its_own_refuses_one():
    climate, made = zone(devices(io__PassAPCHeatingModeState="stop"))

    with pytest.raises(HomeAssistantError):
        asyncio.run(climate.async_set_temperature(temperature=22))

    assert made.sent == []


# --- what is read again ----------------------------------------------------


@pytest.mark.parametrize(
    ("system", "names"),
    [
        (
            "heating",
            [
                "refreshPassAPCHeatingMode",
                "refreshPassAPCHeatingProfile",
                "refreshTargetTemperature",
                "refreshDerogationRemainingTime",
            ],
        ),
        (
            "cooling",
            [
                "refreshPassAPCCoolingMode",
                "refreshPassAPCCoolingProfile",
                "refreshTargetTemperature",
                "refreshDerogationRemainingTime",
            ],
        ),
        ("stop", ["refreshTargetTemperature", "refreshDerogationRemainingTime"]),
    ],
)
def test_a_zone_is_asked_to_read_its_side_again(system, names):
    listed = Recorder(devices(system)).data

    assert writes.zone_refreshes(listed[ZONE], listed[MAIN]) == [
        (name, []) for name in names
    ]


def test_a_change_carries_the_refreshes_that_follow_it():
    climate, made = zone(devices())

    asyncio.run(climate.async_turn_off())

    ((_, refreshes),) = made.sent
    assert refreshes[ZONE] == writes.zone_refreshes(made.data[ZONE], made.data[MAIN])


def test_a_refresh_the_zone_does_not_declare_is_not_asked():
    listed = devices()
    listed[6]["definition"]["commands"] = [
        {"commandName": name}
        for name in ZONE_COMMANDS
        if name != "refreshDerogationRemainingTime"
    ]

    names = [name for name, _ in writes.zone_refreshes(listed[6], listed[1])]

    assert "refreshDerogationRemainingTime" not in names
    assert "refreshTargetTemperature" in names


# --- the heat pump's mode --------------------------------------------------


def test_the_heat_pumps_mode_is_a_choice_and_no_longer_a_sensor():
    made = Recorder(devices())

    (select,) = build_selects(made)
    keys = [sensor.unique_id for sensor in build_sensors(made)]

    assert select.current_option == "heating"
    assert select.options == ["stop", "heating", "cooling"]
    assert f"overkiz_{MAIN}_io:PassAPCOperatingModeState" not in keys


def test_a_heat_pump_declaring_no_command_keeps_its_sensor():
    made = Recorder(setup_devices())

    keys = [sensor.unique_id for sensor in build_sensors(made)]

    assert build_selects(made) == []
    assert f"overkiz_{MAIN}_io:PassAPCOperatingModeState" in keys


def test_a_mode_the_app_does_not_offer_is_listed_while_it_is_the_current_one():
    made = Recorder(devices("drying"))

    (select,) = build_selects(made)

    assert select.options == ["stop", "heating", "cooling", "drying"]


def test_a_mode_the_device_does_not_declare_is_not_offered():
    listed = devices()
    listed[1]["definition"]["states"][0]["values"] = ["heating", "stop"]

    (select,) = build_selects(Recorder(listed))

    assert select.options == ["stop", "heating"]


def test_choosing_a_mode_is_one_command_and_the_zones_read_the_new_side():
    made = Recorder(devices("heating"))
    (select,) = build_selects(made)

    asyncio.run(select.async_select_option("cooling"))

    ((commands, refreshes),) = made.sent
    assert commands == {MAIN: [("setPassAPCOperatingMode", ["cooling"])]}
    assert [name for name, _ in refreshes[ZONE]] == [
        "refreshPassAPCCoolingMode",
        "refreshPassAPCCoolingProfile",
        "refreshTargetTemperature",
        "refreshDerogationRemainingTime",
    ]


# --- the override ----------------------------------------------------------


def test_a_zone_that_takes_the_command_has_an_override_switch():
    made = Recorder(devices(core__DerogationOnOffState="on"))

    (switch,) = build_switches(made)

    assert switch.is_on is True
    assert build_switches(Recorder(setup_devices())) == []


@pytest.mark.parametrize(
    ("turn", "value"), [("async_turn_on", "on"), ("async_turn_off", "off")]
)
def test_the_override_switch_is_one_command(turn, value):
    made = Recorder(devices())
    (switch,) = build_switches(made)

    asyncio.run(getattr(switch, turn)())

    assert sent(made) == [("setDerogationOnOffState", [value])]


# --- the setpoints ---------------------------------------------------------


def with_tank(listed, product="heatPump"):
    """The fixture account with a hot water tank, in #229's shape."""
    main = listed[1]
    set_state(main, "io:PassAPCProductTypeState", product)
    set_state(main, "io:AbsenceSchedulingAvailabilityState", "available")
    set_state(main, "io:AbsenceSchedulingModeState", "dateScheduling")
    set_state(main, "core:AbsenceHeatingTargetTemperatureState", 8.0)
    set_state(main, "core:AbsenceCoolingTargetTemperatureState", 35.0)
    listed.append(
        {
            "deviceURL": TANK,
            "label": "DHW",
            "controllableName": "io:AtlanticPassAPCDHWComponent",
            "widget": "AtlanticPassAPCDHW",
            "uiClass": "WaterHeatingSystem",
            "available": True,
            "definition": {
                "commands": [{"commandName": c} for c in TANK_COMMANDS],
                "states": [
                    {
                        "qualifiedName": "io:PassAPCDHWModeState",
                        "values": ["comfort", "eco", "internalScheduling", "stop"],
                    }
                ],
            },
            "states": [
                {"name": "io:PassAPCDHWModeState", "value": "internalScheduling"},
                {"name": "core:ComfortTargetDHWTemperatureState", "value": 55},
                {"name": "core:EcoTargetDHWTemperatureState", "value": 48},
                {"name": "core:TargetDHWTemperatureState", "value": 48},
                {"name": "core:BoostOnOffState", "value": "off"},
                {"name": "core:DHWOnOffState", "value": "on"},
            ],
        }
    )
    return listed


def numbers(made):
    return {
        number.unique_id.removeprefix("overkiz_"): number
        for number in build_numbers(made)
    }


def test_a_setpoint_a_device_takes_is_a_number_and_no_longer_a_sensor():
    made = Recorder(with_tank(devices(core__DerogatedTargetTemperatureState=21.0)))

    sensors = [
        sensor.unique_id.removeprefix("overkiz_") for sensor in build_sensors(made)
    ]

    assert sorted(numbers(made)) == sorted(
        [
            f"{MAIN}_core:AbsenceHeatingTargetTemperatureState",
            f"{MAIN}_core:AbsenceCoolingTargetTemperatureState",
            f"{TANK}_core:ComfortTargetDHWTemperatureState",
            f"{TANK}_core:EcoTargetDHWTemperatureState",
            f"{ZONE}_core:ComfortHeatingTargetTemperatureState",
            f"{ZONE}_core:EcoHeatingTargetTemperatureState",
            f"{ZONE}_core:DerogatedTargetTemperatureState",
            f"{ZONE}_derogation_hours",
        ]
    )
    assert not set(numbers(made)) & set(sensors)
    assert f"{TANK}_core:TargetDHWTemperatureState" in sensors
    assert f"{ZONE}_core:TargetTemperatureState" in sensors


def test_a_setpoint_a_device_does_not_take_stays_a_sensor():
    made = Recorder(setup_devices())

    assert build_numbers(made) == []
    assert f"overkiz_{ZONE}_core:ComfortHeatingTargetTemperatureState" in [
        sensor.unique_id for sensor in build_sensors(made)
    ]


def test_a_zone_setpoint_is_its_own_command_and_the_zone_is_read_again():
    made = Recorder(devices())
    number = numbers(made)[f"{ZONE}_core:EcoHeatingTargetTemperatureState"]

    asyncio.run(number.async_set_native_value(18.5))

    ((commands, refreshes),) = made.sent
    assert commands == {ZONE: [("setEcoHeatingTargetTemperature", [18.5])]}
    assert refreshes[ZONE] == writes.zone_refreshes(made.data[ZONE], made.data[MAIN])


@pytest.mark.parametrize(
    ("state", "sequence"),
    [
        (
            "core:AbsenceHeatingTargetTemperatureState",
            [
                ("setAbsenceHeatingTargetTemperature", [10.0]),
                ("setAbsenceCoolingTargetTemperature", [35.0]),
            ],
        ),
        (
            "core:AbsenceCoolingTargetTemperatureState",
            [
                ("setAbsenceHeatingTargetTemperature", [8.0]),
                ("setAbsenceCoolingTargetTemperature", [10.0]),
            ],
        ),
    ],
)
def test_the_absence_setpoints_go_out_as_the_pair_heating_first(state, sequence):
    made = Recorder(with_tank(devices()))

    asyncio.run(numbers(made)[f"{MAIN}_{state}"].async_set_native_value(10.0))

    ((commands, _),) = made.sent
    assert commands == {MAIN: sequence}


def test_a_hot_water_setpoint_is_written_whole():
    made = Recorder(with_tank(devices()))
    number = numbers(made)[f"{TANK}_core:ComfortTargetDHWTemperatureState"]

    asyncio.run(number.async_set_native_value(52.0))

    ((commands, refreshes),) = made.sent
    assert commands == {TANK: [("setComfortTargetDHWTemperature", [52])]}
    assert isinstance(commands[TANK][0][1][0], int)
    assert refreshes == {
        TANK: [("refreshDHWOnOffState", []), ("refreshTargetDHWTemperature", [])]
    }


def test_the_override_duration_is_kept_here_and_sent_with_the_next_override():
    climate, made = zone(devices())
    hours = numbers(made)[f"{ZONE}_derogation_hours"]
    hours.async_write_ha_state = lambda: None

    assert hours.native_value is None
    asyncio.run(hours.async_set_native_value(3))
    asyncio.run(climate.async_set_temperature(temperature=21.5))

    assert hours.native_value == 3
    assert sent(made) == [
        ("setDerogatedTargetTemperature", [21.5]),
        ("setDerogationTime", [3]),
        ("setDerogationOnOffState", ["on"]),
    ]


# --- the hot water ---------------------------------------------------------


def test_the_tank_is_a_tile_of_its_own_reached_through_the_heat_pump():
    made = Recorder(with_tank(devices()))

    switches = {switch.unique_id: switch for switch in build_switches(made)}
    tank = switches[f"overkiz_{TANK}_core:DHWOnOffState"]

    assert tank.device_info["identifiers"] == {("cozytouch", TANK)}
    assert tank.device_info["via_device_id"] == f"registry-id-of-{MAIN}"
    assert tank.device_info["name"] == "DHW"


@pytest.mark.parametrize("label", ["IO (4108001#2)", "", None])
def test_a_tank_under_the_servers_generated_label_is_called_hot_water(label):
    listed = with_tank(devices())
    listed[-1]["label"] = label

    (tank, *_) = [s for s in build_switches(Recorder(listed)) if TANK in s.unique_id]

    assert tank.device_info["translation_key"] == "overkiz_hot_water"
    assert "name" not in tank.device_info


@pytest.mark.parametrize(
    ("state", "command"),
    [
        ("core:DHWOnOffState", "setDHWOnOffState"),
        ("core:BoostOnOffState", "setBoostOnOffState"),
    ],
)
def test_the_hot_water_and_its_boost_are_one_command_each(state, command):
    made = Recorder(with_tank(devices()))
    switches = {switch.unique_id: switch for switch in build_switches(made)}

    asyncio.run(switches[f"overkiz_{TANK}_{state}"].async_turn_off())
    asyncio.run(switches[f"overkiz_{TANK}_{state}"].async_turn_on())

    assert [commands for commands, _ in made.sent] == [
        {TANK: [(command, ["off"])]},
        {TANK: [(command, ["on"])]},
    ]


def test_a_heat_pumps_hot_water_mode_is_read_and_a_boilers_is_chosen():
    heat_pump = Recorder(with_tank(devices()))
    boiler = Recorder(with_tank(devices(), "boiler"))

    def keys(entities):
        return [entity.unique_id for entity in entities]

    mode = f"overkiz_{TANK}_io:PassAPCDHWModeState"
    assert mode in keys(build_sensors(heat_pump))
    assert mode not in keys(build_selects(heat_pump))
    assert mode in keys(build_selects(boiler))
    assert mode not in keys(build_sensors(boiler))


def test_a_boilers_hot_water_mode_is_written_as_the_device_names_it():
    made = Recorder(with_tank(devices(), "boiler"))
    select = next(s for s in build_selects(made) if TANK in s.unique_id)

    assert select.options == ["comfort", "eco", "internal_scheduling"]
    assert select.current_option == "internal_scheduling"

    asyncio.run(select.async_select_option("internal_scheduling"))
    asyncio.run(select.async_select_option("eco"))

    assert [commands for commands, _ in made.sent] == [
        {TANK: [("setPassAPCDHWMode", ["internalScheduling"])]},
        {TANK: [("setPassAPCDHWMode", ["eco"])]},
    ]


# --- cooling, where the house has it ---------------------------------------


@pytest.mark.parametrize(
    ("configuration", "offered"),
    [
        ("heating", ["stop", "heating"]),
        ("heatingAndCooling", ["stop", "heating", "cooling"]),
        ("cooling", ["stop", "heating", "cooling"]),
        (None, ["stop", "heating", "cooling"]),
    ],
)
def test_cooling_is_not_offered_where_no_zone_is_plumbed_for_it(
    configuration, offered
):
    listed = devices()
    if configuration:
        set_state(listed[6], "core:ThermalConfigurationState", configuration)

    (select,) = build_selects(Recorder(listed))

    assert select.options == offered


# --- the absence -----------------------------------------------------------


PARIS = ZoneInfo("Europe/Paris")
START = datetime(2027, 2, 6, 8, 30, tzinfo=PARIS)
END = datetime(2027, 2, 13, 18, 0, tzinfo=PARIS)


def test_an_absence_is_two_dates_in_local_time_start_first():
    made = Recorder(with_tank(devices()))

    asyncio.run(
        absence.async_set_absence(made, [f"overkiz_{ZONE}_climate"], START, END)
    )

    ((commands, refreshes),) = made.sent
    assert refreshes is None
    assert commands == {
        MAIN: [
            (
                "setAbsenceStartDateTime",
                [{"year": 2027, "month": 2, "day": 6, "hour": 8, "minute": 30}],
            ),
            (
                "setAbsenceEndDateTime",
                [{"year": 2027, "month": 2, "day": 13, "hour": 18, "minute": 0}],
            ),
        ]
    }


def test_two_entities_of_one_appliance_are_one_absence():
    made = Recorder(with_tank(devices()))

    asyncio.run(
        absence.async_set_absence(
            made,
            [f"overkiz_{ZONE}_climate", f"overkiz_{TANK}_core:DHWOnOffState"],
            START,
            END,
        )
    )

    ((commands, _),) = made.sent
    assert list(commands) == [MAIN]


def test_ending_an_absence_is_one_command():
    made = Recorder(with_tank(devices()))

    asyncio.run(
        absence.async_set_absence(made, [f"overkiz_{ZONE}_climate"], None, None)
    )

    ((commands, _),) = made.sent
    assert commands == {MAIN: [("cancelAbsence", [])]}


@pytest.mark.parametrize(
    ("state", "value"),
    [
        ("io:AbsenceSchedulingAvailabilityState", "unavailable"),
        ("io:AbsenceSchedulingModeState", "numberOfDaysScheduling"),
    ],
)
def test_an_appliance_that_dates_no_absence_refuses_one(state, value):
    listed = with_tank(devices())
    set_state(listed[1], state, value)
    made = Recorder(listed)

    with pytest.raises(ServiceValidationError):
        asyncio.run(
            absence.async_set_absence(made, [f"overkiz_{ZONE}_climate"], START, END)
        )

    assert made.sent == []


def dated(end=None):
    """An appliance that dates its absences, one ending where asked."""
    listed = with_tank(devices())
    main = listed[1]
    main["definition"]["states"] += [
        {"type": "DataState", "qualifiedName": name}
        for name in absence.STATES.values()
    ]
    if end is not None:
        set_state(
            main,
            absence.STATES["end"],
            {"year": end.year, "month": end.month, "day": end.day, "hour": end.hour},
        )
    return Recorder(listed)


def sent_to_main(made):
    ((commands, _),) = made.sent
    return commands[MAIN]


def absence_switch(made):
    return next(s for s in build_switches(made) if s.unique_id.endswith("_absence"))


def test_an_appliance_dating_its_absences_gets_a_switch_and_two_dates_and_no_sensor():
    made = dated()

    assert absence_switch(made).is_on is False
    assert [d.translation_key for d in build_datetimes(made)] == [
        "overkiz_absence_start",
        "overkiz_absence_end",
    ]
    assert not [s for s in build_sensors(made) if "DateTime" in s.unique_id]


def test_the_absence_is_on_while_its_end_is_ahead():
    assert absence_switch(dated(dt_util.now() + timedelta(days=2))).is_on is True
    assert absence_switch(dated(dt_util.now() - timedelta(days=2))).is_on is False


def test_turning_the_absence_on_without_an_end_is_refused():
    made = dated()

    with pytest.raises(ServiceValidationError, match="end of the absence"):
        asyncio.run(absence_switch(made).async_turn_on())
    assert made.sent == []


def test_turning_the_absence_on_sends_the_dates_picked_starting_now_without_a_start():
    made = dated()
    end = (dt_util.now() + timedelta(days=3)).replace(second=0, microsecond=0)
    _, end_entity = build_datetimes(made)
    end_entity.async_write_ha_state = lambda: None

    asyncio.run(end_entity.async_set_value(end))
    assert made.sent == []
    assert end_entity.native_value == end

    asyncio.run(absence_switch(made).async_turn_on())

    (start_step, end_step) = sent_to_main(made)
    local = dt_util.as_local(end)
    assert start_step[0] == "setAbsenceStartDateTime"
    assert end_step == (
        "setAbsenceEndDateTime",
        [
            {
                "year": local.year,
                "month": local.month,
                "day": local.day,
                "hour": local.hour,
                "minute": local.minute,
            }
        ],
    )
    assert made.absence_dates == {}


def test_a_date_changed_during_an_absence_is_sent_at_once():
    made = dated(dt_util.now() + timedelta(days=2))
    _, end_entity = build_datetimes(made)
    end_entity.async_write_ha_state = lambda: None

    asyncio.run(end_entity.async_set_value(dt_util.now() + timedelta(days=5)))

    assert [name for name, _ in sent_to_main(made)] == [
        "setAbsenceStartDateTime",
        "setAbsenceEndDateTime",
    ]


def test_an_absence_set_by_the_action_forgets_the_date_picked_before():
    made = dated()
    _, end_entity = build_datetimes(made)
    end_entity.async_write_ha_state = lambda: None
    asyncio.run(end_entity.async_set_value(dt_util.now() + timedelta(days=9)))

    asyncio.run(absence.async_set_absence(made, [f"overkiz_{MAIN}_x"], START, END))

    assert made.absence_dates == {}


def test_turning_the_absence_off_is_the_cancelling():
    made = dated(dt_util.now() + timedelta(days=2))

    asyncio.run(absence_switch(made).async_turn_off())

    assert sent_to_main(made) == [("cancelAbsence", [])]


def test_only_this_halfs_entities_are_taken_for_an_overkiz_absence():
    assert absence.is_ours(f"overkiz_{ZONE}_climate")
    assert not absence.is_ours("01ABC_152")
    assert not absence.is_ours(None)


# --- the tank as a water heater --------------------------------------------


def water_heater(made):
    (tank,) = build_water_heaters(made)
    return tank


def test_a_heat_pumps_tank_is_off_on_or_boosted():
    made = Recorder(with_tank(devices()))
    tank = water_heater(made)

    assert tank.unique_id == f"overkiz_{TANK}_water_heater"
    assert tank.operation_list == ["off", "on", "boost"]
    assert tank.current_operation == "on"
    assert tank.target_temperature == 48
    assert (tank.min_temp, tank.max_temp) == (30, 65)


def test_a_boilers_tank_offers_the_modes_its_select_does():
    made = Recorder(with_tank(devices(), "boiler"))
    tank = water_heater(made)

    assert tank.operation_list == [
        "off",
        "comfort",
        "eco",
        "internal_scheduling",
        "boost",
    ]
    assert tank.current_operation == "internal_scheduling"


def test_off_and_the_boost_are_read_before_the_mode():
    made = Recorder(with_tank(devices(), "boiler"))
    tank = water_heater(made)

    set_state(made.data[TANK], "core:BoostOnOffState", "on")
    assert tank.current_operation == "boost"

    set_state(made.data[TANK], "core:DHWOnOffState", "off")
    assert tank.current_operation == "off"


def test_choosing_a_mode_on_a_tank_that_is_off_and_boosted_undoes_both_first():
    made = Recorder(with_tank(devices(), "boiler"))
    set_state(made.data[TANK], "core:DHWOnOffState", "off")
    set_state(made.data[TANK], "core:BoostOnOffState", "on")

    asyncio.run(water_heater(made).async_set_operation_mode("eco"))

    ((commands, _),) = made.sent
    assert commands == {
        TANK: [
            ("setDHWOnOffState", ["on"]),
            ("setBoostOnOffState", ["off"]),
            ("setPassAPCDHWMode", ["eco"]),
        ]
    }


def test_the_boost_and_off_are_one_command_each_on_a_running_tank():
    made = Recorder(with_tank(devices()))
    tank = water_heater(made)

    asyncio.run(tank.async_set_operation_mode("boost"))
    asyncio.run(tank.async_set_operation_mode("off"))

    assert [commands for commands, _ in made.sent] == [
        {TANK: [("setBoostOnOffState", ["on"])]},
        {TANK: [("setDHWOnOffState", ["off"])]},
    ]


def test_plain_on_sends_nothing_to_a_tank_already_on():
    made = Recorder(with_tank(devices()))

    asyncio.run(water_heater(made).async_set_operation_mode("on"))

    assert made.sent == []


@pytest.mark.parametrize(
    ("mode", "profile", "command"),
    [
        ("comfort", "eco", "setComfortTargetDHWTemperature"),
        ("eco", "comfort", "setEcoTargetDHWTemperature"),
        ("internalScheduling", "eco", "setEcoTargetDHWTemperature"),
        ("internalScheduling", "comfort", "setComfortTargetDHWTemperature"),
    ],
)
def test_a_temperature_goes_to_the_setpoint_the_tank_is_heating_to(
    mode, profile, command
):
    made = Recorder(with_tank(devices()))
    set_state(made.data[TANK], "io:PassAPCDHWModeState", mode)
    set_state(made.data[TANK], "io:PassAPCDHWProfileState", profile)

    asyncio.run(water_heater(made).async_set_temperature(temperature=52.0))

    ((commands, _),) = made.sent
    assert commands == {TANK: [(command, [52])]}


def test_an_account_without_a_tank_gets_no_water_heater():
    assert build_water_heaters(Recorder(devices())) == []


# --- the execution ---------------------------------------------------------


def started(exec_id="exec-1"):
    return FakeResponse(200, {"execId": exec_id})


RUNNING = FakeResponse(200, {"id": "exec-1", "state": "IN_PROGRESS"})
DONE = FakeResponse(200, None)


def history(**states):
    """The server's record of past executions, by id."""
    return FakeResponse(
        200,
        [
            {"id": exec_id, "state": state, "failureType": kind}
            for exec_id, (state, kind) in states.items()
        ],
    )


CARRIED_OUT = history(**{"exec-1": ("COMPLETED", "NO_FAILURE")})


def test_a_command_goes_out_as_one_group_with_its_parameters():
    session = FakeSession(**{"login": [OK], "exec/apply": [started()]})
    link, _ = connection(session)

    exec_id = asyncio.run(
        link.execute(
            "label",
            [{"deviceURL": ZONE, "commands": [{"name": "x", "parameters": [1]}]}],
        )
    )

    assert exec_id == "exec-1"
    assert session.requests == ["POST login", "POST exec/apply"]
    assert session.bodies == [
        {
            "label": "label",
            "actions": [
                {"deviceURL": ZONE, "commands": [{"name": "x", "parameters": [1]}]}
            ],
        }
    ]


def test_a_command_the_server_dropped_the_session_under_is_sent_again_once():
    session = FakeSession(**{"login": [OK], "exec/apply": [DENIED, started()]})
    link, asked = connection(session)

    asyncio.run(link.execute("label", []))

    assert session.requests == [
        "POST login",
        "POST exec/apply",
        "POST login",
        "POST exec/apply",
    ]
    assert len(asked) == 2


def test_a_command_the_server_will_not_take_fails_with_its_code():
    refused = FakeResponse(400, {"errorCode": "INVALID_API_CALL", "error": "words"})
    session = FakeSession(**{"login": [OK], "exec/apply": [refused]})
    link, _ = connection(session)

    with pytest.raises(Failed, match="INVALID_API_CALL") as caught:
        asyncio.run(link.execute("label", []))

    assert "words" not in str(caught.value)


def writer(session, monkeypatch):
    """A coordinator without Home Assistant under it, and what it slept."""
    link, _ = connection(session)
    made = oc.OverkizCoordinator.__new__(oc.OverkizCoordinator)
    made._connection = link
    made._writing = asyncio.Lock()
    made.writes = deque(maxlen=oc.WRITES_KEPT)
    slept = []
    refreshed = []

    async def sleep(seconds):
        slept.append(seconds)

    async def refresh():
        refreshed.append(list(session.requests))

    monkeypatch.setattr(oc.asyncio, "sleep", sleep)
    made.async_refresh = refresh
    made._read_again_later = lambda: None
    return made, slept, refreshed


def test_a_change_is_waited_for_then_refreshed_then_read(monkeypatch):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started("exec-1"), started("exec-2")],
            "exec/current/exec-1": [RUNNING, DONE],
            "exec/current/exec-2": [DONE],
            "history/executions": [CARRIED_OUT],
        }
    )
    made, slept, refreshed = writer(session, monkeypatch)

    asyncio.run(
        made.async_execute(
            {ZONE: [("setHeatingOnOffState", ["off"])]},
            {ZONE: [("refreshTargetTemperature", [])]},
        )
    )

    assert session.requests == [
        "POST login",
        "POST exec/apply",
        "GET exec/current/exec-1",
        "GET exec/current/exec-1",
        "GET history/executions",
        "POST exec/apply",
        "GET exec/current/exec-2",
    ]
    assert slept == [oc.EXECUTION_POLL, oc.REFRESH_DELAY]
    assert refreshed == [session.requests]
    assert session.bodies[0]["actions"] == [
        {
            "deviceURL": ZONE,
            "commands": [{"name": "setHeatingOnOffState", "parameters": ["off"]}],
        }
    ]
    assert session.bodies[4]["actions"][0]["commands"] == [
        {"name": "refreshTargetTemperature", "parameters": []}
    ]


def test_a_zone_with_nothing_to_read_again_gets_no_second_execution(monkeypatch):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started()],
            "exec/current/exec-1": [DONE],
            "history/executions": [CARRIED_OUT],
        }
    )
    made, _, _ = writer(session, monkeypatch)

    asyncio.run(made.async_execute({ZONE: [("x", [])]}, {ZONE: []}))

    assert session.requests.count("POST exec/apply") == 1


def test_an_execution_that_never_ends_is_given_up_on_and_the_devices_read(
    monkeypatch,
):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started()],
            "exec/current/exec-1": [RUNNING],
        }
    )
    made, slept, refreshed = writer(session, monkeypatch)

    asyncio.run(made.async_execute({ZONE: [("x", [])]}))

    assert len(slept) == oc.EXECUTION_POLLS
    assert len(refreshed) == 1


def test_a_refused_command_is_an_error_somebody_sees(monkeypatch):
    refused = FakeResponse(400, {"errorCode": "INVALID_API_CALL"})
    session = FakeSession(**{"login": [OK], "exec/apply": [refused]})
    made, _, refreshed = writer(session, monkeypatch)

    with pytest.raises(HomeAssistantError, match="INVALID_API_CALL"):
        asyncio.run(made.async_execute({ZONE: [("x", [])]}))

    assert len(refreshed) == 1


def test_too_many_is_said_in_the_servers_words_and_no_others(monkeypatch):
    told = FakeResponse(
        400,
        {"errorCode": "QUOTA_EXCEEDED", "error": "Too many requests, try again later"},
    )
    session = FakeSession(**{"login": [OK], "exec/apply": [told]})
    made, _, _ = writer(session, monkeypatch)

    with pytest.raises(HomeAssistantError) as caught:
        asyncio.run(made.async_execute({ZONE: [("x", [])]}))

    assert "QUOTA_EXCEEDED: Too many requests" in str(caught.value)
    assert "try again later" not in str(caught.value)


def test_an_execution_the_device_failed_is_an_error_and_the_refresh_is_not_sent(
    monkeypatch,
):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started()],
            "exec/current/exec-1": [DONE],
            "history/executions": [history(**{"exec-1": ("FAILED", "CMDDEPRECATED")})],
        }
    )
    made, _, refreshed = writer(session, monkeypatch)

    with pytest.raises(HomeAssistantError, match="CMDDEPRECATED"):
        asyncio.run(
            made.async_execute({ZONE: [("x", [])]}, {ZONE: [("refreshX", [])]})
        )

    assert session.requests.count("POST exec/apply") == 1
    assert len(refreshed) == 1


@pytest.mark.parametrize(
    "record",
    [
        FakeResponse(200, []),
        FakeResponse(500, {"errorCode": "UNSPECIFIED_ERROR"}),
        history(another=("FAILED", "X")),
    ],
)
def test_a_history_that_does_not_say_is_not_a_failure(monkeypatch, record):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started()],
            "exec/current/exec-1": [DONE],
            "history/executions": [record],
        }
    )
    made, _, refreshed = writer(session, monkeypatch)

    asyncio.run(made.async_execute({ZONE: [("x", [])]}))

    assert len(refreshed) == 1


def test_a_failed_refresh_is_not_held_against_the_change(monkeypatch):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started("exec-1"), started("exec-2")],
            "exec/current/exec-1": [DONE],
            "exec/current/exec-2": [DONE],
            "history/executions": [CARRIED_OUT],
        }
    )
    made, _, refreshed = writer(session, monkeypatch)

    asyncio.run(made.async_execute({ZONE: [("x", [])]}, {ZONE: [("refreshX", [])]}))

    assert session.requests.count("GET history/executions") == 1
    assert len(refreshed) == 1


# --- what the dump keeps of a change ---------------------------------------


def test_a_change_is_kept_for_the_dump_with_how_it_ended(monkeypatch):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started()],
            "exec/current/exec-1": [DONE],
            "history/executions": [CARRIED_OUT],
        }
    )
    made, _, _ = writer(session, monkeypatch)

    asyncio.run(made.async_execute({ZONE: [("setHeatingOnOffState", ["off"])]}))

    (kept,) = made.writes
    assert kept["commands"] == {ZONE: [["setHeatingOnOffState", ["off"]]]}
    assert kept["result"] == "done"


def test_a_failed_and_a_refused_change_are_kept_under_their_reason(monkeypatch):
    refused = FakeResponse(400, {"errorCode": "INVALID_API_CALL"})
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started(), refused],
            "exec/current/exec-1": [DONE],
            "history/executions": [history(**{"exec-1": ("FAILED", "CMDDEPRECATED")})],
        }
    )
    made, _, _ = writer(session, monkeypatch)

    for _ in range(2):
        with pytest.raises(HomeAssistantError):
            asyncio.run(made.async_execute({ZONE: [("x", [])]}))

    assert [kept["result"] for kept in made.writes] == [
        "failed: CMDDEPRECATED",
        "failed: INVALID_API_CALL",
    ]


def test_a_change_that_never_ended_is_not_kept_as_done(monkeypatch):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started()],
            "exec/current/exec-1": [RUNNING] * oc.EXECUTION_POLLS,
        }
    )
    made, _, _ = writer(session, monkeypatch)

    asyncio.run(made.async_execute({ZONE: [("x", [])]}))

    assert made.writes[0]["result"] == "still running"


def test_the_dump_carries_the_changes_under_stand_in_addresses():
    kept = [
        {
            "at": "2026-12-10T12:00:00+00:00",
            "commands": {ZONE: [["setHeatingOnOffState", ["off"]]]},
            "result": "done",
        }
    ]

    (told,) = describe_writes(kept, Addresses())

    (url,) = told["commands"]
    assert url == f"io://{REDACTED}/1#{ZONE.partition('#')[2]}"
    assert told["result"] == "done"


def test_a_dump_reads_the_setup_in_the_session_already_open():
    setup = {"gateways": [], "devices": setup_devices()[:2]}
    session = FakeSession(login=[OK], setup=[FakeResponse(200, setup)])
    link, _ = connection(session)
    made = oc.OverkizCoordinator.__new__(oc.OverkizCoordinator)
    made._connection = link
    made.last_update_success = False
    made.last_exception = RuntimeError("Overkiz refused the session: 401")
    made.update_interval = oc.REFUSED_INTERVAL

    told = asyncio.run(made.async_setup_dump(Addresses()))

    assert session.requests == ["POST login", "GET setup"]
    assert told["status"] == 200
    assert told["session"] == "shared"
    assert told["poll"] == {
        "ok": False,
        "error": "Overkiz refused the session: 401",
        "every": 3600.0,
        "failures": [],
    }
    assert len(told["devices"]) == 2


def test_a_dump_the_server_refuses_says_so_and_carries_no_setup():
    session = FakeSession(login=[OK], setup=[DENIED, DENIED])
    link, _ = connection(session)

    answer = asyncio.run(link.setup())

    assert answer.setup is None
    assert answer.error


# --- a zone control, the ducted system the app drives apart ----------------


def zone_control(system="heating", auto="off", **zone_states):
    listed = devices(system, **zone_states)
    main, zone = listed[1], listed[6]
    main["controllableName"] = "io:AtlanticPassAPCZoneControlMainComponent"
    main["widget"] = "AtlanticPassAPCZoneControl"
    main["definition"]["commands"] += [
        {"commandName": name}
        for name in (
            "setHeatingCoolingAutoSwitch",
            "refreshZonesPassAPCHeatingProfile",
            "refreshZonesPassAPCCoolingProfile",
            "refreshZonesTargetTemperature",
        )
    ]
    set_state(main, "core:HeatingCoolingAutoSwitchState", auto)
    zone["definition"]["commands"] += [
        {"commandName": "setHeatingTargetTemperature"},
        {"commandName": "setCoolingTargetTemperature"},
    ]
    set_state(zone, "core:HeatingTargetTemperatureState", 20.0)
    set_state(zone, "core:CoolingTargetTemperatureState", 25.0)
    return listed


def mode_select(made):
    (select,) = [
        found
        for found in build_selects(made)
        if found.unique_id.startswith(f"overkiz_{MAIN}")
    ]
    return select


def test_a_zone_control_zone_is_set_to_manual_and_not_to_comfort():
    climate, made = zone(
        zone_control(io__PassAPCHeatingModeState="internalScheduling")
    )

    assert climate.preset_modes == ["prog", "manual"]
    asyncio.run(climate.async_set_preset_mode("manual"))

    assert sent(made) == [("setPassAPCHeatingMode", ["manu"])]


def test_a_zone_control_zone_is_not_offered_eco():
    climate, made = zone(zone_control(io__PassAPCHeatingModeState="manu"))

    assert "eco" not in climate.preset_modes
    with pytest.raises(HomeAssistantError):
        asyncio.run(climate.async_set_preset_mode("eco"))

    assert made.sent == []


def test_a_zone_control_zone_has_no_program_while_drying():
    climate, _ = zone(zone_control("drying", io__PassAPCCoolingModeState="manu"))

    assert climate.preset_modes == ["manual"]


@pytest.mark.parametrize(
    ("system", "command"),
    [
        ("heating", "setHeatingTargetTemperature"),
        ("cooling", "setCoolingTargetTemperature"),
    ],
)
def test_a_manual_zone_takes_its_setpoint_on_the_side_the_system_is_on(
    system, command
):
    climate, made = zone(
        zone_control(
            system,
            io__PassAPCHeatingModeState="manu",
            io__PassAPCCoolingModeState="manu",
            core__CoolingOnOffState="on",
        )
    )

    asyncio.run(climate.async_set_temperature(temperature=22.5))

    assert sent(made) == [(command, [22.5])]


def test_a_zone_control_is_asked_again_thirty_seconds_later():
    listed = zone_control()

    assert writes.refresh_delay(listed[1]) == 30
    assert writes.refresh_delay(devices()[1]) == 1


def test_a_zone_control_offers_drying_and_auto_and_reads_auto_off_its_switch():
    made = Recorder(zone_control(auto="on"))
    select = mode_select(made)

    assert select.options == ["stop", "heating", "cooling", "drying", "auto"]
    assert select.current_option == "auto"


def test_a_heat_pump_is_offered_neither():
    made = Recorder(devices())
    select = mode_select(made)

    assert select.options == ["stop", "heating", "cooling"]


@pytest.mark.parametrize(
    ("chosen", "sequence", "asked"),
    [
        (
            "cooling",
            [
                ("setHeatingCoolingAutoSwitch", ["off"]),
                ("setPassAPCOperatingMode", ["cooling"]),
            ],
            [
                ("refreshZonesPassAPCCoolingProfile", []),
                ("refreshZonesTargetTemperature", []),
            ],
        ),
        (
            "auto",
            [("setHeatingCoolingAutoSwitch", ["on"]), ("refreshOperatingMode", [])],
            [],
        ),
    ],
)
def test_a_zone_controls_mode_sets_its_auto_switch_first(chosen, sequence, asked):
    made = Recorder(zone_control())
    select = mode_select(made)

    asyncio.run(select.async_select_option(chosen))

    ((commands, refreshes),) = made.sent
    assert commands == {MAIN: sequence}
    assert refreshes == {MAIN: asked}


def test_a_manual_setpoint_a_zone_takes_is_a_number():
    made = Recorder(zone_control())

    keys = {number.translation_key for number in build_numbers(made)}

    assert {"overkiz_heating_target", "overkiz_cooling_target"} <= keys


# --- which program a zone follows ------------------------------------------


SEPARATED = "heatingAndCoolingSeparatedScheduling"


def with_programs(listed, numbers=("1", "3"), mode=SEPARATED):
    main, zone = listed[1], listed[6]
    for number in numbers:
        set_state(main, f"core:TimeProgram{number}State", [])
    set_state(main, "io:ThermalSchedulingModeState", mode)
    zone["definition"]["commands"] += [
        {"commandName": "setActiveHeatingTimeProgram"},
        {"commandName": "setActiveCoolingTimeProgram"},
    ]
    set_state(zone, "core:ActiveHeatingTimeProgramState", "1")
    set_state(zone, "core:ActiveCoolingTimeProgramState", "3")
    return listed


def active(made):
    return [s for s in build_selects(made) if "TimeProgram" in s.unique_id]


def test_a_zone_can_be_given_another_program_per_side_off_by_default():
    made = Recorder(with_programs(devices()))

    heating, cooling = active(made)

    assert heating.options == ["1", "3"]
    assert (heating.current_option, cooling.current_option) == ("1", "3")
    assert heating.entity_registry_enabled_default is False

    asyncio.run(cooling.async_select_option("1"))
    ((commands, _),) = made.sent
    assert commands == {ZONE: [("setActiveCoolingTimeProgram", ["1"])]}


def test_one_program_for_both_sides_leaves_one_choice():
    made = Recorder(
        with_programs(devices(), mode="heatingAndCoolingCommonScheduling")
    )

    assert len(active(made)) == 1


def test_a_heat_pump_holding_one_program_leaves_nothing_to_choose():
    made = Recorder(with_programs(devices(), numbers=("1",)))

    assert active(made) == []


# --- sensors an earlier build made of what is a number now -----------------


def test_a_sensor_whose_state_became_a_control_is_named_for_removal():
    made = Recorder(devices())
    setpoint = f"overkiz_{ZONE}_core:ComfortHeatingTargetTemperatureState"
    kept = f"overkiz_{ZONE}_core:TargetTemperatureState"
    elsewhere = "overkiz_io://0000/1#8_core:ComfortHeatingTargetTemperatureState"

    assert replaced(made, [setpoint, kept, elsewhere, "cozytouch_x"]) == [setpoint]

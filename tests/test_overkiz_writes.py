"""What a change made in Home Assistant sends to an Overkiz device.

The sequences are the Cozytouch app's (Android 3.35.0), read and not
captured : a zone follows the heat pump, so it is turned on and off by the
switch of whichever side the system is on -- heating, or cooling when it
cools or dries ; its mode is written after the switch that turns it on ; a
setpoint goes to the override while one runs, to comfort or eco by the
mode, and starts an override on a program. The heat pump's mode is one
command, and every zone is asked to read itself again afterwards.

None of it has been sent to a real device yet. What is pinned is the
order and the names, so a change to either is deliberate, and that a
command goes out as one execution that is waited for before the devices
are read again.
"""

import asyncio
from types import SimpleNamespace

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

from custom_components.cozytouch.overkiz import coordinator as oc, writes
from custom_components.cozytouch.overkiz.client import Failed
from custom_components.cozytouch.overkiz.climate import build_climates
from custom_components.cozytouch.overkiz.select import build_selects
from custom_components.cozytouch.overkiz.sensor import build_sensors
from custom_components.cozytouch.overkiz.switch import build_switches
from homeassistant.components.climate import ClimateEntityFeature, HVACMode
from homeassistant.exceptions import HomeAssistantError

MAIN = f"{BASE}#1"
ZONE = f"{BASE}#8"

MAIN_COMMANDS = ["setPassAPCOperatingMode", "refreshOperatingMode"]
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
            last_update_success=True,
            sent=[],
        )

    async def async_execute(self, commands, refreshes=None):
        self.sent.append((commands, refreshes))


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


def test_the_presets_are_the_program_and_comfort():
    climate, _ = zone(devices())

    assert climate.preset_modes == ["prog", "comfort"]
    assert climate.preset_mode == "prog"


def test_a_zone_without_a_program_on_this_side_offers_comfort_alone():
    climate, _ = zone(
        devices(
            io__HeatingInternalSchedulingAvailabilityState="unavailable",
            io__PassAPCHeatingModeState="comfort",
        )
    )

    assert climate.preset_modes == ["comfort"]


@pytest.mark.parametrize(
    ("mode", "preset"),
    [("manu", "comfort"), ("comfort", "comfort"), ("eco", "eco"), ("stop", None)],
)
def test_a_mode_reads_as_its_preset(mode, preset):
    climate, _ = zone(devices(io__PassAPCHeatingModeState=mode))

    assert climate.preset_mode == preset


def test_a_running_override_is_the_preset_and_is_listed_while_it_runs():
    climate, _ = zone(devices(core__DerogationOnOffState="on"))

    assert climate.preset_mode == "override"
    assert climate.preset_modes == ["prog", "comfort", "override"]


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
    ("preset", "mode"), [("prog", "internalScheduling"), ("comfort", "comfort")]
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


@pytest.mark.parametrize("preset", ["override", "eco"])
def test_a_preset_that_is_only_shown_is_not_written(preset):
    climate, made = zone(devices())

    with pytest.raises(HomeAssistantError):
        asyncio.run(climate.async_set_preset_mode(preset))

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


# --- the execution ---------------------------------------------------------


def started(exec_id="exec-1"):
    return FakeResponse(200, {"execId": exec_id})


RUNNING = FakeResponse(200, {"id": "exec-1", "state": "IN_PROGRESS"})
DONE = FakeResponse(200, None)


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
    slept = []
    refreshed = []

    async def sleep(seconds):
        slept.append(seconds)

    async def refresh():
        refreshed.append(list(session.requests))

    monkeypatch.setattr(oc.asyncio, "sleep", sleep)
    made.async_refresh = refresh
    return made, slept, refreshed


def test_a_change_is_waited_for_then_refreshed_then_read(monkeypatch):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started("exec-1"), started("exec-2")],
            "exec/current/exec-1": [RUNNING, DONE],
            "exec/current/exec-2": [DONE],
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
    assert session.bodies[3]["actions"][0]["commands"] == [
        {"name": "refreshTargetTemperature", "parameters": []}
    ]


def test_a_zone_with_nothing_to_read_again_gets_no_second_execution(monkeypatch):
    session = FakeSession(
        **{
            "login": [OK],
            "exec/apply": [started()],
            "exec/current/exec-1": [DONE],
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

    assert refreshed == []

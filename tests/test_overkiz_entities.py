"""What the Overkiz side of an account shows in Home Assistant, read-only.

The first tester's account -- an Alfea Extensa R32 behind a Cozytouch V2 --
lists no device in the setup view : everything it has is on Atlantic's
Overkiz server, one address carrying the heat pump, its outside sensor,
three energy meters, one zone and the zone's sensor. The app draws two
tiles for it, the heat pump and the zone, and this pins the same two
devices, with what each one reads.

The devices below are made up in the shape that account answered ; the
values are not its own. Nothing is written yet, so the zone's climate
entity offers the mode it is in and no other where the zone declares no
command ; what a zone that declares them takes is tests/test_overkiz_writes.py.

A device the app drives over Overkiz can show in the setup view too, and
somebody may have added it here : #252's Naema, #229's Alfea. Once the
Overkiz side shows the account's devices that one is removed, so nothing
is shown twice ; a device of any other kind stays.

Also pinned : the session is opened once and again only when the server
drops it -- a 401 that says "too many" or names an unknown account is not
answered with a login -- and a refused session is left alone for an hour.
"""

import asyncio
from datetime import datetime, timedelta
import json
import pathlib
from types import SimpleNamespace

import pytest

from custom_components.cozytouch_cloud import (
    _register_overkiz_devices,
    _retire_overkiz_devices,
)
from custom_components.cozytouch_cloud.account import device_link
from custom_components.cozytouch_cloud.account.coordinator import (
    POLL_INTERVAL as MAGELLAN_POLL,
)
from custom_components.cozytouch_cloud.magellan.client import Client
from custom_components.cozytouch_cloud.overkiz import devices as od
from custom_components.cozytouch_cloud.overkiz.client import (
    ENDPOINT,
    Connection,
    Refused,
    Unreachable,
)
from custom_components.cozytouch_cloud.overkiz.climate import build_climates
from custom_components.cozytouch_cloud.overkiz.coordinator import (
    POLL_INTERVAL,
    OverkizCoordinator,
)
from custom_components.cozytouch_cloud.overkiz.sensor import (
    absence_date,
    build_sensors,
    option,
)
from homeassistant.components.climate import HVACMode
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.util import dt as dt_util

BEAT = POLL_INTERVAL

BASE = "io://1234-5678-9012/4108001"
ZONE_MODES = [
    "absence",
    "auto",
    "comfort",
    "eco",
    "externalScheduling",
    "internalScheduling",
    "manu",
    "stop",
]
ZONE_PROFILES = [
    "absence",
    "comfort",
    "derogation",
    "eco",
    "externalSetpoint",
    "frostprotection",
    "manu",
    "stop",
]
OPERATING_MODES = ["cooling", "drying", "heating", "stop"]


def rows(values):
    return [{"name": name, "value": value} for name, value in values.items()]


def declared(values):
    return {
        "states": [
            {"type": "DiscreteState", "qualifiedName": name, "values": options}
            for name, options in values.items()
        ]
    }


def meter(number, kind, value):
    return {
        "deviceURL": f"{BASE}#{number}",
        "controllableName": f"io:{kind}ElectricalEnergyConsumptionSensor",
        "uiClass": "ElectricitySensor",
        "available": True,
        "states": rows({"core:ElectricEnergyConsumptionState": value}),
        "attributes": rows({"core:MeasuredValueType": "core:ElectricalEnergyInWh"}),
    }


def thermometer(number, name, value):
    return {
        "deviceURL": f"{BASE}#{number}",
        "controllableName": f"io:AtlanticPassAPC{name}TemperatureSensor",
        "uiClass": "TemperatureSensor",
        "available": True,
        "states": rows({"core:TemperatureState": value}),
    }


def setup_devices():
    return [
        {
            "deviceURL": "internal://1234-5678-9012/pod/0",
            "controllableName": "internal:PodMiniComponent",
            "uiClass": "Pod",
            "states": rows({"core:NameState": "Box"}),
        },
        {
            "deviceURL": f"{BASE}#1",
            "label": "Heat pump",
            "controllableName": "io:AtlanticPassAPCHeatPumpMainComponent",
            "widget": "AtlanticPassAPCHeatPump",
            "uiClass": "HeatingSystem",
            "available": True,
            "definition": declared({"io:PassAPCOperatingModeState": OPERATING_MODES}),
            "states": rows(
                {
                    "io:PassAPCOperatingModeState": "heating",
                    "core:ProductModelNameState": "R000000000",
                    "core:ErrorCodeState": 0,
                }
            ),
            "attributes": rows(
                {"core:Manufacturer": "Atlantic Group", "core:FirmwareRevision": "C1"}
            ),
        },
        thermometer(3, "Outside", 8.5),
        meter(4, "Total", 8000000),
        meter(6, "HeatingRelated", 6000000),
        meter(7, "CoolingRelated", 2000000),
        {
            "deviceURL": f"{BASE}#8",
            "label": "Zone 1",
            "controllableName": "io:AtlanticPassAPCHeatingAndCoolingZoneComponent",
            "widget": "AtlanticPassAPCHeatingAndCoolingZone",
            "uiClass": "HeatingSystem",
            "available": True,
            "definition": declared(
                {
                    "io:PassAPCHeatingModeState": ZONE_MODES,
                    "io:PassAPCCoolingModeState": ZONE_MODES,
                    "io:PassAPCHeatingProfileState": ZONE_PROFILES,
                    "io:PassAPCCoolingProfileState": ZONE_PROFILES,
                }
            ),
            "states": rows(
                {
                    "core:TargetTemperatureState": 20.5,
                    "core:HeatingOnOffState": "on",
                    "core:CoolingOnOffState": "off",
                    "io:PassAPCHeatingModeState": "internalScheduling",
                    "io:PassAPCCoolingModeState": "stop",
                    "io:PassAPCHeatingProfileState": "comfort",
                    "io:PassAPCCoolingProfileState": "stop",
                    "core:ComfortHeatingTargetTemperatureState": 20.5,
                    "core:EcoHeatingTargetTemperatureState": 19.0,
                }
            ),
        },
        thermometer(9, "Zone", 20.1),
    ]


def coordinator(devices=None):
    data = {device["deviceURL"]: device for device in devices or setup_devices()}
    return SimpleNamespace(
        data=data,
        domain="cozytouch",
        hass=None,
        config_entry=SimpleNamespace(entry_id="entry123"),
        last_update_success=True,
    )


def by_key(sensors):
    return {sensor.unique_id.removeprefix("overkiz_"): sensor for sensor in sensors}


# --- which tile a device sits under --------------------------------------


def test_the_heat_pump_and_the_zone_are_the_two_tiles():
    devices = coordinator().data

    assert {od.owner(url, devices) for url in devices} == {
        None,
        f"{BASE}#1",
        f"{BASE}#8",
    }


def test_the_sensor_after_a_zone_is_the_zones_and_the_rest_the_heat_pumps():
    devices = coordinator().data

    assert od.owner(f"{BASE}#9", devices) == f"{BASE}#8"
    assert od.owner(f"{BASE}#3", devices) == f"{BASE}#1"
    assert od.owner(f"{BASE}#4", devices) == f"{BASE}#1"
    assert od.zone_sensor(f"{BASE}#8", devices)["deviceURL"] == f"{BASE}#9"


def test_the_gateways_own_components_are_under_no_tile():
    devices = coordinator().data

    assert od.owner("internal://1234-5678-9012/pod/0", devices) is None


# --- sensors --------------------------------------------------------------


def test_every_state_that_reads_makes_a_sensor_and_no_other():
    sensors = by_key(build_sensors(coordinator()))

    assert sorted(sensors) == sorted(
        [
            f"{BASE}#1_io:PassAPCOperatingModeState",
            f"{BASE}#1_core:ErrorCodeState",
            f"{BASE}#3_core:TemperatureState",
            f"{BASE}#4_core:ElectricEnergyConsumptionState",
            f"{BASE}#6_core:ElectricEnergyConsumptionState",
            f"{BASE}#7_core:ElectricEnergyConsumptionState",
            f"{BASE}#8_core:TargetTemperatureState",
            f"{BASE}#8_core:ComfortHeatingTargetTemperatureState",
            f"{BASE}#8_core:EcoHeatingTargetTemperatureState",
            f"{BASE}#8_io:PassAPCHeatingModeState",
            f"{BASE}#8_io:PassAPCCoolingModeState",
            f"{BASE}#8_io:PassAPCHeatingProfileState",
            f"{BASE}#8_io:PassAPCCoolingProfileState",
            f"{BASE}#9_core:TemperatureState",
        ]
    )


def test_a_sensor_lands_on_its_tiles_device():
    sensors = by_key(build_sensors(coordinator()))

    def identifiers(key):
        return sensors[key].device_info["identifiers"]

    assert identifiers(f"{BASE}#4_core:ElectricEnergyConsumptionState") == {
        ("cozytouch", f"{BASE}#1")
    }
    assert identifiers(f"{BASE}#9_core:TemperatureState") == {
        ("cozytouch", f"{BASE}#8")
    }


def test_the_zone_is_reached_through_the_heat_pump_and_carries_its_model():
    sensors = by_key(build_sensors(coordinator()))
    info = sensors[f"{BASE}#8_core:TargetTemperatureState"].device_info

    assert info["name"] == "Zone 1"
    assert info["via_device_id"] == f"registry-id-of-{BASE}#1"
    assert info["model"] == "R000000000"
    assert info["manufacturer"] == "Atlantic Group"


def test_a_zone_names_no_heat_pump_the_registry_does_not_hold(monkeypatch):
    """A `via_device_id` naming nothing raises ; no link is the answer."""
    nothing = SimpleNamespace(async_get_device_by_identifier=lambda *_: None)
    monkeypatch.setattr(device_link.dr, "async_get", lambda hass: nothing)

    sensors = by_key(build_sensors(coordinator()))
    info = sensors[f"{BASE}#8_core:TargetTemperatureState"].device_info

    assert "via_device_id" not in info
    assert "via_device" not in info


def test_the_heat_pump_is_registered_before_the_zone_that_names_it():
    """The platforms start together, and a zone's link is a lookup of its heat
    pump in the registry : setup registers both itself, the heat pump first.
    """
    created = []
    registry = SimpleNamespace(async_get_or_create=lambda **kw: created.append(kw))
    listed = list(reversed(setup_devices()))

    _register_overkiz_devices(
        registry, SimpleNamespace(entry_id="entry123"), coordinator(listed)
    )

    assert [device["identifiers"] for device in created] == [
        {("cozytouch", f"{BASE}#1")},
        {("cozytouch", f"{BASE}#8")},
    ]
    assert {device["config_entry_id"] for device in created} == {"entry123"}
    assert created[1]["via_device_id"] == f"registry-id-of-{BASE}#1"


def test_the_three_meters_are_named_apart_and_read_in_watt_hours():
    sensors = by_key(build_sensors(coordinator()))

    read = {
        number: sensors[f"{BASE}#{number}_core:ElectricEnergyConsumptionState"]
        for number in (4, 6, 7)
    }

    assert [read[n].translation_key for n in (4, 6, 7)] == [
        "overkiz_energy_total",
        "overkiz_energy_heating",
        "overkiz_energy_cooling",
    ]
    assert read[4].native_value == 8000000
    assert read[4].native_unit_of_measurement == "Wh"
    assert read[4].state_class == "total_increasing"


def test_a_meter_that_does_not_say_its_unit_makes_no_sensor():
    devices = setup_devices()
    devices[3]["attributes"] = []

    assert f"{BASE}#4_core:ElectricEnergyConsumptionState" not in by_key(
        build_sensors(coordinator(devices))
    )


def test_the_outside_temperature_is_named_and_the_zones_is_the_temperature():
    sensors = by_key(build_sensors(coordinator()))

    outside = sensors[f"{BASE}#3_core:TemperatureState"]
    zone = sensors[f"{BASE}#9_core:TemperatureState"]

    assert outside.translation_key == "overkiz_outside_temperature"
    assert outside.native_value == 8.5
    assert zone.translation_key is None
    assert zone.native_value == 20.1


def test_an_enumeration_offers_what_the_device_declares_in_snake_case():
    sensors = by_key(build_sensors(coordinator()))
    mode = sensors[f"{BASE}#8_io:PassAPCHeatingModeState"]

    assert mode.options == [option(value) for value in ZONE_MODES]
    assert mode.native_value == "internal_scheduling"


def test_a_value_the_device_did_not_declare_reads_unknown():
    devices = setup_devices()
    devices[1]["states"][0]["value"] = "somethingNew"
    sensors = by_key(build_sensors(coordinator(devices)))

    assert sensors[f"{BASE}#1_io:PassAPCOperatingModeState"].native_value is None


def with_absence(start=None, end=None):
    devices = setup_devices()
    main = devices[1]
    main["definition"]["states"] += [
        {"type": "DataState", "qualifiedName": "core:AbsenceStartDateTimeState"},
        {"type": "DataState", "qualifiedName": "core:AbsenceEndDateTimeState"},
    ]
    if start is not None:
        main["states"] += rows({"core:AbsenceStartDateTimeState": start})
    if end is not None:
        main["states"] += rows({"core:AbsenceEndDateTimeState": end})
    return devices


def test_an_absence_date_the_device_only_declares_makes_a_sensor_reading_unknown():
    sensors = by_key(build_sensors(coordinator(with_absence())))

    assert sensors[f"{BASE}#1_core:AbsenceStartDateTimeState"].native_value is None
    assert sensors[f"{BASE}#1_core:AbsenceEndDateTimeState"].native_value is None


def test_an_absence_date_reads_as_a_moment_of_the_local_clock():
    day = {"day": 24, "month": 12, "year": 2026, "hour": 8, "minute": 30, "second": 0}
    sensors = by_key(build_sensors(coordinator(with_absence(end=day))))

    assert sensors[
        f"{BASE}#1_core:AbsenceEndDateTimeState"
    ].native_value == datetime(
        2026, 12, 24, 8, 30, tzinfo=dt_util.get_default_time_zone()
    )


@pytest.mark.parametrize(
    "value",
    [{}, {"day": 0, "month": 0, "year": 0}, {"day": 31, "month": 2}, "2026-12-24"],
)
def test_an_absence_date_naming_no_day_reads_unknown(value):
    assert absence_date(value) is None


def test_an_absence_date_without_its_year_is_this_years():
    assert absence_date({"day": 24, "month": 12}).year == dt_util.now().year


def test_the_overrides_time_left_is_minutes():
    devices = setup_devices()
    devices[6]["states"] += rows({"io:DerogationRemainingTimeState": 90})
    sensor = by_key(build_sensors(coordinator(devices)))[
        f"{BASE}#8_io:DerogationRemainingTimeState"
    ]

    assert sensor.native_value == 90
    assert sensor.native_unit_of_measurement == "min"


def test_a_device_the_server_reports_unavailable_is_unavailable():
    devices = setup_devices()
    devices[2]["available"] = False
    sensors = by_key(build_sensors(coordinator(devices)))

    assert not sensors[f"{BASE}#3_core:TemperatureState"].available
    assert sensors[f"{BASE}#4_core:ElectricEnergyConsumptionState"].available


def test_a_device_the_setup_stops_listing_is_unavailable():
    fake = coordinator()
    sensors = by_key(build_sensors(fake))
    del fake.data[f"{BASE}#3"]

    sensor = sensors[f"{BASE}#3_core:TemperatureState"]
    assert not sensor.available
    assert sensor.native_value is None


PACKAGE = pathlib.Path(__file__).parent.parent / "custom_components" / "cozytouch_cloud"


@pytest.mark.parametrize(
    "path",
    [PACKAGE / "strings.json", *sorted((PACKAGE / "translations").glob("*.json"))],
    ids=lambda path: path.stem,
)
def test_every_control_is_translated(path):
    names = json.loads(path.read_text())["entity"]

    assert "name" in names["switch"]["overkiz_derogation"]
    assert "name" in names["select"]["overkiz_operating_mode"]
    assert {"stop", "heating", "cooling", "drying"} <= set(
        names["select"]["overkiz_operating_mode"]["state"]
    )
    presets = names["climate"]["overkiz_zone"]["state_attributes"]["preset_mode"]
    assert {"prog", "override"} <= set(presets["state"])


@pytest.mark.parametrize(
    "path",
    [PACKAGE / "strings.json", *sorted((PACKAGE / "translations").glob("*.json"))],
    ids=lambda path: path.stem,
)
def test_every_name_and_every_option_is_translated(path):
    names = json.loads(path.read_text())["entity"]["sensor"]

    for sensor in build_sensors(coordinator()):
        key = sensor.translation_key
        if key is None:
            continue
        assert "name" in names[key]
        for value in getattr(sensor, "_attr_options", None) or []:
            assert value in names[key]["state"]


# --- the zone's climate ---------------------------------------------------


def zone_climate(devices=None):
    (climate,) = build_climates(coordinator(devices))
    return climate


def test_a_zone_is_one_climate_entity_named_after_its_device():
    climate = zone_climate()

    assert climate.unique_id == f"overkiz_{BASE}#8_climate"
    assert climate.name is None
    assert climate.device_info["identifiers"] == {("cozytouch", f"{BASE}#8")}


def test_the_zone_reads_its_setpoint_and_the_sensor_after_it():
    climate = zone_climate()

    assert climate.target_temperature == 20.5
    assert climate.current_temperature == 20.1


@pytest.mark.parametrize(
    ("system", "heating", "cooling", "mode"),
    [
        ("heating", "on", "off", HVACMode.HEAT),
        ("heating", "off", "on", HVACMode.OFF),
        ("cooling", "off", "on", HVACMode.COOL),
        ("drying", "off", "on", HVACMode.COOL),
        ("cooling", "on", "off", HVACMode.OFF),
        ("stop", "on", "off", HVACMode.OFF),
        ("heating", "off", "off", HVACMode.OFF),
    ],
)
def test_the_mode_is_the_zones_switch_for_what_the_system_does(
    system, heating, cooling, mode
):
    devices = setup_devices()
    devices[1]["states"][0]["value"] = system
    for row in devices[6]["states"]:
        if row["name"] == "core:HeatingOnOffState":
            row["value"] = heating
        if row["name"] == "core:CoolingOnOffState":
            row["value"] = cooling

    assert zone_climate(devices).hvac_mode is mode


def test_a_zone_with_no_heat_pump_beside_it_reads_its_own_switches():
    devices = [d for d in setup_devices() if not d["deviceURL"].endswith("#1")]

    assert zone_climate(devices).hvac_mode is HVACMode.HEAT


def test_a_zone_declaring_no_command_offers_only_the_mode_it_is_in():
    climate = zone_climate()

    assert climate.hvac_modes == [HVACMode.HEAT]
    assert not climate.supported_features


# --- the session ----------------------------------------------------------


class FakeResponse:
    def __init__(self, status, body=None):
        self.status = status
        self._body = body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def json(self, content_type=None):
        return self._body


class FakeSession:
    """Answers each route from a queue, the last answer repeating."""

    def __init__(self, **answers):
        self.answers = {route: list(queue) for route, queue in answers.items()}
        self.requests = []
        self.bodies = []

    def _answer(self, method, url):
        route = url.removeprefix(ENDPOINT + "/")
        self.requests.append(f"{method} {route}")
        queue = self.answers[route]
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, Exception):
            raise answer
        return answer

    def post(self, url, **kwargs):
        return self._answer("POST", url)

    def request(self, method, url, json=None, **kwargs):
        self.bodies.append(json)
        return self._answer(method, url)


OK = FakeResponse(200, {})
DENIED = FakeResponse(401, {"errorCode": "RESOURCE_ACCESS_DENIED", "error": "words"})


def connection(session, jwts=None):
    asked = []

    async def fetch_jwt():
        asked.append(True)
        return "a.jwt" if jwts is None else jwts.pop(0)

    return Connection(session, fetch_jwt), asked


def listed():
    return FakeResponse(200, setup_devices())


def test_the_first_read_logs_in_and_the_next_does_not():
    session = FakeSession(**{"login": [OK], "setup/devices": [listed()]})
    link, asked = connection(session)

    asyncio.run(link.devices())
    read = asyncio.run(link.devices())

    assert len(read) == 8
    assert session.requests == ["POST login", "GET setup/devices", "GET setup/devices"]
    assert len(asked) == 1


def test_a_session_the_server_dropped_is_opened_again_once():
    session = FakeSession(
        **{"login": [OK], "setup/devices": [listed(), DENIED, listed()]}
    )
    link, asked = connection(session)

    asyncio.run(link.devices())
    asyncio.run(link.devices())

    assert session.requests == [
        "POST login",
        "GET setup/devices",
        "GET setup/devices",
        "POST login",
        "GET setup/devices",
    ]
    assert len(asked) == 2


def test_a_refused_login_says_the_servers_code_and_not_its_sentence():
    session = FakeSession(login=[DENIED])
    link, _ = connection(session)

    with pytest.raises(Refused, match=r"^RESOURCE_ACCESS_DENIED$"):
        asyncio.run(link.devices())

    assert session.requests == ["POST login"]


def test_a_session_refused_twice_running_is_refused():
    session = FakeSession(**{"login": [OK], "setup/devices": [DENIED]})
    link, _ = connection(session)

    with pytest.raises(Refused):
        asyncio.run(link.devices())

    assert session.requests.count("POST login") == 2


def test_no_token_is_not_a_refusal():
    session = FakeSession()
    link, _ = connection(session, jwts=[None])

    with pytest.raises(Unreachable):
        asyncio.run(link.devices())

    assert session.requests == []


def test_a_network_failure_is_not_a_refusal():
    session = FakeSession(login=[TimeoutError()])
    link, _ = connection(session)

    with pytest.raises(Unreachable):
        asyncio.run(link.devices())


def test_closing_logs_out_only_a_session_that_was_opened():
    session = FakeSession(
        **{"login": [OK], "setup/devices": [listed()], "logout": [OK]}
    )
    link, _ = connection(session)

    asyncio.run(link.close())
    assert session.requests == []

    asyncio.run(link.devices())
    asyncio.run(link.close())
    asyncio.run(link.close())
    assert session.requests == ["POST login", "GET setup/devices", "POST logout"]


# --- the beat -------------------------------------------------------------


def beat(link):
    """A coordinator without Home Assistant under it : only the read is run."""
    made = OverkizCoordinator.__new__(OverkizCoordinator)
    made._connection = link
    made.update_interval = BEAT
    return made


LISTENING = {
    "events/register": [FakeResponse(200, {"id": "heard"})],
    "events/heard/fetch": [FakeResponse(200, [])],
}


def changed(url, **states):
    """One event : a device's states as the feed carries them, typed text."""
    return {
        "name": "DeviceStateChangedEvent",
        "deviceURL": url,
        "deviceStates": [
            {"name": name.replace("__", ":"), "type": kind, "value": value}
            for name, (kind, value) in states.items()
        ],
    }


def test_a_read_is_keyed_by_device_url():
    session = FakeSession(**{"login": [OK], "setup/devices": [listed()]}, **LISTENING)
    link, _ = connection(session)

    data = asyncio.run(beat(link)._async_update_data())

    assert f"{BASE}#8" in data
    assert len(data) == 8


def test_a_refused_session_is_left_alone_for_an_hour_then_asked_again():
    session = FakeSession(
        **{"login": [DENIED, OK], "setup/devices": [listed()]}, **LISTENING
    )
    link, _ = connection(session)
    made = beat(link)

    with pytest.raises(UpdateFailed):
        asyncio.run(made._async_update_data())
    assert made.update_interval == timedelta(hours=1)

    asyncio.run(made._async_update_data())
    assert made.update_interval == BEAT


def test_the_event_feed_beats_with_the_magellan_poll():
    assert timedelta(seconds=MAGELLAN_POLL) == BEAT


@pytest.mark.parametrize(
    "sentence", ["Too many requests, try again later", "No such user account"]
)
def test_a_401_that_is_not_a_dropped_session_is_not_answered_with_a_login(sentence):
    told = FakeResponse(401, {"errorCode": "RESOURCE_ACCESS_DENIED", "error": sentence})
    session = FakeSession(**{"login": [OK], "setup/devices": [listed(), told]})
    link, asked = connection(session)

    asyncio.run(link.devices())
    with pytest.raises(Refused) as caught:
        asyncio.run(link.devices())

    assert len(asked) == 1
    assert session.requests.count("POST login") == 1
    assert "RESOURCE_ACCESS_DENIED: " in str(caught.value)
    assert "try again later" not in str(caught.value)


def test_a_session_the_server_says_ended_is_opened_again():
    ended = FakeResponse(
        401, {"errorCode": "RESOURCE_ACCESS_DENIED", "error": "Not authenticated"}
    )
    session = FakeSession(**{"login": [OK], "setup/devices": [ended, listed()]})
    link, asked = connection(session)

    assert len(asyncio.run(link.devices())) == 8
    assert len(asked) == 2


def test_a_server_that_does_not_answer_is_asked_again():
    session = FakeSession(login=[TimeoutError()])
    link, _ = connection(session)
    made = beat(link)

    with pytest.raises(UpdateFailed):
        asyncio.run(made._async_update_data())

    assert made.update_interval == BEAT


# --- one device, one protocol ---------------------------------------------


def account_entry(subentries):
    removed = []
    entry = SimpleNamespace(
        subentries={
            name: SimpleNamespace(title=name, data={"deviceId": deviceId})
            for name, deviceId in subentries.items()
        }
    )
    hass = SimpleNamespace(
        config_entries=SimpleNamespace(
            async_remove_subentry=lambda entry, subentry_id: removed.append(subentry_id)
        )
    )
    return hass, entry, removed


@pytest.mark.parametrize("productId", [1, 2, 3])
def test_a_device_the_app_drives_over_overkiz_is_removed(productId):
    hass, entry, removed = account_entry({"boiler": 503755})
    account = SimpleNamespace(devices=[{"deviceId": 503755, "productId": productId}])

    _retire_overkiz_devices(hass, entry, account)

    assert removed == ["boiler"]


def test_a_device_of_another_kind_stays():
    hass, entry, removed = account_entry({"boiler": 503755, "tank": 7})
    account = SimpleNamespace(
        devices=[
            {"deviceId": 503755, "productId": 1},
            {"deviceId": 7, "productId": 47},
        ]
    )

    _retire_overkiz_devices(hass, entry, account)

    assert removed == ["boiler"]


def test_a_device_the_setup_view_no_longer_lists_stays():
    hass, entry, removed = account_entry({"gone": 9})

    _retire_overkiz_devices(hass, entry, SimpleNamespace(devices=[]))

    assert removed == []


def test_only_a_read_holding_a_tile_counts_as_showing_devices():
    made = OverkizCoordinator.__new__(OverkizCoordinator)

    made.data = coordinator().data
    assert made.shows_devices()

    made.data = {"internal://x/pod/0": {"uiClass": "Pod"}}
    assert not made.shows_devices()


def test_the_picker_does_not_offer_a_device_overkiz_shows():
    account = SimpleNamespace(
        devices=[
            {"deviceId": 503755, "productId": 1, "modelId": 64, "name": "Boiler"},
            {"deviceId": 7, "productId": 47, "modelId": 1376, "name": "Tank"},
        ]
    )

    offered = Client.device_summaries(account)

    assert [device["deviceId"] for device in offered] == [7]


# --- the heat pump's name -------------------------------------------------


def main_info(label, product):
    devices = setup_devices()
    devices[1]["label"] = label
    devices[1]["states"].append(
        {"name": "io:PassAPCProductTypeState", "value": product}
    )
    sensors = by_key(build_sensors(coordinator(devices)))
    return sensors[f"{BASE}#1_core:ErrorCodeState"].device_info


@pytest.mark.parametrize(
    ("product", "key"),
    [
        ("heatPump", "overkiz_heat_pump"),
        ("boiler", "overkiz_boiler"),
        ("hybrid", "overkiz_hybrid"),
    ],
)
def test_the_servers_placeholder_gives_way_to_the_product_type(product, key):
    """The tester's heat pump came out as `HP_Actuator`, the label the server
    gives a main component nobody named ; his app says heat pump.
    """
    info = main_info("HP_Actuator", product)

    assert info["translation_key"] == key
    assert "name" not in info


def test_a_name_somebody_chose_is_kept():
    info = main_info("Downstairs", "heatPump")

    assert info["name"] == "Downstairs"
    assert "translation_key" not in info


def test_the_placeholder_stays_where_the_type_has_no_name():
    assert main_info("HP_Actuator", "zoneController")["name"] == "HP_Actuator"


@pytest.mark.parametrize(
    "path",
    [PACKAGE / "strings.json", *sorted((PACKAGE / "translations").glob("*.json"))],
    ids=lambda path: path.stem,
)
def test_every_product_name_is_translated(path):
    names = json.loads(path.read_text())["device"]

    assert sorted(names) == [
        "overkiz_boiler",
        "overkiz_heat_pump",
        "overkiz_hot_water",
        "overkiz_hybrid",
    ]


# --- everything once, then what changed -----------------------------------


def test_the_devices_are_listed_once_and_then_only_the_events_are_asked():
    session = FakeSession(**{"login": [OK], "setup/devices": [listed()]}, **LISTENING)
    made = beat(connection(session)[0])

    made.data = asyncio.run(made._async_update_data())
    for _ in range(12):
        asyncio.run(made._async_update_data())

    assert session.requests.count("GET setup/devices") == 1
    assert session.requests.count("POST events/register") == 1
    assert session.requests.count("POST events/heard/fetch") == 13


def test_an_event_moves_the_state_it_names_typed_as_the_setup_types_it():
    event = changed(
        f"{BASE}#8",
        core__TargetTemperatureState=(2, "21.5"),
        io__DerogationRemainingTimeState=(1, "3"),
        io__PassAPCHeatingModeState=(3, "comfort"),
        core__NewState=(10, '[{"monday": []}]'),
    )
    session = FakeSession(
        **{
            "login": [OK],
            "setup/devices": [listed()],
            "events/register": [FakeResponse(200, {"id": "heard"})],
            "events/heard/fetch": [FakeResponse(200, []), FakeResponse(200, [event])],
        }
    )
    made = beat(connection(session)[0])
    made.data = asyncio.run(made._async_update_data())

    data = asyncio.run(made._async_update_data())

    zone = data[f"{BASE}#8"]
    assert od.state(zone, "core:TargetTemperatureState") == 21.5
    assert od.state(zone, "io:DerogationRemainingTimeState") == 3
    assert od.state(zone, "io:PassAPCHeatingModeState") == "comfort"
    assert od.state(zone, "core:NewState") == [{"monday": []}]


@pytest.mark.parametrize(
    ("name", "available"),
    [("DeviceUnavailableEvent", False), ("DeviceAvailableEvent", True)],
)
def test_an_event_says_a_device_went_or_came_back(name, available):
    devices = {f"{BASE}#8": {"deviceURL": f"{BASE}#8", "available": not available}}

    relisted = od.apply_events(devices, [{"name": name, "deviceURL": f"{BASE}#8"}])

    assert devices[f"{BASE}#8"]["available"] is available
    assert relisted is False


def test_an_event_for_a_device_nobody_listed_changes_nothing():
    devices = {}

    assert od.apply_events(devices, [changed("io://x/1#1", a__b=(1, "2"))]) is False
    assert devices == {}


def test_a_device_added_or_removed_has_everything_read_again():
    event = {"name": "DeviceCreatedEvent", "deviceURL": f"{BASE}#12"}
    session = FakeSession(
        **{
            "login": [OK],
            "setup/devices": [listed()],
            "events/register": [FakeResponse(200, {"id": "heard"})],
            "events/heard/fetch": [
                FakeResponse(200, []),
                FakeResponse(200, [event]),
                FakeResponse(200, []),
            ],
        }
    )
    made = beat(connection(session)[0])
    made.data = asyncio.run(made._async_update_data())

    asyncio.run(made._async_update_data())

    assert session.requests.count("GET setup/devices") == 2


def test_a_session_opened_again_reads_everything_and_listens_again():
    ended = FakeResponse(
        401, {"errorCode": "RESOURCE_ACCESS_DENIED", "error": "Not authenticated"}
    )
    session = FakeSession(
        **{
            "login": [OK],
            "setup/devices": [listed()],
            "events/register": [FakeResponse(200, {"id": "heard"})],
            "events/heard/fetch": [
                FakeResponse(200, []),
                ended,
                FakeResponse(200, []),
            ],
        }
    )
    made = beat(connection(session)[0])
    made.data = asyncio.run(made._async_update_data())

    asyncio.run(made._async_update_data())

    assert session.requests.count("POST login") == 2
    assert session.requests.count("POST events/register") == 2
    assert session.requests.count("GET setup/devices") == 2


def test_a_listener_the_server_forgot_is_registered_again_without_a_login():
    forgot = FakeResponse(
        400, {"errorCode": "UNSPECIFIED_ERROR", "error": "No registered event listener"}
    )
    session = FakeSession(
        **{
            "login": [OK],
            "events/register": [FakeResponse(200, {"id": "heard"})],
            "events/heard/fetch": [forgot, FakeResponse(200, [])],
        }
    )
    link, _ = connection(session)

    assert asyncio.run(link.events()) == []
    assert session.requests.count("POST events/register") == 2
    assert session.requests.count("POST login") == 1


def test_a_read_that_fails_is_kept_for_the_dump():
    session = FakeSession(login=[DENIED])
    made = beat(connection(session)[0])
    made.failures = []

    with pytest.raises(UpdateFailed):
        asyncio.run(made._async_update_data())

    assert made.failures[0]["error"].startswith("refused: RESOURCE_ACCESS_DENIED")


def test_a_device_that_reports_its_radio_signal_has_a_sensor_off_by_default():
    devices = setup_devices()
    (main,) = [device for device in devices if device["deviceURL"] == f"{BASE}#1"]
    main["states"] += rows({"core:RSSILevelState": 76.0})

    signal = by_key(build_sensors(coordinator(devices)))[
        f"{BASE}#1_core:RSSILevelState"
    ]

    assert signal.native_value == 76.0
    assert signal.native_unit_of_measurement == "%"
    assert signal.entity_description.entity_registry_enabled_default is False

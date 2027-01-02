"""A stand-in for Atlantic's cloud, built from a diagnostics dump.

Serves the endpoints `account.py` calls, from what a real account reported,
so Home Assistant can be run, restarted and driven against it without a
login to anybody's account. Writes land in memory and are read back by the
next poll.

What the real cloud does beyond storing a write is guessed, and only where
a capture showed the effect :

- 102020 written on any device reaches every room of the account
  (MEMORY.md, settled by capturing the iOS app), and a room that runs takes
  the new service into its own 7 -- the house stops being split.
- 102020 at 0, the app's general stop, takes every room with it : 7 and
  181 to 0 and 166 to 1 (only off permitted), as the 2026-09-28 Navizone
  dump reads five seconds after the stop. What starting again does to the
  rooms has not been seen, so it is not played.
- 152 and 222 on a gateway are mirrored onto its rooms as 100261 and
  100260, which is how the 2026-09-25 Navizone dump reads : the same values,
  changed within the same second.

The consumption endpoint answers with what the dump's `consumptions`
carries, moved forward whole so its latest day is today : a dump taken last
month would otherwise show last month's day as today's. A dump without it
answers an empty list, which is what a setup with no meter is assumed to get.

Anything else -- a programmed absence turning on at its start, a 429 --
is not simulated. This tests the integration's reading of the API, not the
cloud.

    python scripts/test_ha/fake_atlantic.py DUMP.json [--port 8765]
"""

import argparse
import copy
import itertools
import json
import pathlib
import time

from aiohttp import web

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent

# What a gateway write is mirrored onto, on every device it is master of.
MIRRORED_ON_ROOMS = {152: 100261, 222: 100260}

# What reaches every room whichever device it was written on.
HOUSEHOLD_WIDE = (102020,)

# What every room reads once the system is stopped.
STOPPED_ROOM = {7: "0", 181: "0", 166: "1"}


def setup_from_dump(dump: dict) -> dict:
    """The one setup setupviewv2 returns, rebuilt from a diagnostics dump."""
    data = dump["data"]
    setup = copy.deepcopy(data["setup"])
    setup["zones"] = copy.deepcopy(data["zones"])
    setup["devices"] = []

    for device in data["devices"]:
        values = device["capabilities"]["values"]
        dates = device["capabilities"].get("modificationDates", {})
        setup["devices"].append(
            {
                "deviceId": device["deviceId"],
                "name": device["name"],
                "gatewaySerialNumber": f"FAKE-{device['deviceId']}",
                "modelId": device["modelId"],
                "productId": device["productId"],
                "zoneId": device["zoneId"],
                "tags": copy.deepcopy(device.get("tags") or []),
                "customName": device.get("customName"),
                "longName": device.get("longName"),
                "modelFamily": device.get("modelFamily"),
                "productRange": device.get("productRange"),
                "masterDeviceId": device.get("masterDeviceId"),
                "isAvailable": device.get("isAvailable", True),
                "capabilities": [
                    {
                        "capabilityId": int(capabilityId),
                        "value": value,
                        "modificationDate": dates.get(capabilityId),
                    }
                    for capabilityId, value in values.items()
                ],
            }
        )

    return setup


def consumptions_from_dump(dump: dict) -> tuple[int, list]:
    """The status and answer the dump says the consumption endpoint gave."""
    carried = dump["data"].get("consumptions") or {}
    return carried.get("status") or 200, carried.get("answer") or []


def tariffs_from_dump(dump: dict) -> dict[str, tuple[int, object]]:
    """The status and answer the dump says each tariff route gave."""
    carried = dump["data"].get("tariffs") or {}
    return {
        route: (
            (carried.get(route) or {}).get("status") or 200,
            (carried.get(route) or {}).get("answer") or [],
        )
        for route in ("setup", "defaults")
    }


def as_of_today(answer: list, now: float) -> list:
    """The same days, shifted so the latest one starts today at 00:00 UTC."""
    dates = [
        period["date"]
        for series in answer
        for period in series.get("consumptionPeriods", [])
    ]
    if not dates:
        return answer

    shift = int(now) // 86400 * 86400 - max(dates)
    moved = copy.deepcopy(answer)
    for series in moved:
        for period in series.get("consumptionPeriods", []):
            period["date"] += shift
    return moved


# What the Overkiz server answers for an account whose dump carries no
# Overkiz setup of its own (`data.overkizSetup`, in the API's shape, as
# fixture_from_dump.py writes it) : a gateway component and a heat pump with
# one zone, made up in the shape the first tester's account answered
# (docs/decisions.md).
OVERKIZ_COOKIE = "JSESSIONID"
OVERKIZ_BASE = "io://0000-0000-0001/1"
ZONE_MODES = ["absence", "auto", "comfort", "eco", "internalScheduling", "stop"]
ZONE_PROFILES = ["absence", "comfort", "derogation", "eco", "stop"]


def _states(values: dict) -> list[dict]:
    return [{"name": name, "value": value} for name, value in values.items()]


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

DHW_MODES = ["comfort", "eco", "internalScheduling", "manu", "stop"]
DHW_PROFILES = ZONE_PROFILES
DHW_COMMANDS = [
    "setDHWOnOffState",
    "setBoostOnOffState",
    "setPassAPCDHWMode",
    "setComfortTargetDHWTemperature",
    "setEcoTargetDHWTemperature",
    "refreshDHWOnOffState",
    "refreshTargetDHWTemperature",
]
MAIN_COMMANDS = [
    "setPassAPCOperatingMode",
    "setAbsenceHeatingTargetTemperature",
    "setAbsenceCoolingTargetTemperature",
    "setAbsenceStartDateTime",
    "setAbsenceEndDateTime",
    "cancelAbsence",
    "setTimeProgramById",
    "refreshTimeProgramById",
]


def _program(start: str, end: str) -> list[dict]:
    unused = {"start": "00:00", "end": "00:00"}
    return [
        {day: [{"start": start, "end": end}, dict(unused), dict(unused)]}
        for day in (
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
        )
    ]


# The state a command with one parameter writes, as far as the fake goes.
ABSENCE_DATES = {
    "setAbsenceStartDateTime": "core:AbsenceStartDateTimeState",
    "setAbsenceEndDateTime": "core:AbsenceEndDateTimeState",
}

OVERKIZ_WRITES = {
    "setPassAPCOperatingMode": "io:PassAPCOperatingModeState",
    "setHeatingOnOffState": "core:HeatingOnOffState",
    "setCoolingOnOffState": "core:CoolingOnOffState",
    "setPassAPCHeatingMode": "io:PassAPCHeatingModeState",
    "setPassAPCCoolingMode": "io:PassAPCCoolingModeState",
    "setComfortHeatingTargetTemperature": "core:ComfortHeatingTargetTemperatureState",
    "setEcoHeatingTargetTemperature": "core:EcoHeatingTargetTemperatureState",
    "setComfortCoolingTargetTemperature": "core:ComfortCoolingTargetTemperatureState",
    "setEcoCoolingTargetTemperature": "core:EcoCoolingTargetTemperatureState",
    "setDerogatedTargetTemperature": "core:DerogatedTargetTemperatureState",
    "setDerogationOnOffState": "core:DerogationOnOffState",
    "setAbsenceHeatingTargetTemperature": "core:AbsenceHeatingTargetTemperatureState",
    "setAbsenceCoolingTargetTemperature": "core:AbsenceCoolingTargetTemperatureState",
    "setDHWOnOffState": "core:DHWOnOffState",
    "setBoostOnOffState": "core:BoostOnOffState",
    "setPassAPCDHWMode": "io:PassAPCDHWModeState",
    "setComfortTargetDHWTemperature": "core:ComfortTargetDHWTemperatureState",
    "setEcoTargetDHWTemperature": "core:EcoTargetDHWTemperatureState",
    "setDHWMode": "io:DHWModeState",
    "setBoostModeDuration": "core:BoostModeDurationState",
    "setCurrentOperatingMode": "core:OperatingModeState",
    "setTowelDryerOperatingMode": "core:OperatingModeState",
    "setTowelDryerTemporaryState": "io:TowelDryerTemporaryStateState",
}


def _declared(values: dict, commands: tuple | list = ()) -> dict:
    return {
        "commands": [{"commandName": name, "nparams": 1} for name in commands],
        "states": [
            {"type": "DiscreteState", "qualifiedName": name, "values": options}
            for name, options in values.items()
        ],
    }


def _meter(part: int, kind: str, value: int) -> dict:
    return {
        "deviceURL": f"{OVERKIZ_BASE}#{part}",
        "label": f"{kind} meter",
        "controllableName": f"io:{kind}ElectricalEnergyConsumptionSensor",
        "widget": "CumulativeElectricPowerConsumptionSensor",
        "uiClass": "ElectricitySensor",
        "available": True,
        "definition": {"commands": [], "states": []},
        "states": _states({"core:ElectricEnergyConsumptionState": value}),
        "attributes": _states({"core:MeasuredValueType": "core:ElectricalEnergyInWh"}),
    }


def _thermometer(part: int, name: str, value: float) -> dict:
    return {
        "deviceURL": f"{OVERKIZ_BASE}#{part}",
        "label": name,
        "controllableName": f"io:AtlanticPassAPC{name}TemperatureSensor",
        "widget": "TemperatureSensor",
        "uiClass": "TemperatureSensor",
        "available": True,
        "definition": {"commands": [], "states": []},
        "states": _states({"core:TemperatureState": value}),
        "attributes": [],
    }


OVERKIZ_SETUP = {
    "gateways": [{"gatewayId": "0000-0000-0001", "type": 105, "alive": True}],
    "devices": [
        {
            "deviceURL": "internal://0000-0000-0001/pod/0",
            "label": "Box",
            "controllableName": "internal:PodV3Component",
            "widget": "Pod",
            "uiClass": "Pod",
            "definition": {"commands": [], "states": []},
            "states": [{"name": "core:NameState", "type": 3, "value": "Box"}],
        },
        {
            "deviceURL": f"{OVERKIZ_BASE}#1",
            "label": "HP_Actuator",
            "controllableName": "io:AtlanticPassAPCHeatPumpMainComponent",
            "widget": "AtlanticPassAPCHeatPump",
            "uiClass": "HeatingSystem",
            "available": True,
            "definition": {
                "commands": [
                    {"commandName": name, "nparams": 1} for name in MAIN_COMMANDS
                ],
                "states": _declared(
                    {
                        "io:PassAPCOperatingModeState": [
                            "cooling",
                            "drying",
                            "heating",
                            "stop",
                        ]
                    }
                )["states"]
                + [
                    {"type": "DataState", "qualifiedName": name}
                    for name in ABSENCE_DATES.values()
                ],
            },
            "states": _states(
                {
                    "io:PassAPCOperatingModeState": "heating",
                    "io:PassAPCProductTypeState": "heatPump",
                    "core:ProductModelNameState": "R000000000",
                    "core:ErrorCodeState": 0,
                    "io:AbsenceSchedulingAvailabilityState": "available",
                    "io:AbsenceSchedulingModeState": "dateScheduling",
                    "core:AbsenceHeatingTargetTemperatureState": 8.0,
                    "core:AbsenceCoolingTargetTemperatureState": 35.0,
                    "io:ThermalSchedulingModeState": (
                        "heatingAndCoolingSeparatedScheduling"
                    ),
                    "core:TimeProgram1State": _program("06:00", "22:00"),
                    "core:TimeProgram3State": _program("07:00", "22:00"),
                }
            ),
            "attributes": _states(
                {"core:Manufacturer": "Atlantic Group", "core:FirmwareRevision": "C0"}
            ),
        },
        _thermometer(3, "Outside", 8.5),
        _meter(4, "Total", 8000000),
        _meter(6, "HeatingRelated", 6000000),
        _meter(7, "CoolingRelated", 2000000),
        {
            "deviceURL": f"{OVERKIZ_BASE}#8",
            "label": "Zone 1",
            "controllableName": "io:AtlanticPassAPCHeatingAndCoolingZoneComponent",
            "widget": "AtlanticPassAPCHeatingAndCoolingZone",
            "uiClass": "HeatingSystem",
            "available": True,
            "definition": _declared(
                {
                    "io:PassAPCHeatingModeState": ZONE_MODES,
                    "io:PassAPCCoolingModeState": ZONE_MODES,
                    "io:PassAPCHeatingProfileState": ZONE_PROFILES,
                    "io:PassAPCCoolingProfileState": ZONE_PROFILES,
                },
                ZONE_COMMANDS,
            ),
            "states": _states(
                {
                    "core:TargetTemperatureState": 20.5,
                    "core:DerogatedTargetTemperatureState": 21.0,
                    "core:DerogationOnOffState": "off",
                    "io:DerogationRemainingTimeState": 0,
                    "io:HeatingInternalSchedulingAvailabilityState": "available",
                    "io:CoolingInternalSchedulingAvailabilityState": "unavailable",
                    "core:HeatingOnOffState": "on",
                    "core:CoolingOnOffState": "off",
                    "io:PassAPCHeatingModeState": "internalScheduling",
                    "io:PassAPCCoolingModeState": "stop",
                    "io:PassAPCHeatingProfileState": "comfort",
                    "io:PassAPCCoolingProfileState": "stop",
                    "core:ComfortHeatingTargetTemperatureState": 20.5,
                    "core:EcoHeatingTargetTemperatureState": 19.0,
                    "core:ComfortCoolingTargetTemperatureState": 24.0,
                    "core:EcoCoolingTargetTemperatureState": 26.0,
                    "core:ActiveHeatingTimeProgramState": "1",
                    "core:ActiveCoolingTimeProgramState": "3",
                }
            ),
            "attributes": [],
        },
        _thermometer(9, "Zone", 20.1),
        {
            "deviceURL": f"{OVERKIZ_BASE}#2",
            "label": "IO (1#2)",
            "controllableName": "io:AtlanticPassAPCDHWComponent",
            "widget": "AtlanticPassAPCDHW",
            "uiClass": "WaterHeatingSystem",
            "available": True,
            "definition": _declared(
                {
                    "io:PassAPCDHWModeState": DHW_MODES,
                    "io:PassAPCDHWProfileState": DHW_PROFILES,
                },
                DHW_COMMANDS,
            ),
            "states": _states(
                {
                    "io:PassAPCDHWModeState": "internalScheduling",
                    "io:PassAPCDHWProfileState": "eco",
                    "core:ComfortTargetDHWTemperatureState": 55,
                    "core:EcoTargetDHWTemperatureState": 48,
                    "core:TargetDHWTemperatureState": 48,
                    "core:BoostOnOffState": "off",
                    "core:DHWOnOffState": "on",
                }
            ),
            "attributes": [],
        },
    ],
}


def _as_event(name: str, value: object) -> dict:
    """A state as an event carries it : its type's number, its value as text."""
    if isinstance(value, bool):
        return {"name": name, "type": 6, "value": "true" if value else "false"}
    if isinstance(value, int):
        return {"name": name, "type": 1, "value": str(value)}
    if isinstance(value, float):
        return {"name": name, "type": 2, "value": str(value)}
    if isinstance(value, list):
        return {"name": name, "type": 10, "value": json.dumps(value)}
    if isinstance(value, dict):
        return {"name": name, "type": 11, "value": json.dumps(value)}
    return {"name": name, "type": 3, "value": value}


def _hold_setpoint(states: dict) -> None:
    """The setpoint a zone holds : the override's, or its heating mode's."""
    if states["core:DerogationOnOffState"]["value"] == "on":
        source = "core:DerogatedTargetTemperatureState"
    elif states["io:PassAPCHeatingModeState"]["value"] == "eco":
        source = "core:EcoHeatingTargetTemperatureState"
    else:
        source = "core:ComfortHeatingTargetTemperatureState"
    states["core:TargetTemperatureState"]["value"] = states[source]["value"]


class FakeAtlantic:
    """The account's state, and the handlers that read and write it."""

    def __init__(
        self,
        setup: dict,
        consumptions: tuple[int, list] = (200, []),
        tariffs: dict | None = None,
        overkiz: dict | None = None,
    ) -> None:
        self.overkiz = overkiz or OVERKIZ_SETUP
        self.setup = setup
        self.consumptions = consumptions
        self.tariff_answers = tariffs or {"setup": (200, []), "defaults": (200, [])}
        self.executions = itertools.count(1)
        self.overkiz_history: list[dict] = []
        self.overkiz_events: list[dict] = []
        self.log: list[str] = []

    def device(self, deviceId: int) -> dict | None:
        return next(
            (d for d in self.setup["devices"] if d["deviceId"] == deviceId), None
        )

    def store(self, device: dict, capabilityId: int, value: str) -> bool:
        """Set one capability, if the device reports it."""
        for capability in device["capabilities"]:
            if capability["capabilityId"] == capabilityId:
                capability["value"] = value
                capability["modificationDate"] = int(time.time())
                return True
        return False

    def write(self, deviceId: int, capabilityId: int, value: str) -> bool:
        device = self.device(deviceId)
        if device is None or not self.store(device, capabilityId, value):
            return False

        for other in self.setup["devices"]:
            if other.get("masterDeviceId") == deviceId and (
                mirrored := MIRRORED_ON_ROOMS.get(capabilityId)
            ):
                self.store(other, mirrored, value)
            if capabilityId in HOUSEHOLD_WIDE and other is not device:
                self.store(other, capabilityId, value)
            if capabilityId == 102020 and value == "0":
                for stoppedId, stoppedValue in STOPPED_ROOM.items():
                    self.store(other, stoppedId, stoppedValue)
            elif capabilityId == 102020 and self.runs(other):
                self.store(other, 7, value)

        return True

    def runs(self, device: dict) -> bool:
        """Whether a room reports a service of its own other than off."""
        return any(
            c["capabilityId"] == 7 and c["value"] not in (None, "0")
            for c in device["capabilities"]
        )

    async def token(self, request: web.Request) -> web.Response:
        form = await request.post()
        self.log.append(f"login {form.get('username')}")
        return web.json_response(
            {"access_token": "fake", "token_type": "Bearer", "expires_in": 3600}
        )

    async def setup_view(self, request: web.Request) -> web.Response:
        return web.json_response([self.setup])

    async def capabilities(self, request: web.Request) -> web.Response:
        device = self.device(int(request.query.get("deviceId", 0)))
        return web.json_response(device["capabilities"] if device else [])

    async def write_capability(self, request: web.Request) -> web.Response:
        body = await request.json()
        ok = self.write(body["deviceId"], body["capabilityId"], str(body["value"]))
        self.log.append(
            f"write {body['deviceId']} {body['capabilityId']}={body['value']}"
            + ("" if ok else " (not reported, ignored)")
        )
        return web.json_response(next(self.executions), status=201)

    async def execution(self, request: web.Request) -> web.Response:
        return web.json_response({"state": 3})

    async def put_setup(self, request: web.Request) -> web.Response:
        body = await request.json()
        self.setup["absence"] = body.get("absence", {})
        self.log.append(f"absence {self.setup['absence']}")
        return web.Response(status=204)

    async def consumption(self, request: web.Request) -> web.Response:
        status, answer = self.consumptions
        self.log.append(f"consumptions {request.query.get('periodicity')} ({status})")
        if status != 200:
            return web.json_response({"error": "fake"}, status=status)
        return web.json_response(as_of_today(answer, time.time()))

    async def tariffs(self, request: web.Request) -> web.Response:
        status, answer = self.tariff_answers["setup"]
        self.log.append(f"tariffs setup {request.query.get('setupId')} ({status})")
        return web.json_response(answer, status=status)

    async def create_tariffs(self, request: web.Request) -> web.Response:
        """Keep what is posted, not in force until enabled, as Atlantic does."""
        status, held = self.tariff_answers["setup"]
        ids = []
        for posted in await request.json():
            ids.append(max([t["id"] for t in held] + [1000]) + 1)
            held.append(
                {
                    "id": ids[-1],
                    "mode": posted["mode"],
                    "consumptionType": posted["consumptionType"],
                    "active": False,
                    "energyTariffLines": [
                        line | {"name": ""} for line in posted["energyTariffLines"]
                    ],
                }
            )
        self.tariff_answers["setup"] = (status, held)
        self.log.append(f"tariffs create {ids}")
        return web.json_response(ids)

    async def enable_tariffs(self, request: web.Request) -> web.Response:
        ids = [int(each) for each in request.query["tariffids"].split(";")]
        _, held = self.tariff_answers["setup"]
        kinds = {t["consumptionType"] for t in held if t["id"] in ids}
        for each in held:
            if each["consumptionType"] in kinds:
                each["active"] = each["id"] in ids
        self.log.append(f"tariffs enable {request.match_info['id']} {ids}")
        return web.Response(status=204)

    async def default_tariffs(self, request: web.Request) -> web.Response:
        status, answer = self.tariff_answers["defaults"]
        self.log.append(f"tariffs default ({status})")
        return web.json_response(answer, status=status)

    async def fault_table(self, request: web.Request) -> web.Response:
        return web.json_response([])

    async def catalogue(self, request: web.Request) -> web.Response:
        path = ROOT / "scripts" / "capability_catalogue.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines() if line]
        return web.json_response(rows)

    async def overkiz_jwt(self, request: web.Request) -> web.Response:
        self.log.append("overkiz jwt")
        return web.json_response("fake.overkiz.jwt")

    async def overkiz_login(self, request: web.Request) -> web.Response:
        form = await request.post()
        self.log.append(f"overkiz login {form.get('jwt')}")
        response = web.json_response({"success": True})
        response.set_cookie(OVERKIZ_COOKIE, "fake")
        return response

    async def overkiz_setup(self, request: web.Request) -> web.Response:
        if request.cookies.get(OVERKIZ_COOKIE) != "fake":
            self.log.append("overkiz setup refused, no session")
            return web.json_response(
                {"errorCode": "RESOURCE_ACCESS_DENIED"}, status=401
            )
        self.log.append("overkiz setup")
        return web.json_response(self.overkiz)

    async def overkiz_devices(self, request: web.Request) -> web.Response:
        if request.cookies.get(OVERKIZ_COOKIE) != "fake":
            self.log.append("overkiz devices refused, no session")
            return web.json_response(
                {"errorCode": "RESOURCE_ACCESS_DENIED"}, status=401
            )
        self.log.append("overkiz devices")
        return web.json_response(self.overkiz["devices"])

    async def overkiz_apply(self, request: web.Request) -> web.Response:
        """Carry a group of commands out at once : the states they write."""
        if request.cookies.get(OVERKIZ_COOKIE) != "fake":
            return web.json_response(
                {"errorCode": "RESOURCE_ACCESS_DENIED"}, status=401
            )
        body = await request.json()
        devices = {device["deviceURL"]: device for device in self.overkiz["devices"]}
        for action in body["actions"]:
            device = devices[action["deviceURL"]]
            states = {row["name"]: row for row in device["states"]}
            before = {name: row["value"] for name, row in states.items()}
            part = action["deviceURL"].rpartition("#")[2]
            for command in action["commands"]:
                name, parameters = command["name"], command["parameters"]
                self.log.append(f"overkiz exec #{part} {name} {parameters}")
                if name == "setTimeProgramById":
                    number, week = parameters
                    states[f"core:TimeProgram{number}State"]["value"] = week
                if name in OVERKIZ_WRITES:
                    states[OVERKIZ_WRITES[name]]["value"] = parameters[0]
                if name in ABSENCE_DATES:
                    row = {"name": ABSENCE_DATES[name], "value": parameters[0]}
                    states[row["name"]] = row
                    device["states"] = list(states.values())
                if name == "cancelAbsence":
                    for gone in ABSENCE_DATES.values():
                        if gone in states:
                            states[gone]["value"] = {}
                if name == "setTargetTemperature":
                    states["core:TargetTemperatureState"]["value"] = parameters[0]
            if {"core:TargetTemperatureState", "core:DerogationOnOffState"} <= set(
                states
            ):
                _hold_setpoint(states)
            changed = [
                _as_event(name, row["value"])
                for name, row in states.items()
                if row["value"] != before.get(name)
            ]
            if changed:
                self.overkiz_events.append(
                    {
                        "name": "DeviceStateChangedEvent",
                        "deviceURL": action["deviceURL"],
                        "deviceStates": changed,
                    }
                )
        exec_id = f"exec-{next(self.executions)}"
        self.overkiz_history.append(
            {"id": exec_id, "state": "COMPLETED", "failureType": "NO_FAILURE"}
        )
        return web.json_response({"execId": exec_id})

    async def overkiz_listen(self, request: web.Request) -> web.Response:
        if request.cookies.get(OVERKIZ_COOKIE) != "fake":
            return web.json_response(
                {"errorCode": "RESOURCE_ACCESS_DENIED"}, status=401
            )
        self.log.append("overkiz events register")
        return web.json_response({"id": "listener-1"})

    async def overkiz_fetch(self, request: web.Request) -> web.Response:
        """What the commands changed since the last fetch, values as text."""
        if request.cookies.get(OVERKIZ_COOKIE) != "fake":
            return web.json_response(
                {"errorCode": "RESOURCE_ACCESS_DENIED"}, status=401
            )
        events, self.overkiz_events = self.overkiz_events, []
        if events:
            self.log.append(f"overkiz events fetch {len(events)}")
        return web.json_response(events)

    async def overkiz_executions(self, request: web.Request) -> web.Response:
        """Every execution so far : the fake completes them all."""
        return web.json_response(self.overkiz_history)

    async def overkiz_execution(self, request: web.Request) -> web.Response:
        """Nothing is ever still running : the fake carries commands out at once."""
        return web.Response(status=204)

    async def overkiz_logout(self, request: web.Request) -> web.Response:
        self.log.append("overkiz logout")
        return web.json_response({})

    async def journal(self, request: web.Request) -> web.Response:
        """What the integration has done, for whoever drives the test."""
        return web.json_response(self.log)


def application(
    setup: dict,
    consumptions=(200, []),
    tariffs: dict | None = None,
    overkiz: dict | None = None,
) -> web.Application:
    fake = FakeAtlantic(setup, consumptions, tariffs, overkiz)
    app = web.Application()
    app.add_routes(
        [
            web.post("/users/token", fake.token),
            web.get("/magellan/cozytouch/setupviewv2", fake.setup_view),
            web.get("/magellan/capabilities/", fake.capabilities),
            web.post("/magellan/executions/writecapability", fake.write_capability),
            web.get("/magellan/executions/{id}", fake.execution),
            web.put("/magellan/v2/setups/{id}", fake.put_setup),
            web.get("/magellan/setups/{id}/consumptions", fake.consumption),
            web.get("/magellan/tariffs/default", fake.default_tariffs),
            web.get("/magellan/tariffs/", fake.tariffs),
            web.post("/magellan/tariffs", fake.create_tariffs),
            web.put("/magellan/tariffs/{id}/enable", fake.enable_tariffs),
            web.get(
                "/magellan/productmodels/models/{id}/detailederrors", fake.fault_table
            ),
            web.get("/magellan/productmodels/capabilities", fake.catalogue),
            web.get("/magellan/accounts/jwt", fake.overkiz_jwt),
            web.post("/overkiz/login", fake.overkiz_login),
            web.get("/overkiz/setup", fake.overkiz_setup),
            web.get("/overkiz/setup/devices", fake.overkiz_devices),
            web.post("/overkiz/exec/apply", fake.overkiz_apply),
            web.post("/overkiz/events/register", fake.overkiz_listen),
            web.post("/overkiz/events/{id}/fetch", fake.overkiz_fetch),
            web.get("/overkiz/exec/current/{id}", fake.overkiz_execution),
            web.get("/overkiz/history/executions", fake.overkiz_executions),
            web.post("/overkiz/logout", fake.overkiz_logout),
            web.get("/fake/journal", fake.journal),
        ]
    )
    return app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("dump", type=pathlib.Path)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    dump = json.loads(args.dump.read_text())
    web.run_app(
        application(
            setup_from_dump(dump),
            consumptions_from_dump(dump),
            tariffs_from_dump(dump),
            dump["data"].get("overkizSetup"),
        ),
        host="127.0.0.1",
        port=args.port,
    )


if __name__ == "__main__":
    main()

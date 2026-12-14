"""What the diagnostics dump carries of Atlantic's Overkiz server.

A heat pump or a boiler of the PassAPC family (`productId` 1, 2 or 3) shows
in the setup view, and the vendor's app drives it over Overkiz alone. A dump
of such an account logs into the Overkiz server once, reads its setup and
logs out, so a report says what that side names : devices, commands, states.
Nothing is written, and an account whose devices are all of another kind is
never asked.

An account can also list no device at all : the first tester's did, an
Alfea Extensa behind a Cozytouch V2 that only Overkiz knows. The setup flow
used to stop there, so no dump could be taken ; it now adds the account
without a device, and its dump asks Overkiz too.

The setup below is made up in the shape #229's reporter attached, taken
with the official `overkiz` integration : a gateway component, a heat pump
and one of its zones.

Three things are pinned : the requests and their order, what an answer
other than a setup leaves in the dump, and that nothing placing the account
gets through -- the description is a whitelist, so a field the server adds
tomorrow stays out.
"""

import asyncio
from types import SimpleNamespace

import pytest

from custom_components.cozytouch_cloud import config_flow as cf, diagnostics
from custom_components.cozytouch_cloud.account import account as account_module
from custom_components.cozytouch_cloud.account.account import CozytouchAccount
from custom_components.cozytouch_cloud.magellan.client import Client
from custom_components.cozytouch_cloud.magellan.model import driven_over_overkiz
from custom_components.cozytouch_cloud.overkiz import client, dump
from custom_components.cozytouch_cloud.overkiz.client import ENDPOINT, read_setup
from custom_components.cozytouch_cloud.overkiz.dump import Addresses, describe_setup

GATEWAY = "1234-5678-9012"

SETUP = {
    "id": "SETUP-1234-5678-9012",
    "location": {"city": "Somewhere", "latitude": 1.0, "longitude": 2.0},
    "gateways": [
        {
            "gatewayId": GATEWAY,
            "type": 105,
            "alive": True,
            "connectivity": {"status": "OK", "protocolVersion": "2026.4.4"},
            "placeOID": "a-place",
        }
    ],
    "devices": [
        {
            "deviceURL": f"internal://{GATEWAY}/wifi/0",
            "label": "Home wifi",
            "controllableName": "internal:WifiComponent",
            "widget": "Wifi",
            "uiClass": "Wifi",
            "definition": {"commands": [], "states": []},
            "states": [
                {"name": "internal:SignalStrengthState", "type": 1, "value": 62}
            ],
        },
        {
            "deviceURL": f"io://{GATEWAY}/4108001#1",
            "label": "Heat pump",
            "oid": "an-oid",
            "placeOID": "a-place",
            "controllableName": "io:AtlanticPassAPCHeatPumpMainComponent",
            "widget": "AtlanticPassAPCHeatPump",
            "uiClass": "HeatingSystem",
            "type": 1,
            "available": True,
            "enabled": True,
            "definition": {
                "commands": [{"commandName": "setTimeProgramById", "nparams": 2}],
                "states": [
                    {
                        "type": "DiscreteState",
                        "qualifiedName": "io:PassAPCOperatingModeState",
                        "values": ["heating", "stop"],
                    }
                ],
            },
            "states": [
                {"name": "core:NameState", "type": 3, "value": "Heat pump"},
                {"name": "core:DeviceSerialNumberState", "type": 3, "value": "S3R1AL"},
                {"name": "io:PassAPCOperatingModeState", "type": 3, "value": "heating"},
            ],
            "attributes": [
                {"name": "core:FirmwareRevision", "type": 3, "value": "L0123"}
            ],
        },
        {
            "deviceURL": f"io://{GATEWAY}/4108001#8",
            "controllableName": "io:AtlanticPassAPCHeatingAndCoolingZoneComponent",
            "widget": "AtlanticPassAPCHeatingAndCoolingZone",
            "definition": {"commands": [], "states": []},
            "states": [
                {"name": "core:TargetTemperatureState", "type": 2, "value": 20.5}
            ],
        },
    ],
}


@pytest.fixture(autouse=True)
def without_the_account_section(monkeypatch):
    """The stand-in accounts here carry only what their own section reads."""
    monkeypatch.setattr(diagnostics, "describe_account", lambda account, entry: {})



class FakeResponse:
    """One answer : a status and a JSON body."""

    def __init__(self, status=200, body=None):
        self.status = status
        self._body = body

    async def json(self, **kwargs):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body

    async def text(self):
        return self._body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class FakeSession:
    """A session answering by route, recording what it was asked and with what."""

    def __init__(self, **answers):
        self._answers = answers
        self.requests = []
        self.detached = False

    def _answer(self, method, url, **kwargs):
        route = url.removeprefix(ENDPOINT + "/").rpartition("/magellan/")[2]
        self.requests.append((method, route, kwargs.get("data")))
        answer = self._answers.get(route, FakeResponse())
        if isinstance(answer, Exception):
            raise answer
        return answer

    def post(self, url, **kwargs):
        return self._answer("POST", url, **kwargs)

    def get(self, url, **kwargs):
        return self._answer("GET", url, **kwargs)

    def detach(self):
        self.detached = True


def test_the_read_is_a_login_the_setup_and_a_logout():
    session = FakeSession(setup=FakeResponse(body=SETUP))

    answer = asyncio.run(read_setup(session, "a-jwt"))

    assert session.requests == [
        ("POST", "login", {"jwt": "a-jwt"}),
        ("GET", "setup", None),
        ("POST", "logout", None),
    ]
    assert (answer.login, answer.status, answer.error) == (200, 200, None)
    assert answer.setup == SETUP


def test_a_refused_login_stops_there_with_the_servers_code():
    """What an account without an Overkiz device gets (`docs/api-surface.md`).

    The server's sentence is left out : only its code reaches the dump.
    """
    refused = FakeResponse(
        401, {"errorCode": "AUTHENTICATION_ERROR", "error": "Bad credentials"}
    )
    session = FakeSession(login=refused)

    answer = asyncio.run(read_setup(session, "a-jwt"))

    assert [route for _, route, _ in session.requests] == ["login"]
    assert (answer.login, answer.status) == (401, None)
    assert answer.error == "AUTHENTICATION_ERROR"
    assert answer.setup is None


def test_a_refused_setup_still_logs_out():
    session = FakeSession(setup=FakeResponse(503, ValueError("not json")))

    answer = asyncio.run(read_setup(session, "a-jwt"))

    assert [route for _, route, _ in session.requests] == ["login", "setup", "logout"]
    assert (answer.status, answer.error, answer.setup) == (503, None, None)


def test_a_network_failure_is_an_answer_not_an_exception():
    session = FakeSession(login=TimeoutError())

    answer = asyncio.run(read_setup(session, "a-jwt"))

    assert (answer.login, answer.error) == (None, "TimeoutError")


def test_a_failing_logout_does_not_lose_the_setup():
    session = FakeSession(setup=FakeResponse(body=SETUP), logout=TimeoutError())

    assert asyncio.run(read_setup(session, "a-jwt")).setup == SETUP


def test_the_description_names_what_the_devices_declare():
    described = describe_setup(SETUP, Addresses())

    assert described["gateways"] == [
        {
            "type": 105,
            "alive": True,
            "connectivity": {"status": "OK", "protocolVersion": "2026.4.4"},
        }
    ]

    heat_pump = described["devices"][1]
    assert heat_pump == {
        "deviceURL": "io://**REDACTED**/2#1",
        "controllableName": "io:AtlanticPassAPCHeatPumpMainComponent",
        "widget": "AtlanticPassAPCHeatPump",
        "uiClass": "HeatingSystem",
        "type": 1,
        "available": True,
        "enabled": True,
        "commands": {"setTimeProgramById": 2},
        "declaredStates": {
            "io:PassAPCOperatingModeState": {
                "type": "DiscreteState",
                "values": ["heating", "stop"],
            }
        },
        "states": {
            "core:NameState": "**REDACTED**",
            "core:DeviceSerialNumberState": "**REDACTED**",
            "io:PassAPCOperatingModeState": "heating",
        },
        "attributes": {"core:FirmwareRevision": "L0123"},
    }


def test_the_parts_of_one_appliance_share_a_number():
    described = describe_setup(SETUP, Addresses())

    assert [device["deviceURL"] for device in described["devices"]] == [
        "internal://**REDACTED**/1",
        "io://**REDACTED**/2#1",
        "io://**REDACTED**/2#8",
    ]


def test_a_gateway_component_keeps_its_state_names_and_no_value():
    wifi = describe_setup(SETUP, Addresses())["devices"][0]

    assert wifi["states"] == {"internal:SignalStrengthState": "**REDACTED**"}


@pytest.mark.parametrize(
    "secret",
    [GATEWAY, "4108001#", "Somewhere", "Home wifi", "S3R1AL", "an-oid", "a-place"],
)
def test_nothing_that_places_the_account_gets_through(secret):
    assert secret not in str(describe_setup(SETUP, Addresses()))


@pytest.mark.parametrize(
    ("productId", "overkiz"),
    [(1, True), (2, True), (3, True), (4, False), (63, False), (None, False)],
)
def test_the_pass_apc_products_are_the_ones_driven_over_overkiz(productId, overkiz):
    """Boiler, heat pump and hybrid, as the vendor's app types them : it
    builds no Magellan device for the three (`docs/decisions.md`).
    """
    assert driven_over_overkiz(productId) is overkiz


def make_entry(devices, jwt="a-jwt"):
    asked = []

    async def fetch_overkiz_jwt():
        asked.append("jwt")
        return jwt

    account = SimpleNamespace(
        online=True,
        outage_report=dict,
        write_refusals=[],
        writes=[],
        consumptions=[
            {"deviceId": 7, "deviceUrl": f"io://{GATEWAY}/4108001#1"},
        ],
        consumptions_status=200,
        consumption_declared=lambda: None,
        fetch_capability_catalogue=lambda: asyncio.sleep(0, {}),
        fetch_tariffs=lambda: asyncio.sleep(0, {"setup": None, "defaults": None}),
        tariff_writes=[],
        fetch_overkiz_jwt=fetch_overkiz_jwt,
        devices=devices,
    )
    account.may_be_on_overkiz = lambda: Client.may_be_on_overkiz(account)
    entry = SimpleNamespace(
        runtime_data=SimpleNamespace(
            account=account, magellan=account, hubs={}, overkiz=None
        ),
        options={},
        data={},
        subentries={},
    )
    return entry, asked


def take_dump(monkeypatch, entry, session):
    monkeypatch.setattr(dump, "async_create_clientsession", lambda hass, **kw: session)
    return asyncio.run(diagnostics.async_get_config_entry_diagnostics(None, entry))


def test_an_account_with_a_pass_apc_device_gets_its_overkiz_setup(monkeypatch):
    """And the series of the Magellan device points at the Overkiz one."""
    entry, _ = make_entry([{"deviceId": 7, "productId": 2}])
    session = FakeSession(setup=FakeResponse(body=SETUP))

    taken = take_dump(monkeypatch, entry, session)

    assert taken["overkizSetup"]["login"] == 200
    assert taken["overkizSetup"]["devices"][1]["deviceURL"] == "io://**REDACTED**/2#1"
    assert taken["overkiz"][7]["url"] == "io://**REDACTED**/2#1"
    assert session.detached


def test_an_account_listing_no_device_asks_too(monkeypatch):
    entry, _ = make_entry([])
    session = FakeSession(setup=FakeResponse(body=SETUP))

    taken = take_dump(monkeypatch, entry, session)

    assert taken["overkizSetup"]["login"] == 200
    assert len(taken["overkizSetup"]["devices"]) == 3


def make_flow(devices):
    flow = cf.ConfigFlow()
    flow._credentials = {"username": "someone@example.test", "password": "pw"}
    flow._devices = devices
    flow.async_show_form = lambda **kwargs: {"type": "form", **kwargs}
    flow.async_create_entry = lambda **kwargs: {"type": "create_entry", **kwargs}
    return flow


def test_an_account_listing_no_device_can_still_be_added():
    """One step that says why, then an entry without a device : what a dump
    needs, and nothing that would make entities.
    """
    flow = make_flow([])

    shown = asyncio.run(flow.async_step_devices())
    assert (shown["type"], shown["step_id"]) == ("form", "empty")

    created = asyncio.run(flow.async_step_empty({}))
    assert created == {
        "type": "create_entry",
        "title": "someone@example.test",
        "data": {"username": "someone@example.test", "password": "pw"},
    }


def test_an_account_with_a_device_is_still_asked_which_to_add():
    flow = make_flow([{"deviceId": 7, "name": "Hub", "model": "HUB Navizone"}])

    shown = asyncio.run(flow.async_step_devices())

    assert shown["step_id"] == "devices"


def test_an_account_without_one_never_asks(monkeypatch):
    entry, asked = make_entry([{"deviceId": 7, "productId": 63}])
    session = FakeSession()

    taken = take_dump(monkeypatch, entry, session)

    assert taken["overkizSetup"] is None
    assert asked == []
    assert session.requests == []


def test_a_refused_login_is_what_the_dump_says(monkeypatch):
    entry, _ = make_entry([{"deviceId": 7, "productId": 1}])
    refused = FakeResponse(401, {"errorCode": "AUTHENTICATION_ERROR"})
    session = FakeSession(login=refused)

    taken = take_dump(monkeypatch, entry, session)

    assert taken["overkizSetup"] == {
        "login": 401,
        "status": None,
        "error": "AUTHENTICATION_ERROR",
    }


def test_no_token_means_no_login(monkeypatch):
    entry, _ = make_entry([{"deviceId": 7, "productId": 1}], jwt=None)
    session = FakeSession()

    taken = take_dump(monkeypatch, entry, session)

    assert taken["overkizSetup"] == {"error": "no token"}
    assert session.requests == []


@pytest.mark.parametrize(
    ("answer", "jwt"),
    [
        (FakeResponse(body='"aaa.bbb.ccc"'), "aaa.bbb.ccc"),
        (FakeResponse(body=""), None),
        (FakeResponse(403, "no"), None),
        (TimeoutError(), None),
    ],
)
def test_the_token_is_atlantics_answer_without_its_quotes(monkeypatch, answer, jwt):
    """One GET on the Magellan host, with the token the account already
    holds : no password is sent, so a refusal here cannot lock anything.
    """
    session = FakeSession(**{"accounts/jwt": answer})
    monkeypatch.setattr(account_module, "async_get_clientsession", lambda hass: session)
    account = CozytouchAccount(SimpleNamespace(), "someone@example.test", "pw")

    assert asyncio.run(account.fetch_overkiz_jwt()) == jwt
    assert [route for _, route, _ in session.requests] == ["accounts/jwt"]


def test_the_endpoint_is_the_one_atlantic_accounts_live_on():
    assert client.ENDPOINT == (
        "https://ha110-1.overkiz.com/enduser-mobile-web/enduserAPI"
    )

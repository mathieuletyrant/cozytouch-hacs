"""What a cloud that stops answering costs: the session, the values, a notice.

On 14 December 2026, from 09:15 to 09:24, Atlantic's backend answered 504 and
timed out behind its gateway, and the official app showed a server error too
(#307). Every failed poll here dropped `online`, so each next one spent a
`POST /users/token` -- a login every 75 seconds into a cloud that was down --
and every entity went unavailable on the first miss.

Pinned here: a 5xx or a timeout keeps the session and the token, waits longer
each time (60, 120, 240, then 300 s), and holds the last values for
`OUTAGE_GRACE` after the last read; past it, or with nothing ever read, the
devices go unavailable as before. A 401 still asks for a login, a refused
password still asks for reauth. The repair notice is raised only when the
status page agrees the outage is Atlantic's.

The fakes are this file's own, like the ones in `tests/test_polling.py`, so a
change there cannot quietly rewrite what these say.
"""

import asyncio
from datetime import timedelta
from types import SimpleNamespace

import pytest

from custom_components.cozytouch_cloud.account import (
    account as account_module,
    coordinator as coordinator_module,
    outage as outage_module,
)
from custom_components.cozytouch_cloud.account.account import (
    OUTAGE_BACKOFF,
    OUTAGE_GRACE,
    CozytouchAccount,
    CozytouchUnavailable,
)
from custom_components.cozytouch_cloud.account.coordinator import AccountCoordinator
from custom_components.cozytouch_cloud.magellan.client import Client
from custom_components.cozytouch_cloud.magellan.hub import Hub
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed

TOKEN_OK = {"token_type": "Bearer", "access_token": "a-token", "expires_in": 3600}

SETUP_VIEW = [
    {
        "id": 1,
        "name": "Home",
        "devices": [
            {
                "deviceId": 1,
                "name": "ROOM_1",
                "gatewaySerialNumber": "1234-5678-0000",
                "modelId": 557,
                "productId": 65,
                "zoneId": 1,
                "capabilities": [{"capabilityId": 100, "value": "18"}],
            }
        ],
        "zones": [],
    }
]


class Answer:
    """One answer : a status and a body, JSON or not."""

    def __init__(self, payload, status=200):
        self._payload = payload
        self.status = status
        self.headers = {}

    async def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload

    async def text(self):
        return str(self._payload)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class NoAnswer:
    """A request that times out."""

    async def __aenter__(self):
        raise TimeoutError

    async def __aexit__(self, *exc):
        return False


GATEWAY_TIMEOUT = Answer("<html>504 Gateway Time-out</html>", status=504)


class Session:
    """Answers from a script, and remembers what was asked."""

    def __init__(self, answers):
        self.answers = answers
        self.requests = []

    def _answer(self, url):
        self.requests.append(url)
        for tail, answer in self.answers.items():
            if tail in url:
                return answer
        raise AssertionError(f"no scripted answer for {url}")

    def post(self, url, **kwargs):
        return self._answer(url)

    def get(self, url, **kwargs):
        return self._answer(url)

    def logins(self):
        return [url for url in self.requests if "/users/token" in url]

    def setup_views(self):
        return [url for url in self.requests if "setupviewv2" in url]


class Device:
    """A hub that records what the account told it."""

    def __init__(self):
        self.updates = 0
        self.errors = []
        self.refreshed = 0

    async def async_account_updated(self):
        self.updates += 1

    def async_set_update_error(self, err):
        self.errors.append(err)

    def async_update_listeners(self):
        self.refreshed += 1


@pytest.fixture(autouse=True)
def no_jitter(monkeypatch):
    """The spread is random ; the steps are what these pin."""
    monkeypatch.setattr(account_module.random, "uniform", lambda low, high: 1.0)


def connected(monkeypatch):
    """An account that logged in and read its setup once."""
    session = Session(
        {
            "/users/token": Answer(TOKEN_OK),
            "setupviewv2": Answer(SETUP_VIEW),
            "/consumptions": Answer([]),
        }
    )
    monkeypatch.setattr(account_module, "async_get_clientsession", lambda hass: session)
    account = CozytouchAccount(SimpleNamespace(), "someone@example.test", "pw")
    account.client = Client(account)
    assert asyncio.run(account.connect()) is True
    asyncio.run(account.refresh_consumptions())
    session.requests.clear()
    return account, session


def coordinator_over(account, devices):
    coordinator = object.__new__(AccountCoordinator)
    coordinator._account = account
    coordinator._hubs = devices
    coordinator._settle_unsubs = []
    coordinator.hass = None
    coordinator._entry = None
    coordinator._published = None
    return coordinator


def poll(coordinator):
    asyncio.run(coordinator._async_update_data())


def time_passes(account):
    """The backoff is over ; nothing else moves."""
    account._outage_until = 0


# --- the session survives -------------------------------------------------


@pytest.mark.parametrize("unanswered", [GATEWAY_TIMEOUT, NoAnswer()])
def test_an_unanswered_poll_keeps_the_session_and_spends_no_login(
    monkeypatch, unanswered
):
    """This morning's loop : a login per poll into a cloud that was down."""
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = unanswered
    coordinator = coordinator_over(account, {"a": Device()})

    for _ in range(4):
        poll(coordinator)
        time_passes(account)

    assert session.logins() == []
    assert account.online is True
    assert account.failures == 4


def test_a_504_then_an_answer_is_one_blip_and_nothing_more(monkeypatch):
    account, session = connected(monkeypatch)
    device = Device()
    coordinator = coordinator_over(account, {"a": device})

    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    poll(coordinator)
    assert account.reachable is False
    assert "HTTP 504" in account.last_error

    time_passes(account)
    session.answers["setupviewv2"] = Answer(SETUP_VIEW)
    poll(coordinator)

    assert device.errors == []
    assert device.updates == 1
    assert account.reachable is True
    assert (account.failures, account.last_error, account.failing_since) == (
        0,
        None,
        None,
    )


def test_the_wait_doubles_up_to_five_minutes(monkeypatch):
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = NoAnswer()
    coordinator = coordinator_over(account, {"a": Device()})

    waits = []
    for _ in range(6):
        poll(coordinator)
        waits.append(round(account.outage_remaining, -1))
        time_passes(account)

    assert waits == [*OUTAGE_BACKOFF, OUTAGE_BACKOFF[-1], OUTAGE_BACKOFF[-1]]


def test_nothing_is_asked_while_waiting(monkeypatch):
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    coordinator = coordinator_over(account, {"a": Device()})

    poll(coordinator)
    session.requests.clear()
    for _ in range(3):
        poll(coordinator)

    assert session.requests == []
    assert account.failures == 1


# --- the values hold, for a while -----------------------------------------


def test_the_devices_keep_their_values_within_the_grace(monkeypatch):
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    device = Device()

    poll(coordinator_over(account, {"a": device}))

    assert device.errors == []
    # Told, so the connectivity sensor reads the outage.
    assert device.refreshed == 1
    assert account.client.devices[0]["capabilities"][0]["value"] == "18"


def test_past_the_grace_every_device_goes_unavailable(monkeypatch):
    account, session = connected(monkeypatch)
    account.last_poll -= timedelta(seconds=OUTAGE_GRACE + 1)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    devices = {"a": Device(), "b": Device()}

    with pytest.raises(UpdateFailed):
        poll(coordinator_over(account, devices))

    assert [len(device.errors) for device in devices.values()] == [1, 1]


def test_the_grace_counts_from_the_last_read_not_the_failures(monkeypatch):
    """Five failures a minute after a read hold ; one an hour after does not."""
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = NoAnswer()
    device = Device()
    coordinator = coordinator_over(account, {"a": device})

    for _ in range(5):
        poll(coordinator)
        time_passes(account)
    assert device.errors == []

    account.last_poll -= timedelta(hours=1)
    with pytest.raises(UpdateFailed):
        poll(coordinator)


def test_an_answer_after_the_grace_brings_everything_back(monkeypatch):
    account, session = connected(monkeypatch)
    account.last_poll -= timedelta(seconds=OUTAGE_GRACE + 1)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    device = Device()
    coordinator = coordinator_over(account, {"a": device})

    with pytest.raises(UpdateFailed):
        poll(coordinator)

    time_passes(account)
    session.answers["setupviewv2"] = Answer(SETUP_VIEW)
    poll(coordinator)

    assert device.updates == 1
    assert account.reachable is True


def test_nothing_ever_read_is_never_held(monkeypatch):
    """A start during an outage : no value to stand in, so unavailable."""
    session = Session({"/users/token": Answer(TOKEN_OK), "setupviewv2": NoAnswer()})
    monkeypatch.setattr(account_module, "async_get_clientsession", lambda hass: session)
    account = CozytouchAccount(SimpleNamespace(), "someone@example.test", "pw")
    device = Device()

    with pytest.raises(UpdateFailed):
        poll(coordinator_over(account, {"a": device}))

    assert account.last_poll is None
    assert len(device.errors) == 1


def test_a_targeted_refresh_holds_too(monkeypatch):
    """The refresh a write asks for, on a cloud that just stopped answering."""
    account, session = connected(monkeypatch)
    session.answers["/magellan/capabilities/"] = GATEWAY_TIMEOUT
    hub = object.__new__(Hub)
    hub._client = account.client
    hub._account = account
    hub._deviceId = 1

    asyncio.run(Hub._async_update_data(hub))

    assert account.failures == 1
    assert account.online is True


def test_a_targeted_refresh_holds_when_the_token_expired_mid_outage(monkeypatch):
    """The refresh a write asks for, with the session dropped by an expiry.

    The reconnect is refused while the outage lasts ; the poll holds the
    values then, and so must the refresh (AI review on #309).
    """
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    poll(coordinator_over(account, {"a": Device()}))
    account.online = False
    hub = object.__new__(Hub)
    hub._client = account.client
    hub._account = account
    hub._deviceId = 1

    asyncio.run(Hub._async_update_data(hub))

    assert session.logins() == []


def test_a_targeted_refresh_past_the_grace_fails(monkeypatch):
    account, session = connected(monkeypatch)
    account.last_poll -= timedelta(seconds=OUTAGE_GRACE + 1)
    session.answers["/magellan/capabilities/"] = NoAnswer()
    hub = object.__new__(Hub)
    hub._client = account.client
    hub._account = account
    hub._deviceId = 1

    with pytest.raises(UpdateFailed):
        asyncio.run(Hub._async_update_data(hub))


# --- what still asks for a login ------------------------------------------


def test_a_401_on_the_setup_view_still_drops_the_session(monkeypatch):
    """A rejected token is the session's problem, and a login is its answer."""
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = Answer({"errorCode": "INVALID_TOKEN"}, status=401)

    with pytest.raises(UpdateFailed):
        poll(coordinator_over(account, {"a": Device()}))

    assert account.online is False
    assert account.failures == 0


def test_a_login_answered_5xx_is_an_outage_not_a_refusal(monkeypatch):
    """Only `invalid_grant` says the password is wrong ; a 504 says nothing."""
    account, session = connected(monkeypatch)
    account.online = False
    session.answers["/users/token"] = GATEWAY_TIMEOUT
    device = Device()

    poll(coordinator_over(account, {"a": device}))

    assert account.failures == 1
    assert device.errors == []


def test_a_refused_password_still_asks_for_reauth_during_an_outage(monkeypatch):
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    coordinator = coordinator_over(account, {"a": Device()})
    poll(coordinator)

    time_passes(account)
    account.online = False
    session.answers["/users/token"] = Answer({"error": "invalid_grant"})

    with pytest.raises(ConfigEntryAuthFailed):
        poll(coordinator)


def test_a_reconnect_waits_out_the_outage_too(monkeypatch):
    """A token that expires mid-outage does not restart the login loop."""
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    coordinator = coordinator_over(account, {"a": Device()})
    poll(coordinator)

    account.online = False
    session.requests.clear()
    poll(coordinator)

    assert session.logins() == []


# --- the notice -----------------------------------------------------------


def coordinator_with_status(monkeypatch, account, status):
    """A coordinator whose status page says `status`, counting the asks."""
    asked, raised, cleared = [], [], []

    async def cloud_status(hass):
        asked.append(hass)
        return status

    monkeypatch.setattr(coordinator_module, "async_cloud_status", cloud_status)
    monkeypatch.setattr(coordinator_module, "async_raise_outage", raised.append)
    monkeypatch.setattr(coordinator_module, "async_clear_outage", cleared.append)
    coordinator = coordinator_over(account, {"a": Device()})
    coordinator.hass = "hass"
    return coordinator, asked, raised, cleared


def test_the_notice_needs_the_status_page_to_agree(monkeypatch):
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT

    coordinator, asked, raised, _ = coordinator_with_status(
        monkeypatch, account, "operational"
    )
    poll(coordinator)
    assert (len(asked), raised) == (1, [])

    coordinator, asked, raised, _ = coordinator_with_status(
        monkeypatch, account, "outage"
    )
    poll(coordinator)
    assert raised == ["hass"]


def test_the_status_page_is_asked_once_every_five_minutes(monkeypatch):
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = NoAnswer()
    coordinator, asked, _, _ = coordinator_with_status(monkeypatch, account, None)

    for _ in range(5):
        poll(coordinator)
        time_passes(account)

    assert len(asked) == 1


def test_a_healthy_poll_never_asks_the_status_page_and_clears_the_notice(
    monkeypatch,
):
    account, _ = connected(monkeypatch)
    coordinator, asked, _, cleared = coordinator_with_status(
        monkeypatch, account, "outage"
    )

    poll(coordinator)

    assert asked == []
    assert cleared == ["hass"]


def test_the_status_page_down_costs_nothing(monkeypatch):
    """An answer that is not the page's is no answer at all."""
    calls = []

    class Down:
        def get(self, url, **kwargs):
            calls.append(url)
            return NoAnswer()

    monkeypatch.setattr(outage_module, "async_get_clientsession", lambda hass: Down())

    assert asyncio.run(outage_module.async_cloud_status("hass")) is None
    assert calls == ["https://status.cozytouch.workers.dev/api/status"]


def test_the_dump_says_whether_the_values_are_held(monkeypatch):
    account, session = connected(monkeypatch)
    session.answers["setupviewv2"] = GATEWAY_TIMEOUT
    with pytest.raises(CozytouchUnavailable):
        asyncio.run(account.refresh_setup())

    report = account.outage_report()

    assert report["failures"] == 1
    assert report["holding"] is True
    assert report["nextTryIn"] == OUTAGE_BACKOFF[0]
    assert "HTTP 504" in report["lastError"]

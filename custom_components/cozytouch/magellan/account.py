"""The Atlantic Cozytouch account a config entry is built on.

One account, one login, one setup view : `setupviewv2` describes the whole
account and not the device that fetched it. The per-device half stays on `Hub`.
See docs/decisions.md.
"""

from __future__ import annotations

import asyncio
from collections import deque
import copy
from datetime import UTC, datetime
import json
import logging
import random
from typing import Any

from aiohttp import ClientError, ClientTimeout, ContentTypeError, FormData

from homeassistant import exceptions
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .capability_table import CAPABILITIES
from .const import COZYTOUCH_ATLANTIC_API, COZYTOUCH_CLIENT_ID
from .model import CozytouchDeviceType, driven_over_overkiz, get_device_model_infos

_LOGGER = logging.getLogger(__name__)


def token_form(username: str, password: str) -> dict[str, str]:
    """The fields of a password login, scope as the app sends it.

    See docs/decisions.md.
    """
    return {
        "grant_type": "password",
        "scope": f"openid device_{int(datetime.now(UTC).timestamp())}",
        "username": "GA-PRIVATEPERSON/" + username,
        "password": password,
    }

# Timeout for all HTTP requests. Without this, a hung Atlantic API server
# will stall a poll forever, blocking every subsequent one.
REQUEST_TIMEOUT = ClientTimeout(total=30)

# A write's requests, its POST and its execution polls, wait longer. See
# docs/decisions.md.
WRITE_TIMEOUT = ClientTimeout(total=60)

# How long a confirmed write outranks the setup view, in seconds. The lag
# between the two is not documented anywhere; see docs/decisions.md.
PENDING_WRITE_GRACE = 60.0

# How many times an execution is polled, and how many seconds apart, before a
# write is counted as not carried out : the vendor app's two minutes. See
# docs/decisions.md.
EXECUTION_POLLS = 60
EXECUTION_POLL_INTERVAL = 2

# How long to stop asking after a 429 that does not say. A guess, deliberately
# long -- see docs/decisions.md.
RATE_LIMIT_BACKOFF = 300.0

# How long to wait after Atlantic did not answer -- a 5xx, a timeout, no
# connection -- by how many requests failed in a row ; the last step repeats.
# Spread by a tenth either way. See docs/decisions.md.
OUTAGE_BACKOFF = (60.0, 120.0, 240.0, 300.0)
OUTAGE_JITTER = 0.1

# How long the last values stand in for a cloud that stopped answering, from
# the last setup view read, in seconds. See docs/decisions.md.
OUTAGE_GRACE = 600.0

# How many refused writes the diagnostics dump carries. See docs/decisions.md.
WRITE_REFUSALS_KEPT = 20

# How many writes, landed or not, the dump carries, and how much of an answer
# that is not JSON it keeps. See docs/decisions.md.
WRITES_KEPT = 20
ANSWER_TEXT_KEPT = 2000

# What a throttling proxy puts in front of its answer, logged rather than
# parsed. See docs/decisions.md.
RATE_LIMIT_HEADERS = (
    "Retry-After",
    "X-RateLimit-Limit",
    "X-RateLimit-Remaining",
    "X-RateLimit-Reset",
)

# What the API declares about a device on top of the fields that drive
# behaviour. Carried to the diagnostics dump, read by nothing. See
# docs/decisions.md.
API_DECLARED_FIELDS = (
    "customName",
    "longName",
    "modelFamily",
    "productRange",
    "masterDeviceId",
    "isAvailable",
)

# How often the consumption endpoint is read, in seconds. Its days are
# aggregated in the cloud and move far slower than the setup view. See
# docs/decisions.md.
CONSUMPTION_INTERVAL = 900
# See docs/decisions.md.
TARIFF_INTERVAL = 3600
TARIFF_WRITES_KEPT = 10

# HOME_EnergyConsumptionCapabilities, whose bits its table row names. Every
# member but the `_production` ones is a meter ; those are heat made. Derived
# from the row rather than written out, so the two cannot drift apart. See
# docs/decisions.md.
CONSUMPTION_CAPABILITY = 164
CONSUMPTION_BITS = sum(
    bit
    for bit, name in CAPABILITIES[CONSUMPTION_CAPABILITY].bits or ()
    if not name.endswith("_production")
)

# Keys of the setup view worth keeping. The rest of the payload is per-device.
SETUP_FIELDS = (
    "absence",
    "address",
    "area",
    "currency",
    "id",
    "mainDHWEnergy",
    "mainHeatingEnergy",
    "name",
    "numberOfPersons",
    "numberOfRooms",
    # Units unknown ; carried to the dump rather than acted on.
    "rateLimit",
    "setupBuildingDate",
    "type",
)

# The subset the away-mode PUT has to send back. See docs/decisions.md.
SETUP_WRITABLE_FIELDS = (
    "address",
    "area",
    "currency",
    "mainHeatingEnergy",
    "mainDHWEnergy",
    "name",
    "numberOfPersons",
    "numberOfRooms",
    "setupBuildingDate",
    "type",
)



async def _answer_text(response) -> str | None:
    """An answer's body as text, cut short, or None when it cannot be read."""
    try:
        text = await response.text()
    except (ClientError, UnicodeDecodeError):
        return None

    return text[:ANSWER_TEXT_KEPT]


def device_urls(consumptions) -> dict[int, str]:
    """The `deviceUrl` the consumption series name, by the device they are for.

    A series names one only for a device the app drives over Overkiz, as far as
    the reports go. See docs/decisions.md.
    """
    return {
        series["deviceId"]: series["deviceUrl"]
        for series in consumptions or ()
        if isinstance(series, dict)
        and series.get("deviceId") is not None
        and series.get("deviceUrl")
    }


def why(err: BaseException) -> str:
    """What to print for an exception that may carry no message.

    `asyncio.TimeoutError` stringifies to "". See docs/decisions.md.
    """
    return str(err) or type(err).__name__

class CozytouchAccount:
    """One Atlantic account, and the only thing that talks to its API."""

    def __init__(self, hass: HomeAssistant, username: str, password: str) -> None:
        """Init the account."""
        self._hass = hass
        # Home Assistant's own session, so a discarded account leaks nothing.
        self._session = async_get_clientsession(hass)
        self._username = username
        self._password = password

        self._access_token = ""
        self._token_expiry: float = 0  # Unix timestamp; 0 = unknown/expired
        # Turns several reconnects arriving at once into one login.
        self._connect_lock = asyncio.Lock()
        # Set by a 429, and honoured by every caller before it spends a
        # request. 0 = not throttled.
        self._backoff_until: float = 0
        # Atlantic not answering, which is not a session to rebuild : how many
        # requests failed in a row, the last one's reason, since when, and
        # when to ask again. See docs/decisions.md.
        self.failures = 0
        self.last_error: str | None = None
        self.failing_since: datetime | None = None
        self._outage_until: float = 0

        self.online = False
        self.setup: dict = {}
        self.zones: list | dict = []
        self.devices: list = []
        # When the setup view last answered, which is the age of everything
        # above. Only a success moves it. See docs/decisions.md.
        self.last_poll: datetime | None = None

        self._dump_json = False
        # A write the cloud confirmed but the setup view does not report yet,
        # as (deviceId, capabilityId) -> (value, expiry). See
        # docs/decisions.md.
        self._pending_writes: dict[tuple[int, int], tuple[str, float]] = {}
        # The last writes that did not land, newest last, for the dump.
        self.write_refusals: deque[dict] = deque(maxlen=WRITE_REFUSALS_KEPT)
        # Every recent write with what Atlantic answered, newest last.
        self.writes: deque[dict] = deque(maxlen=WRITES_KEPT)
        # The vendor's fault table per model id, read once and kept. An empty
        # list is an answer -- most models have no table. See
        # docs/decisions.md.
        self._fault_tables: dict[int, list] = {}
        # The vendor's capability catalogue, fetched only when a diagnostics
        # dump is taken. None until then, and an empty dict once a request has
        # failed, so one refusal is not retried per device. See
        # docs/decisions.md.
        self._capability_catalogue: dict[int, dict] | None = None

        # What the consumption endpoint last answered, as it answered it, and
        # the status it answered with ; None until it has. Read by the sensors
        # and carried whole to the dump. See docs/decisions.md.
        self.consumptions: list | None = None
        self.consumptions_status: int | None = None
        self._consumptions_due: float = 0
        self.tariffs: list | None = None
        self._tariffs_due: float = 0
        self.tariff_writes: deque = deque(maxlen=TARIFF_WRITES_KEPT)
        # Set once the endpoint has said this setup has nothing to report, so
        # an account without a meter spends one request per start, not one
        # every quarter of an hour.
        self._consumptions_unsupported = False

    def set_dump_json(self, dump_json: bool) -> None:
        """Set option from the config flow to dump JSON from the API."""
        self._dump_json = dump_json

    def _headers(self) -> dict[str, str]:
        """The authenticated headers every call but the token request uses."""
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
        }

    @property
    def rate_limit(self) -> int | None:
        """What the account declares its own limit to be, if it said.

        Units unknown ; read as requests per minute and only as a ceiling. See
        docs/decisions.md.
        """
        rateLimit = self.setup.get("rateLimit")
        return rateLimit if isinstance(rateLimit, int) else None

    @property
    def backoff_remaining(self) -> float:
        """Seconds left before this account may ask Atlantic for anything."""
        return max(0.0, self._backoff_until - datetime.now(UTC).timestamp())

    @property
    def outage_remaining(self) -> float:
        """Seconds left before asking a cloud that stopped answering again."""
        return max(0.0, self._outage_until - datetime.now(UTC).timestamp())

    @property
    def reachable(self) -> bool:
        """Whether the session is up and Atlantic answered the last request."""
        return self.online and not self.failures

    def holding(self) -> bool:
        """Whether the last values still stand in for a cloud not answering.

        Only during an outage, only once something was read, and only for
        `OUTAGE_GRACE` after that read. See docs/decisions.md.
        """
        if not self.failures or self.last_poll is None:
            return False

        age = (datetime.now(UTC) - self.last_poll).total_seconds()
        return age < OUTAGE_GRACE

    def outage_report(self) -> dict[str, Any]:
        """The outage as the diagnostics dump carries it."""
        return {
            "failures": self.failures,
            "lastError": self.last_error,
            "failingSince": self.failing_since.isoformat()
            if self.failing_since
            else None,
            "nextTryIn": round(self.outage_remaining),
            "holding": self.holding(),
        }

    def _note_outage(self, what: str, reason: str) -> float:
        """Count a request Atlantic did not answer, and wait before the next.

        Leaves `online` and the token alone : nothing says the session is the
        problem, and a login is the one request that can lock an account.
        Logged once per outage. See docs/decisions.md.
        """
        now = datetime.now(UTC)
        self.failures += 1
        self.last_error = f"{what}: {reason}"
        if self.failing_since is None:
            self.failing_since = now

        step = OUTAGE_BACKOFF[min(self.failures, len(OUTAGE_BACKOFF)) - 1]
        delay = step * random.uniform(1 - OUTAGE_JITTER, 1 + OUTAGE_JITTER)  # noqa: S311 (a spread, not a secret)
        self._outage_until = now.timestamp() + delay

        if self.failures == 1:
            _LOGGER.warning(
                "Atlantic did not answer %s (%s) ; keeping the last values and"
                " the session, asking again in %.0fs",
                what,
                reason,
                delay,
            )
        else:
            _LOGGER.debug(
                "Atlantic still not answering %s (%s, %d in a row) ; next try"
                " in %.0fs",
                what,
                reason,
                self.failures,
                delay,
            )

        return delay

    def _note_answered(self) -> None:
        """Atlantic answered : forget the outage, saying so once."""
        if self.failures:
            _LOGGER.info(
                "Atlantic answers again, after %d failed requests over %s",
                self.failures,
                str(datetime.now(UTC) - self.failing_since).split(".")[0]
                if self.failing_since
                else "?",
            )

        self.failures = 0
        self.last_error = None
        self.failing_since = None
        self._outage_until = 0

    def _note_rate_limited(self, response, what: str) -> float:
        """Stop asking for a while, and write down everything the 429 said.

        Deliberately does **not** touch `online`. See docs/decisions.md.
        """
        retry_after = RATE_LIMIT_BACKOFF
        header = response.headers.get("Retry-After")
        if header:
            try:
                # Seconds, per RFC 9110. See docs/decisions.md.
                retry_after = max(0.0, float(header.strip()))
            except ValueError:
                _LOGGER.debug("Unparsed Retry-After: %s", header)

        self._backoff_until = datetime.now(UTC).timestamp() + retry_after

        # At warning level on purpose. See docs/decisions.md.
        _LOGGER.warning(
            "Rate limited by Atlantic on %s ; backing off %.0fs. Headers: %s",
            what,
            retry_after,
            {
                name: response.headers[name]
                for name in RATE_LIMIT_HEADERS
                if name in response.headers
            },
        )

        return retry_after

    async def connect(self) -> bool:
        """Log in and read the setup view, unless somebody already did.

        Idempotent, and `InvalidAuth` propagates rather than folding into
        `online = False`. See docs/decisions.md.
        """
        if self.online:
            return True

        # Before the lock and before the login. See docs/decisions.md.
        if self.backoff_remaining:
            _LOGGER.debug(
                "Not reconnecting for another %.0fs, rate limited",
                self.backoff_remaining,
            )
            return False

        if self.outage_remaining:
            _LOGGER.debug(
                "Not reconnecting for another %.0fs, Atlantic not answering",
                self.outage_remaining,
            )
            return False

        async with self._connect_lock:
            if self.online:
                return True

            try:
                await self._authenticate()
                await self._read_setup()
                self.online = True
            except CannotConnect:
                self.online = False
            except CozytouchRateLimited:
                # The backoff armed above is what stops the next caller.
                self.online = False
            except CozytouchUnavailable as err:
                self._note_outage("a reconnect", str(err))
                self.online = False
            except (TimeoutError, ClientError) as err:
                self._note_outage("a reconnect", why(err))
                self.online = False

        return self.online

    async def connect_or_auth_failed(self) -> bool:
        """connect(), with a refused password raised rather than returned.

        `ConfigEntryAuthFailed` is what opens the reauth dialog and stops the
        coordinator rescheduling. See docs/decisions.md.
        """
        try:
            return await self.connect()
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed(
                "Atlantic Cozytouch rejected the stored credentials"
            ) from err

    async def _authenticate(self) -> None:
        """POST /users/token, and remember when it stops being good."""
        form = token_form(self._username, self._password)
        async with self._session.post(
            COZYTOUCH_ATLANTIC_API + "/users/token",
            data=FormData(form),
            headers={
                "Authorization": f"Basic {COZYTOUCH_CLIENT_ID}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=REQUEST_TIMEOUT,
        ) as response:
            # A server error says nothing about the password. See
            # docs/decisions.md.
            if response.status >= 500:
                raise CozytouchUnavailable(f"HTTP {response.status} from the login")

            token = await response.json()
            report = login_report(response.status, token, form, self._username)

            # The one answer that means the credentials are wrong ; anything
            # else malformed is a bad response. See docs/decisions.md.
            if token.get("error") == "invalid_grant":
                _LOGGER.warning("The token endpoint refused the login: %s", report)
                raise InvalidAuth

            if "token_type" not in token or "access_token" not in token:
                _LOGGER.warning("The token endpoint sent no token: %s", report)
                raise CannotConnect

            _LOGGER.debug("Logged in: %s", report)

            self._access_token = token["access_token"]
            # Track token expiry; fall back to 1 hour if not provided
            expires_in = token.get("expires_in", 3600)
            self._token_expiry = datetime.now(UTC).timestamp() + expires_in - 60

    async def _read_setup(self) -> None:
        """GET setupviewv2, which is everything the integration knows."""
        async with self._session.get(
            COZYTOUCH_ATLANTIC_API + "/magellan/cozytouch/setupviewv2",
            headers=self._headers(),
            timeout=REQUEST_TIMEOUT,
        ) as response:
            # Not CannotConnect, whose answer is the reconnect a 429 must not
            # provoke. See docs/decisions.md.
            if response.status == 429:
                retry_after = self._note_rate_limited(response, "the setup view")
                raise CozytouchRateLimited(
                    "Rate limited by the setup view", retry_after
                )

            if response.status >= 500:
                raise CozytouchUnavailable(f"HTTP {response.status}")

            json_data = await response.json()

            # An empty list or an error dict would blow up on json_data[0]
            # below; treat it as a failed connection so setup is retried
            if not isinstance(json_data, list) or not json_data:
                _LOGGER.warning(
                    "connect: unexpected setup payload (%s)",
                    type(json_data).__name__,
                )
                raise CannotConnect

            for key in SETUP_FIELDS:
                if key in json_data[0]:
                    self.setup[key] = copy.deepcopy(json_data[0][key])

            # Update devices infos
            await asyncio.get_event_loop().run_in_executor(
                None, self.update_devices_from_json_data, json_data
            )

            self.last_poll = datetime.now(UTC)
            self._note_answered()

    async def refresh_setup(self) -> None:
        """Re-read the setup view, which is the poll.

        One request refreshes the whole account. See docs/decisions.md.
        """
        if self.backoff_remaining:
            raise CozytouchRateLimited(
                "Still backing off from a 429", self.backoff_remaining
            )

        if self.outage_remaining:
            raise CozytouchUnavailable(
                f"Atlantic not answering ({self.last_error}), next try in"
                f" {self.outage_remaining:.0f}s"
            )

        try:
            await self._read_setup()
        except CannotConnect as err:
            self.online = False
            raise CozytouchApiError("Unusable setup view, forcing reconnect") from err
        except CozytouchUnavailable as err:
            delay = self._note_outage("the setup view", str(err))
            raise CozytouchUnavailable(
                f"Atlantic did not answer the setup view ({err}), next try in"
                f" {delay:.0f}s"
            ) from err
        except (TimeoutError, ClientError) as err:
            delay = self._note_outage("the setup view", why(err))
            raise CozytouchUnavailable(
                f"Atlantic did not answer the setup view ({why(err)}), next try"
                f" in {delay:.0f}s"
            ) from err

    def check_token(self) -> None:
        """Drop the connection when the token is spent, so the next poll re-auths.

        Flipping `online` is how every failure path here asks for a reconnect.
        """
        if self.online and datetime.now(UTC).timestamp() >= self._token_expiry:
            _LOGGER.info("Token expired or about to expire, re-authenticating")
            self.online = False

    def update_devices_from_json_data(self, json_data) -> None:
        """Update the devices list."""
        if self._dump_json:
            with open(
                self._hass.config.config_dir + "/Cozytouch.json", "w", encoding="utf-8"
            ) as outfile:
                json_object = json.dumps(json_data, indent=4)
                outfile.write(json_object)

        # Refreshed on every setup view, not just the first : a zone renamed
        # in the app has to reach the entity names it feeds.
        if "zones" in json_data[0]:
            self.zones = copy.deepcopy(json_data[0]["zones"])

        # Start by removing old devices
        for local_device in self.devices[:]:
            bStillExists = False
            for remote_device in json_data[0]["devices"]:
                if remote_device["deviceId"] == local_device["deviceId"]:
                    bStillExists = True
                    break

            if bStillExists is False:
                self.devices.remove(local_device)

        # Create new devices
        deviceIndex = -1
        for remote_device in json_data[0]["devices"]:
            deviceIndex = -1
            for i, local_device in enumerate(self.devices):
                if remote_device["deviceId"] == local_device["deviceId"]:
                    deviceIndex = i
                    break

            if deviceIndex == -1:
                device = {
                    "deviceId": remote_device["deviceId"],
                    "name": remote_device["name"],
                    "gatewaySerialNumber": remote_device["gatewaySerialNumber"],
                    "modelId": remote_device["modelId"],
                    "productId": remote_device["productId"],
                    "zoneId": remote_device["zoneId"],
                    "capabilities": [],
                    "tags": [],
                }
                if "tags" in remote_device:
                    device["tags"] = copy.deepcopy(remote_device["tags"])

                self.devices.append(device)
                deviceIndex = len(self.devices) - 1

            # Refreshed rather than set once at creation : isAvailable moves.
            for field in API_DECLARED_FIELDS:
                self.devices[deviceIndex][field] = remote_device.get(field)

            # Every device, not just the one that asked. See
            # docs/decisions.md.
            if "capabilities" in remote_device:
                self.devices[deviceIndex]["capabilities"] = copy.deepcopy(
                    remote_device["capabilities"]
                )

        self._apply_pending_writes()

    def _apply_pending_writes(self) -> None:
        """Keep a confirmed write until the setup view catches up with it."""
        if not self._pending_writes:
            return

        now = datetime.now(UTC).timestamp()
        for device in self.devices:
            for capability in device["capabilities"]:
                key = (device["deviceId"], capability["capabilityId"])
                pending = self._pending_writes.get(key)
                if pending is None:
                    continue

                value, expiry = pending
                if capability["value"] == value or now >= expiry:
                    del self._pending_writes[key]
                else:
                    capability["value"] = value

        for key, (_, expiry) in list(self._pending_writes.items()):
            if now >= expiry:
                del self._pending_writes[key]

    async def _get_json_quietly(self, path: str, what: str) -> list | None:
        """GET a list from the API, or None on any failure, logged at debug."""
        try:
            async with self._session.get(
                COZYTOUCH_ATLANTIC_API + path,
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status != 200:
                    _LOGGER.debug("No %s (%d)", what, response.status)
                    return None

                body = await response.json()
        except (TimeoutError, ClientError, ContentTypeError, ValueError) as err:
            _LOGGER.debug("The %s failed: %s", what, err)
            return None

        return body if isinstance(body, list) else None

    async def _ask(self, path: str, what: str) -> dict:
        """GET a route as a dump shows it : the status, and the body if JSON."""
        if self.backoff_remaining:
            return {"status": None, "answer": None}

        try:
            async with self._session.get(
                COZYTOUCH_ATLANTIC_API + path,
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status == 429:
                    self._note_rate_limited(response, what)
                    return {"status": 429, "answer": None}

                try:
                    body = await response.json()
                except (ContentTypeError, ValueError):
                    body = None

                return {"status": response.status, "answer": body}
        except (TimeoutError, ClientError) as err:
            _LOGGER.debug("Reading %s failed: %s", what, why(err))
            return {"status": None, "answer": None}

    async def fetch_tariffs(self) -> dict:
        """The energy prices the setup holds, and Atlantic's defaults.

        Asked for only when a dump is taken. See docs/decisions.md.
        """
        setupId = self.setup.get("id")
        if setupId is None:
            return {"setup": None, "defaults": None}

        return {
            "setup": await self._ask(
                f"/magellan/tariffs/?setupId={setupId}", "the tariffs"
            ),
            "defaults": await self._ask(
                "/magellan/tariffs/default", "the default tariffs"
            ),
        }

    async def refresh_tariffs(self, force: bool = False) -> None:
        """Re-read the setup's tariffs, when due and where they matter.

        Only for a setup the consumption endpoint answers, since the price
        feeds its cost and nothing else. Never raises. See docs/decisions.md.
        """
        setupId = self.setup.get("id")
        now = datetime.now(UTC).timestamp()
        if (
            setupId is None
            or not self.consumptions
            or (not force and now < self._tariffs_due)
        ):
            return

        self._tariffs_due = now + TARIFF_INTERVAL
        read = await self._ask(
            f"/magellan/tariffs/?setupId={setupId}", "the tariffs"
        )
        if read["status"] == 200 and isinstance(read["answer"], list):
            self.tariffs = read["answer"]

    async def _send_tariffs(self, method: str, path: str, body=None):
        """One tariff write ; its status and its JSON body, or a raise."""
        if self.backoff_remaining:
            raise CozytouchRateLimited(
                "Rate limited, the tariff was not written", self.backoff_remaining
            )

        try:
            send = self._session.post if method == "POST" else self._session.put
            async with send(
                COZYTOUCH_ATLANTIC_API + path,
                json=body,
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status == 429:
                    retry_after = self._note_rate_limited(response, "a tariff")
                    raise CozytouchRateLimited(
                        "Rate limited writing a tariff", retry_after
                    )

                try:
                    answer = await response.json()
                except (ContentTypeError, ValueError):
                    answer = None

                return response.status, answer
        except (TimeoutError, ClientError) as err:
            raise CozytouchApiError(
                f"Network error writing a tariff: {why(err)}"
            ) from err

    async def enable_tariffs(self, ids: list[int], note: dict | None = None) -> None:
        """Put these tariffs in force, as the app does after creating them."""
        note = note if note is not None else self._note_tariff_write()
        note["enabled"] = ids
        status, _ = await self._send_tariffs(
            "PUT",
            f"/magellan/tariffs/{self.setup['id']}/enable"
            f"?tariffids={';'.join(str(tariffId) for tariffId in ids)}",
        )
        note["enableStatus"] = status
        if status not in (200, 204):
            raise CozytouchApiError(f"Atlantic refused the tariff ({status})")

        await self.refresh_tariffs(force=True)

    async def create_tariffs(self, inputs: list[dict]) -> None:
        """Create tariffs and put them in force. See docs/decisions.md."""
        note = self._note_tariff_write()
        note["posted"] = inputs
        status, ids = await self._send_tariffs("POST", "/magellan/tariffs", inputs)
        note["createStatus"] = status
        note["created"] = ids
        if (
            status not in (200, 201)
            or not isinstance(ids, list)
            or not ids
            or not all(isinstance(tariffId, int) for tariffId in ids)
        ):
            raise CozytouchApiError(f"Atlantic did not create the tariff ({status})")

        await self.enable_tariffs(ids, note)

    def _note_tariff_write(self) -> dict:
        note = {"at": datetime.now(UTC).isoformat(timespec="seconds")}
        self.tariff_writes.append(note)
        return note

    def may_be_on_overkiz(self) -> bool:
        """Whether Atlantic's Overkiz server is worth asking about this account.

        Where the setup view lists a device the app drives over Overkiz, or
        no device at all. See docs/decisions.md.
        """
        return not self.devices or any(
            driven_over_overkiz(device.get("productId")) for device in self.devices
        )

    async def fetch_overkiz_jwt(self) -> str | None:
        """The token Atlantic mints for its Overkiz server, or None.

        Asked for at each Overkiz login. See docs/decisions.md.
        """
        if self.backoff_remaining:
            return None

        try:
            async with self._session.get(
                COZYTOUCH_ATLANTIC_API + "/magellan/accounts/jwt",
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status != 200:
                    _LOGGER.debug("No Overkiz token (%d)", response.status)
                    return None

                jwt = (await response.text()).strip().strip('"')
        except (TimeoutError, ClientError) as err:
            _LOGGER.debug("The Overkiz token request failed: %s", why(err))
            return None

        return jwt or None

    async def fetch_fault_table(self, modelId: int) -> list:
        """The vendor's fault table for one model, cached for the session.

        Nothing here is redistributed : the table is read from Atlantic, for
        the one model a device reporting a fault actually is. A failure is not
        worth an outage -- the codes still read -- so every one of them caches
        an empty table and moves on. See docs/decisions.md.
        """
        if modelId in self._fault_tables:
            return self._fault_tables[modelId]

        # Cached before the request, so a route that keeps failing is asked
        # once rather than once per poll.
        self._fault_tables[modelId] = []

        if self.backoff_remaining:
            del self._fault_tables[modelId]
            return []

        table = await self._get_json_quietly(
            f"/magellan/productmodels/models/{modelId}/detailederrors",
            f"fault table for model {modelId}",
        )
        if table is None:
            return []

        self._fault_tables[modelId] = table
        return table

    async def fetch_capability_catalogue(self) -> dict[int, dict]:
        """What Atlantic says every capability id means, cached for the session.

        405 rows with a name, a description, a type, a unit, bounds and the
        enum members, which is what turns an unnamed id in a diagnostics dump
        into a question somebody can answer. Asked for only when a dump is
        taken, never on the poll. A failure is not worth an outage -- the dump
        is still the dump -- so it caches empty and moves on. See
        docs/decisions.md.
        """
        if self._capability_catalogue is not None:
            return self._capability_catalogue

        self._capability_catalogue = {}

        if self.backoff_remaining:
            self._capability_catalogue = None
            return {}

        catalogue = await self._get_json_quietly(
            "/magellan/productmodels/capabilities", "capability catalogue"
        )
        if catalogue is None:
            return {}

        self._capability_catalogue = {
            row["id"]: row
            for row in catalogue
            if isinstance(row, dict) and isinstance(row.get("id"), int)
        }
        return self._capability_catalogue

    def consumption_declared(self) -> bool | None:
        """Whether a device says the setup tracks any consumption.

        None when no device reports 164, which leaves the endpoint to answer.
        See docs/decisions.md.
        """
        masks = []
        for device in self.devices:
            for capability in device["capabilities"]:
                if capability["capabilityId"] != CONSUMPTION_CAPABILITY:
                    continue
                try:
                    masks.append(int(str(capability["value"]).strip()))
                except (TypeError, ValueError):
                    continue

        if not masks:
            return None

        return any(mask & CONSUMPTION_BITS for mask in masks)

    async def refresh_consumptions(self) -> None:
        """Re-read what the setup consumed, when it is due.

        Never raises and never touches `online` : a meter reading is not worth
        a reconnect. A setup whose first answer is a refusal or an empty list
        is not asked again until the entry reloads, since no entity was built
        for it ; one whose devices declare no consumption in 164 is not asked
        at all. See docs/decisions.md.
        """
        setupId = self.setup.get("id")
        now = datetime.now(UTC).timestamp()
        if self.consumptions is None and self.consumption_declared() is False:
            self._consumptions_unsupported = True

        if (
            setupId is None
            or self._consumptions_unsupported
            or now < self._consumptions_due
            or self.backoff_remaining
        ):
            return

        # Before the request, so a route that keeps failing is asked once per
        # interval rather than once per poll.
        self._consumptions_due = now + CONSUMPTION_INTERVAL

        try:
            async with self._session.get(
                COZYTOUCH_ATLANTIC_API
                + f"/magellan/setups/{setupId}/consumptions?periodicity=daily",
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status == 429:
                    self._note_rate_limited(response, "the consumptions")
                    return

                self.consumptions_status = response.status
                if 400 <= response.status < 500 and self.consumptions is None:
                    _LOGGER.debug(
                        "No consumptions for this setup (%d)", response.status
                    )
                    self._consumptions_unsupported = True
                    return

                if response.status != 200:
                    _LOGGER.debug("No consumptions (%d)", response.status)
                    return

                body = await response.json()
        except (TimeoutError, ClientError, ContentTypeError, ValueError) as err:
            _LOGGER.debug("Reading the consumptions failed: %s", why(err))
            return

        if not isinstance(body, list):
            return

        if not body and self.consumptions is None:
            self._consumptions_unsupported = True

        self.consumptions = body

    async def fetch_capabilities(self, deviceId: int) -> list:
        """GET the capability list of one device, to confirm a write.

        Raises rather than returning a sentinel, since an empty list is a
        legitimate answer. See docs/decisions.md.
        """
        if self.backoff_remaining:
            raise CozytouchRateLimited(
                "Still backing off from a 429", self.backoff_remaining
            )

        try:
            async with self._session.get(
                COZYTOUCH_ATLANTIC_API
                + "/magellan/capabilities/?deviceId="
                + str(deviceId),
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT,
            ) as response:
                # 401 means the token was rejected; force re-auth next poll
                if response.status == 401:
                    self.online = False
                    raise CozytouchApiError(
                        "Token rejected (401), forcing re-authentication next poll"
                    )

                # Before the generic branch below, and without dropping the
                # session. See docs/decisions.md.
                if response.status == 429:
                    retry_after = self._note_rate_limited(response, "the capabilities")
                    raise CozytouchRateLimited(
                        "Rate limited by the capabilities endpoint", retry_after
                    )

                if response.status >= 500:
                    self._note_outage("the capabilities", f"HTTP {response.status}")
                    raise CozytouchUnavailable(
                        f"HTTP {response.status} from the capabilities endpoint"
                    )

                if response.status != 200:
                    self.online = False
                    raise CozytouchApiError(
                        f"Unexpected status {response.status} from"
                        " capabilities endpoint"
                    )

                try:
                    json_data = await response.json()
                except ContentTypeError as err:
                    self.online = False
                    raise CozytouchApiError(
                        "Non-JSON response from capabilities endpoint"
                    ) from err

                if not isinstance(json_data, list):
                    self.online = False
                    raise CozytouchApiError(
                        "Capabilities response is not a list (got"
                        f" {type(json_data).__name__}), forcing reconnect"
                    )

                return json_data

        except (TimeoutError, ClientError) as err:
            self._note_outage("the capabilities", why(err))
            raise CozytouchUnavailable(
                f"Atlantic did not answer the capabilities of device {deviceId}"
                f" ({why(err)})"
            ) from err

    def store_capabilities(self, deviceId: int, capabilities: list) -> None:
        """Put a freshly polled capability list back on the device."""
        for dev in self.devices:
            if dev["deviceId"] == deviceId:
                dev["capabilities"] = copy.deepcopy(capabilities)
                break

        # This is the poll a write asks for, so it is the one most likely to
        # answer with the old value. See docs/decisions.md.
        self._apply_pending_writes()

    async def write_capability(
        self, deviceId: int, capabilityId: int, value: str
    ) -> bool:
        """Write one capability, and wait for the execution to complete.

        Attempted even while the account is backing off, unlike the polls. See
        docs/decisions.md.
        """
        try:
            async with self._session.post(
                COZYTOUCH_ATLANTIC_API + "/magellan/executions/writecapability",
                json={
                    "capabilityId": capabilityId,
                    "deviceId": deviceId,
                    "value": value,
                },
                headers=self._headers(),
                timeout=WRITE_TIMEOUT,
            ) as response:
                if response.status == 429:
                    self._note_rate_limited(response, "a capability write")
                    return self._refused(deviceId, capabilityId, value, "HTTP 429")

                if response.status != 201:
                    return self._refused(
                        deviceId,
                        capabilityId,
                        value,
                        f"HTTP {response.status}",
                        await _answer_text(response),
                    )

                executionId = await response.json()
        except (TimeoutError, ClientError) as err:
            return self._refused(
                deviceId, capabilityId, value, f"network error: {why(err)}"
            )

        reason, answer = await self._await_execution(executionId)
        if reason:
            return self._refused(deviceId, capabilityId, value, reason, answer)

        self.writes.append(
            {
                "at": int(datetime.now(UTC).timestamp()),
                "deviceId": deviceId,
                "capabilityId": capabilityId,
                "value": value,
                "landed": True,
                "answer": answer,
            }
        )
        self._pending_writes[(deviceId, capabilityId)] = (
            value,
            datetime.now(UTC).timestamp() + PENDING_WRITE_GRACE,
        )
        return True

    def _refused(
        self,
        deviceId: int,
        capabilityId: int,
        value: str,
        reason: str,
        answer: Any = None,
    ) -> bool:
        """Log a write that did not land and keep it for the dump ; False.

        `answer` is what Atlantic said about it, whole : the body of a refused
        request, or every answer the execution polls got. See
        docs/decisions.md.
        """
        _LOGGER.warning(
            "Writing capability %d of device %d failed: %s",
            capabilityId,
            deviceId,
            reason,
        )
        refusal = {
            "at": int(datetime.now(UTC).timestamp()),
            "deviceId": deviceId,
            "capabilityId": capabilityId,
            "value": value,
            "reason": reason,
            "answer": answer,
        }
        self.write_refusals.append(refusal)
        self.writes.append({**refusal, "landed": False})
        return False

    async def _await_execution(self, executionId) -> tuple[str | None, Any]:
        """Poll one execution until it completes.

        Answers why it did not complete, None if it did, and every answer the
        polls got, in order.
        """
        nbRetry = 0
        answers: list[Any] = []
        while True:
            try:
                async with self._session.get(
                    COZYTOUCH_ATLANTIC_API + "/magellan/executions/" + str(executionId),
                    headers=self._headers(),
                    timeout=WRITE_TIMEOUT,
                ) as response:
                    # The burstiest loop here, so the last place to keep
                    # hammering after a 429. See docs/decisions.md.
                    if response.status == 429:
                        self._note_rate_limited(response, "an execution poll")
                        return "HTTP 429 polling the execution", answers

                    try:
                        execution_data = await response.json()
                        answers.append(execution_data)
                    except ContentTypeError:
                        self.online = False
                        answers.append(await _answer_text(response))
                        return "unreadable execution answer", answers

                    execution_state = execution_data.get("state", False)
                    if execution_state == 1:
                        _LOGGER.info("Execution_state waiting execution")
                    elif execution_state == 2:
                        _LOGGER.info("Execution_state in progress")
                    elif execution_state == 3:
                        _LOGGER.info("Execution_state completed")
                        return None, answers
                    else:
                        return f"execution ended in state {execution_state}", answers
            except (TimeoutError, ClientError) as err:
                return (
                    f"network error polling the execution: {why(err)}",
                    answers,
                )

            nbRetry += 1
            if nbRetry >= EXECUTION_POLLS:
                return (
                    f"execution not completed after {nbRetry} polls",
                    answers,
                )

            await asyncio.sleep(EXECUTION_POLL_INTERVAL)

    async def set_absence(self, timestampStart, timestampEnd) -> bool:
        """PUT the absence window on the setup, which is the account's."""
        json_data = {
            key: copy.deepcopy(self.setup[key])
            for key in SETUP_WRITABLE_FIELDS
            if key in self.setup
        }

        json_data["absence"] = {}
        if timestampStart is not None and timestampEnd is not None:
            json_data["absence"]["startDate"] = timestampStart
            json_data["absence"]["endDate"] = timestampEnd

        try:
            async with self._session.put(
                COZYTOUCH_ATLANTIC_API + "/magellan/v2/setups/" + str(self.setup["id"]),
                json=json_data,
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status in (200, 204):
                    return True

                if response.status == 429:
                    self._note_rate_limited(response, "the absence window")
                    return False

                _LOGGER.error(
                    "Set away mode : response %d (%s)",
                    response.status,
                    str(response.request_info),
                )
        except (TimeoutError, ClientError) as err:
            _LOGGER.warning("Network error writing the absence window: %s", why(err))

        return False

    def device_summaries(self) -> list[dict]:
        """The devices worth offering to somebody adding this integration.

        Zones are left out, and so is a device the app drives over Overkiz :
        that side shows it. See docs/decisions.md.
        """
        summaries = []
        for dev in self.devices:
            modelInfos = get_device_model_infos(self.devices, dev)
            if modelInfos.type is CozytouchDeviceType.ZONE:
                continue
            if driven_over_overkiz(dev.get("productId")):
                continue

            summaries.append(
                {
                    "deviceId": dev["deviceId"],
                    "name": dev["name"],
                    "model": modelInfos.name,
                }
            )

        return summaries

    def get_zone_name(self, zoneId: int | None) -> str | None:
        """What the account calls a zone, or None when it does not name it.

        None rather than the id as a string. See docs/decisions.md.
        """
        for zone in self.zones:
            if "id" in zone and zone["id"] == zoneId:
                return zone["name"]

        return None


def login_report(
    status: int, answer: dict[str, Any], form: dict[str, str], username: str
) -> str:
    """What a login was answered, fit to paste : no address, no token.

    See docs/decisions.md.
    """
    described = str(answer.get("error_description", "")).replace(username, "<email>")
    return (
        f"HTTP {status}, error {answer.get('error')!r}, description {described!r}, "
        f"fields {sorted(answer)}, scope sent {form['scope']!r}, "
        f"scope granted {answer.get('scope')!r}, "
        f"expires in {answer.get('expires_in')!r}, "
        f"address typed with capitals {username != username.lower()}, "
        f"with spaces around {username != username.strip()}, "
        f"with a plus {'+' in username}"
    )


class CannotConnect(exceptions.HomeAssistantError):
    """Error to indicate we cannot connect."""


class InvalidAuth(exceptions.HomeAssistantError):
    """Error to indicate the account refused the username and password."""


class CozytouchApiError(exceptions.HomeAssistantError):
    """Error to indicate a call to the Cozytouch API did not answer usefully."""


class CozytouchUnavailable(CozytouchApiError):
    """Error to indicate Atlantic did not answer : a 5xx, a timeout, no route.

    Leaves `online` and the token alone, like a 429. See docs/decisions.md.
    """


class CozytouchRateLimited(CozytouchApiError):
    """Error to indicate Atlantic asked for fewer requests, not for none.

    Leaves `online` alone, unlike every other failure here. See
    docs/decisions.md.
    """

    def __init__(self, message: str, retry_after: float) -> None:
        """Init with how long the server, or the default, asks us to wait."""
        super().__init__(message)
        self.retry_after = retry_after

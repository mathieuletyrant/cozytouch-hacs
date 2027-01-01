"""What an account's devices report and take, over the Cozytouch API.

The login, the session and the setup itself are the account's, in
`account/` ; this is the half of the setup view that lists devices, and
every route that names a capability. See docs/decisions.md.
"""

from __future__ import annotations

import asyncio
from collections import deque
import copy
from datetime import UTC, datetime
import logging
from typing import Any

from aiohttp import ClientError, ClientTimeout, ContentTypeError

from ..account.account import (
    REQUEST_TIMEOUT,
    CozytouchAccount,
    CozytouchApiError,
    CozytouchRateLimited,
    CozytouchUnavailable,
    why,
)
from ..account.const import COZYTOUCH_ATLANTIC_API
from .capability_table import CAPABILITIES
from .model import CozytouchDeviceType, driven_over_overkiz, get_device_model_infos

_LOGGER = logging.getLogger(__name__)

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

# How many refused writes the diagnostics dump carries. See docs/decisions.md.
WRITE_REFUSALS_KEPT = 20

# How many writes, landed or not, the dump carries, and how much of an answer
# that is not JSON it keeps. See docs/decisions.md.
WRITES_KEPT = 20
ANSWER_TEXT_KEPT = 2000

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


async def _answer_text(response) -> str | None:
    """An answer's body as text, cut short, or None when it cannot be read."""
    try:
        text = await response.text()
    except (ClientError, UnicodeDecodeError):
        return None

    return text[:ANSWER_TEXT_KEPT]


class Client:
    """The devices of one account, and the only thing that writes to them."""

    def __init__(self, account: CozytouchAccount) -> None:
        """Read the account's setup view from now on."""
        self.account = account
        self.devices: list = []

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

        account.on_setup_view(self.read_setup_view)
        account.consumption_declared = self.consumption_declared

    def read_setup_view(self, json_data) -> None:
        """Update the devices list."""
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

    def may_be_on_overkiz(self) -> bool:
        """Whether Atlantic's Overkiz server is worth asking about this account.

        Where the setup view lists a device the app drives over Overkiz, or
        no device at all. See docs/decisions.md.
        """
        return not self.devices or any(
            driven_over_overkiz(device.get("productId")) for device in self.devices
        )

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

        if self.account.backoff_remaining:
            del self._fault_tables[modelId]
            return []

        table = await self.account.get_json_quietly(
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

        if self.account.backoff_remaining:
            self._capability_catalogue = None
            return {}

        catalogue = await self.account.get_json_quietly(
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

    async def fetch_capabilities(self, deviceId: int) -> list:
        """GET the capability list of one device, to confirm a write.

        Raises rather than returning a sentinel, since an empty list is a
        legitimate answer. See docs/decisions.md.
        """
        if self.account.backoff_remaining:
            raise CozytouchRateLimited(
                "Still backing off from a 429", self.account.backoff_remaining
            )

        try:
            async with self.account.session.get(
                COZYTOUCH_ATLANTIC_API
                + "/magellan/capabilities/?deviceId="
                + str(deviceId),
                headers=self.account.headers(),
                timeout=REQUEST_TIMEOUT,
            ) as response:
                # 401 means the token was rejected; force re-auth next poll
                if response.status == 401:
                    self.account.online = False
                    raise CozytouchApiError(
                        "Token rejected (401), forcing re-authentication next poll"
                    )

                # Before the generic branch below, and without dropping the
                # session. See docs/decisions.md.
                if response.status == 429:
                    retry_after = self.account.note_rate_limited(
                        response, "the capabilities"
                    )
                    raise CozytouchRateLimited(
                        "Rate limited by the capabilities endpoint", retry_after
                    )

                if response.status >= 500:
                    self.account.note_outage(
                        "the capabilities", f"HTTP {response.status}"
                    )
                    raise CozytouchUnavailable(
                        f"HTTP {response.status} from the capabilities endpoint"
                    )

                if response.status != 200:
                    self.account.online = False
                    raise CozytouchApiError(
                        f"Unexpected status {response.status} from"
                        " capabilities endpoint"
                    )

                try:
                    json_data = await response.json()
                except ContentTypeError as err:
                    self.account.online = False
                    raise CozytouchApiError(
                        "Non-JSON response from capabilities endpoint"
                    ) from err

                if not isinstance(json_data, list):
                    self.account.online = False
                    raise CozytouchApiError(
                        "Capabilities response is not a list (got"
                        f" {type(json_data).__name__}), forcing reconnect"
                    )

                return json_data

        except (TimeoutError, ClientError) as err:
            self.account.note_outage("the capabilities", why(err))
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
            async with self.account.session.post(
                COZYTOUCH_ATLANTIC_API + "/magellan/executions/writecapability",
                json={
                    "capabilityId": capabilityId,
                    "deviceId": deviceId,
                    "value": value,
                },
                headers=self.account.headers(),
                timeout=WRITE_TIMEOUT,
            ) as response:
                if response.status == 429:
                    self.account.note_rate_limited(response, "a capability write")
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
                async with self.account.session.get(
                    COZYTOUCH_ATLANTIC_API + "/magellan/executions/" + str(executionId),
                    headers=self.account.headers(),
                    timeout=WRITE_TIMEOUT,
                ) as response:
                    # The burstiest loop here, so the last place to keep
                    # hammering after a 429. See docs/decisions.md.
                    if response.status == 429:
                        self.account.note_rate_limited(response, "an execution poll")
                        return "HTTP 429 polling the execution", answers

                    try:
                        execution_data = await response.json()
                        answers.append(execution_data)
                    except ContentTypeError:
                        self.account.online = False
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

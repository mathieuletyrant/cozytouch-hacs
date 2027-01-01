"""One device of an account : what it reports, and what is written to it."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import datetime
import logging
from types import SimpleNamespace
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.util import dt as dt_util

from ..account.account import (
    CozytouchAccount,
    CozytouchApiError,
    CozytouchRateLimited,
    CozytouchUnavailable,
)
from ..account.const import DOMAIN
from ..account.device_link import via_device_info
from ..account.entry import CozytouchConfigEntry
from . import faults
from .capability import get_capability_infos
from .capability_table import CAPABILITIES
from .client import API_DECLARED_FIELDS, Client
from .infos import CapabilityCategory, CapabilityInfos, CapabilityType, ModelInfos
from .model import get_device_model_infos, get_model_infos
from .writes import Rule, Step

_LOGGER = logging.getLogger(__name__)

# What each away switch writes, read off the table so that a switch mapped
# later is written with the others.
AWAY_MODE_SWITCHES: dict[int, Mapping[str, object]] = {
    capabilityId: {
        "value_off": "0",
        "value_on": "1",
        "value_pending": "2",
        **(row.extra or {}),
    }
    for capabilityId, row in CAPABILITIES.items()
    if row.type is CapabilityType.AWAY_MODE_SWITCH
}


# Whether a room's absence is under way. A room has no switch of its own.
ROOM_ABSENCE_CAPABILITY_ID = 100261

# The `modelFamily` the API declares for air conditioning.
AIR_CONDITIONING_FAMILY = "Air_Conditioning"


# The tag a master lists its sub-devices under.
CHILD_TAG = "iothubChildrenIds"

# An absence's start and end as unix times, None for one nobody picked.
AwayWindow = tuple[int | None, int | None]

# The firmware version, which the device registry wants as a string on the
# device rather than as an entity somewhere in the list.
SOFTWARE_VERSION_CAPABILITY_ID = 121

def as_epoch(value) -> int | None:
    """A modificationDate as an int, or None when it says nothing.

    Missing, unparsable or at or below zero all read as None rather than as a
    date in 1970. See docs/decisions.md.
    """
    try:
        epoch = int(float(value))
    except (TypeError, ValueError, OverflowError):
        return None

    return epoch if epoch > 0 else None


def device_of(hub, deviceId: int | None = None) -> dict | None:
    """One device as the API describes it -- the hub's own, unless asked.

    None when the account does not hold it; what a missing device means is
    the caller's to decide.
    """
    deviceId = deviceId or hub._deviceId
    return next(
        (dev for dev in hub._client.devices if dev["deviceId"] == deviceId),
        None,
    )


def without_one_way_duplicates(capabilities: list) -> list:
    """Drop an id whose duplicate the device reports and does not name it back.

    A pair that names each other keeps whichever arrived first ; an id that
    yields one way yields wherever it sits in the payload. See
    docs/decisions.md.
    """
    kept = {capability.capabilityId: capability for capability in capabilities}
    return [
        capability
        for capability in capabilities
        if not (
            "capabilityDuplicate" in capability
            and capability.capabilityDuplicate in kept
            and kept[capability.capabilityDuplicate].get("capabilityDuplicate")
            != capability.capabilityId
        )
    ]


def describe_account(client: Client, entry: ConfigEntry) -> dict:
    """`Hub.get_diagnostics` for an account, whether or not it has a hub.

    An account driven over Overkiz alone has none. See docs/decisions.md.
    """
    asked = SimpleNamespace(
        _client=client, _account=client.account, _entry=entry, _deviceId=None
    )
    asked.get_zone_name = client.account.get_zone_name
    asked.get_capability_names = lambda deviceId=None: Hub.get_capability_names(
        asked, deviceId
    )
    return Hub.get_diagnostics(asked)


class Hub(DataUpdateCoordinator):
    """One device of an Atlantic Cozytouch account.

    The session, the token, the setup view and the poll are the account's and
    live in `account/` ; the device list and the writes are the client's.
    What is left here is per device : which capability ids it reports, what
    its model makes of them, and the away-mode window its pickers show. A
    coordinator with `update_interval=None`, pushed to by
    `AccountCoordinator`. See docs/decisions.md.
    """

    manufacturer = "Atlantic Group"

    def __init__(
        self,
        hass: HomeAssistant,
        client: Client,
        deviceId: int | None = None,
        config_entry: ConfigEntry | None = None,
        subentry_id: str | None = None,
        name_unknown: bool = False,
    ) -> None:
        """Stand for one device of the client's, told by the account's poll."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"Cozytouch_{deviceId}",
            update_interval=None,
        )
        self._client = client
        self._account = client.account
        self._entry = config_entry
        self._subentry_id = subentry_id
        self._deviceId = deviceId
        # Whether a capability no row names is an entity all the same, which
        # is an option of the account.
        self._name_unknown = name_unknown
        # What the vendor's table says about the faults this device is
        # reporting now, per capability id. Empty on a healthy device, which
        # is what spends no request. See docs/decisions.md.
        self._faults: dict[int, list[dict]] = {}

        # The window the pickers show, which is only sent while the absence
        # is on. See docs/decisions.md.
        self.away_window: AwayWindow = (None, None)

    @property
    def account(self) -> CozytouchAccount:
        """The account this device hangs off."""
        return self._account

    @property
    def subentry_id(self) -> str | None:
        """The subentry this device was added as, and so the device's identity."""
        return self._subentry_id

    @property
    def online(self) -> bool:
        """Whether the account this device belongs to is connected."""
        return self._account.online

    async def async_account_updated(self) -> None:
        """The account has a fresh setup view; publish it as this device's data.

        Nothing left to fetch : the values are already on `client.devices`.
        """
        self._follow_reported_away_window()
        await self._refresh_faults()
        self.async_set_updated_data(None)

    async def _refresh_faults(self) -> None:
        """Name the faults the device reports, in the vendor's own words.

        Reads the table only when a code is actually active, so a healthy
        account never asks for one. See docs/decisions.md.
        """
        active = {
            capabilityId: rows
            for capabilityId in faults.FAULT_CAPABILITIES
            if (
                rows := faults.active_rows(
                    self.get_capability_value(capabilityId, None)
                )
            )
        }

        if not active:
            self._faults = {}
            return

        modelId = self.get_model_id()
        table = (
            await self._client.fetch_fault_table(modelId)
            if modelId is not None
            else []
        )

        self._faults = {
            capabilityId: described
            for capabilityId, rows in active.items()
            if (
                described := [
                    fault
                    for row in rows
                    if (fault := faults.describe(table, row)) is not None
                ]
            )
        }

    def get_faults(self) -> dict[int, list[dict]]:
        """The named faults this device is reporting, per capability id."""
        return self._faults

    async def _async_update_data(self):
        """Fetch this one device, for a refresh that could not wait.

        Runs when `async_request_refresh()` asks, which is after a write. See
        docs/decisions.md.
        """
        # A token about to expire is dropped here, and the account logs in below.
        self._account.check_token()

        if not self._account.online:
            if not await self._account.connect_or_auth_failed():
                # Waiting out an outage, as the poll does. See
                # docs/decisions.md.
                if self._account.holding():
                    return
                raise UpdateFailed("Cannot connect to Atlantic Cozytouch API")

            # A reconnect re-reads the setup view, so this round is done.
            return

        try:
            capabilities = await self._client.fetch_capabilities(self._deviceId)
        except CozytouchRateLimited:
            # Throttled, not broken : keep the values and stay available.
            return
        except CozytouchUnavailable as err:
            # Unanswered, not refused : the account decides. See
            # docs/decisions.md.
            if self._account.holding():
                return
            raise UpdateFailed(str(err)) from err
        except CozytouchApiError as err:
            raise UpdateFailed(str(err)) from err

        self._client.store_capabilities(self._deviceId, capabilities)
        self._follow_reported_away_window()
        await self._refresh_faults()

        # This ran because of a write, and a write can be the home's. See
        # docs/decisions.md.
        if (runtime := getattr(self._entry, "runtime_data", None)) is not None:
            await runtime.coordinator.async_after_write()

    def get_zone_name(self, zoneId: int | None = None) -> str:
        """Get zone infos."""
        return self._account.get_zone_name(zoneId)

    def _zone_of(self, dev: dict) -> int | None:
        """The zone a device stands in, its master's for one a master tags."""
        for master in self._client.devices:
            for tag in master.get("tags", ()):
                if (tag.get("label"), tag.get("value")) == (CHILD_TAG, dev["name"]):
                    return master["zoneId"]
        return dev["zoneId"]

    def get_model_infos(self, deviceId: int | None = None) -> ModelInfos:
        """What the model tables make of this device, or of another one."""
        dev = device_of(self, deviceId)
        if dev is None:
            return get_model_infos(-1)

        return get_device_model_infos(
            self._client.devices, dev, self.get_zone_name(self._zone_of(dev))
        )

    def get_model_id(self, deviceId: int | None = None) -> int | None:
        """The model id the API reports, which is what the mapping is keyed on."""
        dev = device_of(self, deviceId)
        return dev["modelId"] if dev else None

    def get_serial_number(self, deviceId: int | None = None) -> str:
        """The gateway's serial number, which is all the API gives a device."""
        dev = device_of(self, deviceId)
        return dev["gatewaySerialNumber"] if dev else "Unknown"

    def get_software_version(self) -> str | None:
        """The firmware version the device reports about itself, if it does.

        None for a device that does not report 121, the gateways among them,
        which leaves the registry field empty rather than guessing.
        """
        return self.get_capability_value(SOFTWARE_VERSION_CAPABILITY_ID, None)

    def get_via_device(self, deviceId: int | None = None) -> tuple[str, str] | None:
        """Identifiers of the gateway this device hangs off, when HA has it.

        None for a gateway, and for a child whose gateway nobody added. See
        docs/decisions.md.
        """
        dev = device_of(self, deviceId)
        masterDeviceId = dev.get("masterDeviceId") if dev else None

        if not masterDeviceId:
            return None

        for subentry_id, subentry in self._entry.subentries.items():
            if subentry.data.get("deviceId") == masterDeviceId:
                return (DOMAIN, subentry_id)

        return None

    def get_capabilities_for_device(
        self, deviceId: int | None = None
    ) -> list[CapabilityInfos]:
        """Every capability of a device that is worth an entity, as mapped."""
        dev = device_of(self, deviceId)
        if dev is None:
            return []

        modelInfos = get_device_model_infos(self._client.devices, dev)
        reported = {cap["capabilityId"]: cap["value"] for cap in dev["capabilities"]}

        found: dict[int, CapabilityInfos] = {}
        for capabilityId, value in reported.items():
            infos = get_capability_infos(
                modelInfos, capabilityId, value, set(reported)
            )
            if infos is None and self._name_unknown:
                infos = CapabilityInfos(
                    capabilityId=capabilityId,
                    name=f"Capability_{capabilityId}",
                    type=CapabilityType.STRING,
                    category=CapabilityCategory.DIAG,
                )
            # Nothing for an id no row names, empty for one dropped on purpose ;
            # and two ids may say the same thing, of which the first is kept.
            if not infos or infos.get("capabilityDuplicate") in found:
                continue

            infos.deviceId = dev["deviceId"]
            found[capabilityId] = infos

        return without_one_way_duplicates(list(found.values()))

    def get_capability_names(
        self, deviceId: int | None = None
    ) -> tuple[dict[int, str], list[int], list[int]]:
        """Split what a device reports three ways: named, suppressed, unknown.

        Three and not two. `get_capability_infos` answers None for an id
        nothing in the mapping knows, and an empty `CapabilityInfos` for one it
        knows and deliberately does not turn into an entity here -- a flag the
        product does not have, a type the row is absent on, a mode id the
        device reports without steering on. Both are falsy, so reading them the
        same way filed a decision as a gap: this account's 171, 172 and 100507
        have rows and read as unnamed. See docs/decisions.md.

        Read by the diagnostics dump and by the notice that asks for one, so
        the rule lives here rather than in each.
        """
        dev = device_of(self, deviceId)
        if dev is None:
            return {}, [], []

        modelInfos = get_device_model_infos(self._client.devices, dev)
        availableCapabilityIds = {cap["capabilityId"] for cap in dev["capabilities"]}

        mapped: dict[int, str] = {}
        suppressed: list[int] = []
        unmapped: list[int] = []
        for cap in dev["capabilities"]:
            infos = get_capability_infos(
                modelInfos,
                cap["capabilityId"],
                cap["value"],
                availableCapabilityIds,
            )
            if infos:
                mapped[cap["capabilityId"]] = infos.get("name")
            elif infos is None:
                unmapped.append(cap["capabilityId"])
            else:
                suppressed.append(cap["capabilityId"])

        return mapped, sorted(suppressed), sorted(unmapped)

    def get_diagnostics(self) -> dict:
        """Describe the account as the API reports it, for a diagnostics dump.

        Every device the setup returns, whether or not somebody added it :
        unmapped hardware is what a dump is read for. A property of the account
        and not of the hub that happened to be asked. See docs/decisions.md.
        """
        configured = {
            subentry.data.get("deviceId")
            for subentry in self._entry.subentries.values()
        }

        devices = []
        for dev in self._client.devices:
            modelInfos = get_device_model_infos(self._client.devices, dev)

            mapped, suppressed, unmapped = self.get_capability_names(
                dev["deviceId"]
            )

            devices.append(
                {
                    "deviceId": dev["deviceId"],
                    "name": dev["name"],
                    "modelId": dev["modelId"],
                    "productId": dev["productId"],
                    "zoneId": dev["zoneId"],
                    "zoneName": self.get_zone_name(dev["zoneId"]),
                    "tags": dev["tags"],
                    "isConfiguredHere": dev["deviceId"] in configured,
                    # Under the API's own names, so a report can be compared
                    # against docs/api-surface.md without a translation step.
                    **{field: dev.get(field) for field in API_DECLARED_FIELDS},
                    "model": {
                        "name": modelInfos.name,
                        "type": str(modelInfos.type),
                        "infos": {
                            key: str(value)
                            for key, value in modelInfos.items()
                            if key not in ("name", "type")
                        },
                    },
                    "capabilities": {
                        "mapped": mapped,
                        # Known, and deliberately not an entity on this
                        # product. Listed rather than dropped: it is the
                        # difference between "nobody has named this" and
                        # "somebody decided this", and only one of the two is
                        # a report worth opening.
                        "suppressed": suppressed,
                        "unmapped": unmapped,
                        "values": {
                            cap["capabilityId"]: cap["value"]
                            for cap in dev["capabilities"]
                        },
                        # When the device last changed each value, which is
                        # what tells a wrong value from an id the hardware
                        # never feeds at all.
                        "modificationDates": {
                            cap["capabilityId"]: as_epoch(
                                cap.get("modificationDate")
                            )
                            for cap in dev["capabilities"]
                        },
                    },
                }
            )

        return {
            "setup": dict(self._account.setup),
            "zones": list(self._account.zones),
            "devices": devices,
        }

    def get_capability_value(
        self, capabilityId: int, default: str | None = "0"
    ) -> Any:
        """The value the device reports, `default` for an id it does not."""
        dev = device_of(self)
        if dev is None:
            return None

        return next(
            (
                cap["value"]
                for cap in dev["capabilities"]
                if cap["capabilityId"] == capabilityId
            ),
            default,
        )

    def get_capability_modification_date(self, capabilityId: int) -> int | None:
        """When the device last changed one capability, as the API says."""
        dev = device_of(self)
        if dev is None:
            return None

        return next(
            (
                as_epoch(capability.get("modificationDate"))
                for capability in dev["capabilities"]
                if capability["capabilityId"] == capabilityId
            ),
            None,
        )

    def get_last_modification_date(self) -> int | None:
        """The newest modification date this device reports, if it reports one.

        The whole device rather than one capability : any one of them can sit
        unchanged for hours. See docs/decisions.md.
        """
        dev = device_of(self)
        if dev is None:
            return None

        dates = [
            as_epoch(capability.get("modificationDate"))
            for capability in dev["capabilities"]
        ]

        return max([date for date in dates if date is not None], default=None)

    def get_last_poll(self) -> datetime | None:
        """When the integration last heard from the API, as an aware datetime.

        The account's date, not this device's. Paired with
        `get_last_modification_date`, it separates "nothing changed" from
        "nobody asked".
        """
        return self._account.last_poll

    def get_is_available(self, deviceId: int | None = None) -> bool | None:
        """The cloud's own reachability flag for this device (`isAvailable`).

        Finer than `online`, which is the account's session. None when the
        field is absent, so a missing reading is unknown rather than a guessed
        connected state, and not cleared when the session drops.
        """
        dev = device_of(self, deviceId)
        return dev.get("isAvailable") if dev else None

    async def write(
        self,
        steps: Iterable[Step],
        rule: Rule = Rule.STOP,
        landed: Callable[[], None] | None = None,
    ) -> None:
        """Carry a change out, then read the device back.

        The steps go out in order, one execution each ; `rule` says what a
        refusal does to the rest, and `landed` runs once they are all
        written, before the read. The read comes whatever happened. See
        docs/decisions.md.
        """
        refusals: list[HomeAssistantError] = []
        try:
            for capabilityId, value in steps:
                try:
                    await self.set_capability_value(capabilityId, value)
                except HomeAssistantError as err:
                    if rule is Rule.TWICE:
                        await self.set_capability_value(capabilityId, value)
                    elif rule is Rule.ALL:
                        refusals.append(err)
                    else:
                        raise

            if not refusals and landed is not None:
                landed()
        finally:
            await self.async_request_refresh()
        if refusals:
            raise refusals[0]

    async def set_capability_value(self, capabilityId: int, value: str) -> None:
        """Write one capability of this device, or say why it did not land.

        See docs/decisions.md, *A write that does not land says so*.
        """
        _LOGGER.debug("Device %s, writing %s = %s", self._deviceId, capabilityId, value)
        if not self.online:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="cloud_unreachable"
            )

        reported = [
            cap
            for cap in (device_of(self) or {}).get("capabilities", ())
            if cap["capabilityId"] == capabilityId
        ]
        if not reported:
            return

        # Only on a completed execution. See docs/decisions.md.
        if await self._client.write_capability(self._deviceId, capabilityId, value):
            reported[0]["value"] = value
            return

        offline = self.get_is_available() is False
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="device_offline" if offline else "write_not_completed",
        )

    def away_mode_switches(self) -> dict[int, Mapping[str, object]]:
        """The away switches this device reports, with what each one writes."""
        return {
            capabilityId: settings
            for capabilityId, settings in AWAY_MODE_SWITCHES.items()
            if self.get_capability_value(capabilityId, None) is not None
        }

    def reported_away_window(self) -> tuple[int, int] | None:
        """The window the device reports beside its switch, if one is set."""
        for settings in self.away_mode_switches().values():
            value = self.get_capability_value(settings["timestampsCapabilityId"], None)
            try:
                start, end = (int(bound) for bound in value.strip("[]").split(","))
            except (AttributeError, ValueError):
                continue
            if start and end:
                return start, end
        return None

    def _follow_reported_away_window(self) -> None:
        """While the absence is on, the pickers show the one under way.

        Whoever set it -- the vendor app included. See docs/decisions.md.
        """
        if self.is_away() and (window := self.reported_away_window()):
            self.away_window = window

    def reports_absence(self) -> bool:
        """Whether this device says if the absence is on, one way or another."""
        return bool(self.away_mode_switches()) or (
            self.get_capability_value(ROOM_ABSENCE_CAPABILITY_ID, None) is not None
        )

    def absence_under_way(self) -> bool:
        """Whether the absence has started, rather than being on or programmed.

        A room reports it on its own (100261) ; a device with a switch reads
        it there, where 2 is an absence still waiting for its start.
        """
        if self.get_capability_value(ROOM_ABSENCE_CAPABILITY_ID, None) == "1":
            return True
        return any(
            self.get_capability_value(capabilityId, None) == settings["value_on"]
            for capabilityId, settings in self.away_mode_switches().items()
        )

    def is_air_conditioning(self) -> bool:
        """Whether this device, or the gateway it hangs off, is an air
        conditioner, going by the family the API declares.

        What an absence does depends on it : an air conditioner stops. See
        docs/decisions.md.
        """
        dev = device_of(self)
        if dev is None:
            return False

        master = (
            device_of(self, dev["masterDeviceId"])
            if dev.get("masterDeviceId")
            else None
        )
        return any(
            candidate is not None
            and candidate.get("modelFamily") == AIR_CONDITIONING_FAMILY
            for candidate in (dev, master)
        )

    def is_away(self) -> bool:
        """Whether this device's absence is on, or programmed."""
        return any(
            self.get_capability_value(capabilityId, None) != settings["value_off"]
            for capabilityId, settings in self.away_mode_switches().items()
        )

    async def set_away_mode_bound(self, index: int, timestamp: int) -> None:
        """Move the start (index 0) or the end (index 1) of the window.

        Kept on the hub while the absence is off, for the switch to send when
        it is turned on ; sent at once while it is on. See docs/decisions.md.
        """
        start, end = self.away_window
        if index == 0:
            start = timestamp
        elif index == 1:
            end = timestamp
        else:
            return
        self.away_window = (start, end)

        if self.is_away() and away_window_is_valid(start, end):
            await self.set_away_mode(start, end)

    def _account_hubs(self) -> list[Hub]:
        """Every hub of the account this one belongs to, itself included."""
        runtime = getattr(self._entry, "runtime_data", None)
        if runtime is None:
            return [self]

        hubs = list(runtime.hubs.values())
        return hubs if self in hubs else [self, *hubs]

    async def set_away_mode(self, timestampStart, timestampEnd) -> bool:
        """Set the account's absence, or clear it with None, in one go.

        The window is the setup's, so it is sent once ; every device of the
        account that switches the absence then mirrors it and is switched with
        it. See docs/decisions.md.
        """
        if not self.online:
            return False

        if not await self._account.set_absence(timestampStart, timestampEnd):
            return False

        away = timestampStart is not None and timestampEnd is not None
        pair = f"[{timestampStart},{timestampEnd}]" if away else "[0,0]"

        # A start still to come is programmed, as the vendor app writes it.
        # See docs/decisions.md.
        state = "value_off"
        if away:
            now = dt_util.utcnow().timestamp()
            state = "value_pending" if timestampStart > now else "value_on"

        # The setup took the window, so a device refusing to mirror it is
        # not a failure. See docs/decisions.md.
        for hub in self._account_hubs():
            switches = hub.away_mode_switches()
            if not switches:
                continue

            # Cleared, the pickers go back to what the switch would send.
            hub.away_window = (timestampStart, timestampEnd)

            try:
                for capabilityId, settings in switches.items():
                    await hub.set_capability_value(
                        settings["timestampsCapabilityId"], pair
                    )
                    await hub.set_capability_value(capabilityId, settings[state])
            except HomeAssistantError as err:
                _LOGGER.warning("Device did not mirror the absence: %s", err)

            await hub.async_request_refresh()

        _LOGGER.info("The absence is now %s", pair if away else "cleared")

        return True


def away_window_is_valid(
    timestampStart, timestampEnd, now: float | None = None
) -> bool:
    """Whether a window is one worth sending : both ends, in order, not over."""
    if now is None:
        now = dt_util.utcnow().timestamp()

    return (
        bool(timestampStart)
        and bool(timestampEnd)
        and timestampStart < timestampEnd
        and timestampEnd > now
    )


def device_fields(coordinator: Hub, device_uniq_id: str) -> dict[str, Any]:
    """The device every entity of one subentry belongs to, as keywords.

    Setup registers every device from this before any platform runs, so what
    the registry holds and what the entities declare are the same description.
    Keywords, not a DeviceInfo : see docs/decisions.md.
    """
    model_name = coordinator.get_model_infos().name
    fields: dict[str, Any] = {
        "identifiers": {(DOMAIN, device_uniq_id)},
        "manufacturer": "Atlantic",
        "name": model_name,
        "model": model_name,
        "serial_number": coordinator.get_serial_number(),
        # On the device and not only as a diagnostic entity : "which version
        # is this box on" is the first line of a bug report.
        "sw_version": coordinator.get_software_version(),
    }
    via_device = coordinator.get_via_device()
    if via_device is not None:
        fields |= via_device_info(
            coordinator.hass, via_device, coordinator.config_entry.entry_id
        )

    return fields


def device_info_for(coordinator: Hub, device_uniq_id: str) -> DeviceInfo:
    """The device every entity of one subentry belongs to."""
    return DeviceInfo(**device_fields(coordinator, device_uniq_id))


class CozytouchDeviceEntity(CoordinatorEntity):
    """A coordinator entity that belongs to one subentry's device."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator: Hub, subentry_id: str) -> None:
        """Follow the device's updates, and keep what identifies it."""
        super().__init__(coordinator)
        self._subentry_id = subentry_id

    @property
    def device_info(self) -> DeviceInfo:
        """The device as every entity of it declares it."""
        return device_info_for(self.coordinator, self._subentry_id)


def add_capability_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    builders: Mapping[CapabilityType, Callable],
) -> None:
    """Build one platform's entities from the capabilities each device reports.

    `builders` maps a capability type to what to make of it : called with the
    device, the capability and the subentry's id, for one entity or a list. A
    type absent from the map belongs to another platform.
    """
    for subentry_id in config_entry.subentries:
        hub = config_entry.runtime_data.hubs[subentry_id]

        entities: list[CozytouchDeviceEntity] = []
        for capability in hub.get_capabilities_for_device():
            if build := builders.get(capability.type):
                built = build(hub, capability, subentry_id)
                entities += built if isinstance(built, list) else [built]

        if entities:
            async_add_entities(entities, True, config_subentry_id=subentry_id)

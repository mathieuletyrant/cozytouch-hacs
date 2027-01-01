"""Whether the account answers, and whether the cloud sees the device."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from ..account.const import UNIQUE_ID_PREFIX
from ..account.entry import CozytouchConfigEntry
from .hub import CozytouchDeviceEntity, Hub, device_fields


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add both to every device."""
    # Per device rather than per account : it is the device page it shows up
    # on. See docs/decisions.md.
    for subentry_id, subentry in config_entry.subentries.items():
        hub = config_entry.runtime_data.hubs[subentry_id]
        async_add_entities(
            [
                CloudConnectivity(hub, subentry_id, subentry.title),
                DeviceAvailability(hub, subentry_id),
            ],
            True,
            config_subentry_id=subentry_id,
        )


class _ConnectivitySensor(CozytouchDeviceEntity, BinarySensorEntity):
    """A diagnostic told at each update, and unknown before the first."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _key: str

    def __init__(self, coordinator: Hub, subentry_id: str) -> None:
        """Key the sensor on the device, since no capability makes it."""
        super().__init__(coordinator, subentry_id)
        self._attr_unique_id = f"{UNIQUE_ID_PREFIX}_{subentry_id}_{self._key}"

    def _connected(self) -> bool | None:
        raise NotImplementedError

    @callback
    def _handle_coordinator_update(self) -> None:
        """Ask again whether it is connected."""
        self._attr_is_on = self._connected()
        super()._handle_coordinator_update()


class CloudConnectivity(_ConnectivitySensor):
    """Whether Atlantic's cloud answers the account.

    Off as soon as it stops, though the other entities keep their values a
    while. See docs/decisions.md.
    """

    _attr_name = "Cozytouch"
    _key = "cloud_connectivity"

    def __init__(self, coordinator: Hub, subentry_id: str, title: str) -> None:
        """Keep the subentry's title, which names the device."""
        super().__init__(coordinator, subentry_id)
        self._title = title

    @property
    def device_info(self) -> DeviceInfo:
        """The device, under the subentry's title rather than the model."""
        fields = device_fields(self.coordinator, self._subentry_id)
        return DeviceInfo(**(fields | {"name": self._title}))

    def _connected(self) -> bool:
        return self.coordinator.account.reachable

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Why it is off and for how long, while Atlantic is not answering."""
        account = self.coordinator.account
        return {
            "consecutive_failures": account.failures,
            "last_error": account.last_error,
            "failing_since": account.failing_since.isoformat()
            if account.failing_since
            else None,
            "next_try_in": round(account.outage_remaining) or None,
        }


class DeviceAvailability(_ConnectivitySensor):
    """Whether the cloud reports this device as reachable (`isAvailable`).

    The cloud's per-device flag, where CloudConnectivity is the account's
    session. Stays available itself when the session drops, and unknown when
    the field is absent. See docs/decisions.md.
    """

    _attr_translation_key = "device_availability"
    _key = "device_availability"

    def _connected(self) -> bool | None:
        return self.coordinator.get_is_available()

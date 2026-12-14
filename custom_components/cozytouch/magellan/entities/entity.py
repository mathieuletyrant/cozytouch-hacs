"""What every Magellan entity shares : its device, and how a platform is filled."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ...account.entry import CozytouchConfigEntry
from ..hub import device_info_for
from ..infos import CapabilityType


class CozytouchDeviceEntity(CoordinatorEntity):
    """A coordinator entity that belongs to one subentry's device."""

    _device_uniq_id: str

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device info."""
        return device_info_for(self.coordinator, self._device_uniq_id)


def add_capability_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities,
    builders: dict[CapabilityType, Callable],
) -> None:
    """Build one platform's entities from the capabilities each device reports.

    `builders` maps a capability type to what to make of it, called with the
    four arguments every entity here takes and returning one entity or several.
    A type absent from the map belongs to another platform.
    """
    for subentry_id, subentry in config_entry.subentries.items():
        hub = config_entry.runtime_data.hubs[subentry_id]

        entities = []
        for capability in hub.get_capabilities_for_device():
            builder = builders.get(capability.type)
            if builder is None:
                continue

            built = builder(
                coordinator=hub,
                capability=capability,
                config_title=subentry.title,
                config_uniq_id=subentry_id,
            )
            entities.extend(built if isinstance(built, list) else [built])

        if entities:
            async_add_entities(entities, True, config_subentry_id=subentry_id)

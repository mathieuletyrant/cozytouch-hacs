"""What every Overkiz entity shares : its device, and the tile it sits under."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..account.device_link import via_device_info
from . import writes
from .coordinator import OverkizCoordinator
from .devices import attribute, is_hot_water, main_of, main_url, state

# The label the server gives a main component nobody named, and the product
# types a name is translated for. See docs/decisions.md.
UNNAMED = "HP_Actuator"
PRODUCT_NAMES = {
    "heatPump": "overkiz_heat_pump",
    "boiler": "overkiz_boiler",
    "hybrid": "overkiz_hybrid",
}
# What the server calls a part nobody can name : a word, then the address
# and the part in brackets.
GENERATED = re.compile(r"^\S+ \(\S+#\d+\)$")


def device_fields(coordinator: OverkizCoordinator, url: str) -> dict[str, Any]:
    """The registry's fields for a heat pump or a zone, as keywords.

    Setup registers every tile's device from this before any platform runs.
    Keywords, not a DeviceInfo : see docs/decisions.md.
    """
    device = coordinator.data[url]
    main = coordinator.data.get(main_url(url), device)

    fields: dict[str, Any] = {
        "identifiers": {(coordinator.domain, url)},
        "manufacturer": (
            writes.is_heater(main) and state(main, "core:ManufacturerNameState")
        )
        or attribute(main, "core:Manufacturer"),
        "model": state(main, "core:ProductModelNameState"),
        "sw_version": attribute(main, "core:FirmwareRevision"),
    }
    product = PRODUCT_NAMES.get(state(device, "io:PassAPCProductTypeState"))
    label = device.get("label") or ""
    if label == UNNAMED and product:
        fields["translation_key"] = product
    elif is_hot_water(device) and (not label or GENERATED.match(label)):
        fields["translation_key"] = "overkiz_hot_water"
    else:
        fields["name"] = device.get("label")
    if url != main_url(url) and main_url(url) in coordinator.data:
        fields |= via_device_info(
            coordinator.hass,
            (coordinator.domain, main_url(url)),
            coordinator.config_entry.entry_id,
        )
    return fields


def device_info(coordinator: OverkizCoordinator, url: str) -> DeviceInfo:
    """The registry's fields for a heat pump or a zone."""
    return DeviceInfo(**device_fields(coordinator, url))


class OverkizEntity(CoordinatorEntity[OverkizCoordinator]):
    """An entity reading one Overkiz device, shown under its tile's device."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: OverkizCoordinator, url: str, owner_url: str, key: str
    ) -> None:
        """Bind to a device URL ; the unique id is that URL and a key."""
        super().__init__(coordinator)
        self._url = url
        self._attr_unique_id = f"overkiz_{url}_{key}"
        self._attr_device_info = device_info(coordinator, owner_url)

    @property
    def device(self) -> dict | None:
        """The device as last read, None once the setup stops listing it."""
        return self.coordinator.data.get(self._url)

    def _refreshes(self) -> list[writes.Step]:
        """The refreshes that follow a change to this device."""
        device = self.device
        if device is None:
            return []
        return writes.refreshes(device, main_of(self._url, self.coordinator.data))

    @property
    def available(self) -> bool:
        """Read, still listed, and not reported unavailable by the server."""
        device = self.device
        return (
            super().available and device is not None and device.get("available", True)
        )

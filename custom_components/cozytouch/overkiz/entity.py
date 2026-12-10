"""What every Overkiz entity shares : its device, and the tile it sits under."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import OverkizCoordinator
from .devices import MAIN_PART, address, attribute, is_zone, state

# The label the server gives a main component nobody named, and the product
# types a name is translated for. See docs/decisions.md.
UNNAMED = "HP_Actuator"
PRODUCT_NAMES = {
    "heatPump": "overkiz_heat_pump",
    "boiler": "overkiz_boiler",
    "hybrid": "overkiz_hybrid",
}


def device_info(coordinator: OverkizCoordinator, url: str) -> DeviceInfo:
    """The registry's fields for a heat pump or a zone."""
    device = coordinator.data[url]
    main_url = f"{address(url)}#{MAIN_PART}"
    main = coordinator.data.get(main_url, device)

    info = DeviceInfo(
        identifiers={(coordinator.domain, url)},
        manufacturer=attribute(main, "core:Manufacturer"),
        model=state(main, "core:ProductModelNameState"),
        sw_version=attribute(main, "core:FirmwareRevision"),
    )
    product = PRODUCT_NAMES.get(state(device, "io:PassAPCProductTypeState"))
    if device.get("label") == UNNAMED and product:
        info["translation_key"] = product
    else:
        info["name"] = device.get("label")
    if is_zone(device) and main_url in coordinator.data:
        info["via_device"] = (coordinator.domain, main_url)
    return info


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

    @property
    def available(self) -> bool:
        """Read, still listed, and not reported unavailable by the server."""
        device = self.device
        return (
            super().available and device is not None and device.get("available", True)
        )

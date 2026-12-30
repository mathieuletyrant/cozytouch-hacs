"""How a device names the one it is reached through, for both protocols."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo

# see docs/decisions.md
_VIA_DEVICE_ID_SUPPORTED = "via_device_id" in DeviceInfo.__annotations__


def via_device_info(
    hass: HomeAssistant, via_device: tuple[str, str], entry_id: str
) -> dict[str, Any]:
    """The gateway link, keyed the way the running Home Assistant wants it.

    Empty when the registry does not hold the gateway. See docs/decisions.md.
    """
    if not _VIA_DEVICE_ID_SUPPORTED:
        return {"via_device": via_device}

    gateway = dr.async_get(hass).async_get_device_by_identifier(via_device, entry_id)
    if gateway is None:
        return {}

    return {"via_device_id": gateway.id}

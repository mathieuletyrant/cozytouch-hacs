"""The binary_sensor platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .magellan.entities import binary_sensor as magellan
from .magellan.hub import CozytouchConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities."""
    await magellan.async_setup_entry(hass, config_entry, async_add_entities)

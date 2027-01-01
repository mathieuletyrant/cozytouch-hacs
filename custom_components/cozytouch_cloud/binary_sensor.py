"""The binary_sensor platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .account.entry import CozytouchConfigEntry
from .magellan import binary_sensor as magellan


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities."""
    magellan.add_entities(config_entry, async_add_entities)

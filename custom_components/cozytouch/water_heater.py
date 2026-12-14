"""The water_heater platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .account.entry import CozytouchConfigEntry
from .magellan.entities import water_heater as magellan
from .overkiz.entities.water_heater import build_water_heaters


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities, then the Overkiz ones."""
    await magellan.async_setup_entry(hass, config_entry, async_add_entities)

    if overkiz := config_entry.runtime_data.overkiz:
        async_add_entities(build_water_heaters(overkiz))

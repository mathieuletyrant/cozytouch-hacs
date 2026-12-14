"""The switch platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .account.entry import CozytouchConfigEntry
from .magellan.entities import switch as magellan
from .overkiz.entities.switch import build_switches


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities, then the Overkiz ones."""
    await magellan.async_setup_entry(hass, config_entry, async_add_entities)

    if overkiz := config_entry.runtime_data.overkiz:
        async_add_entities(build_switches(overkiz))

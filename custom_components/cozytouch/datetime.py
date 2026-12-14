"""The datetime platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .account.entry import CozytouchConfigEntry
from .magellan.entities import datetime as magellan
from .overkiz.entities.datetime import build_datetimes


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities, then the Overkiz ones."""
    await magellan.async_setup_entry(hass, config_entry, async_add_entities)

    if overkiz := config_entry.runtime_data.overkiz:
        async_add_entities(build_datetimes(overkiz))

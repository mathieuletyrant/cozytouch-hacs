"""The datetime platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .account.entry import CozytouchConfigEntry
from .magellan import datetime as magellan
from .overkiz.datetime import build_datetimes


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities, then the Overkiz ones."""
    magellan.add_entities(config_entry, async_add_entities)

    if overkiz := config_entry.runtime_data.overkiz:
        async_add_entities(build_datetimes(overkiz))

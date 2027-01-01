"""The select platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .account.entry import CozytouchConfigEntry
from .account.tariff_entities import tariff_plans
from .magellan import select as magellan
from .overkiz.select import build_selects, is_withdrawn


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities, the Overkiz ones, then the setup's."""
    magellan.add_entities(config_entry, async_add_entities)

    if overkiz := config_entry.runtime_data.overkiz:
        registry = er.async_get(hass)
        for found in er.async_entries_for_config_entry(
            registry, config_entry.entry_id
        ):
            if found.domain == "select" and is_withdrawn(found.unique_id):
                registry.async_remove(found.entity_id)

        async_add_entities(build_selects(overkiz))

    # The setup's, not a device's, so under no subentry.
    if entities := tariff_plans(config_entry):
        async_add_entities(entities, False)

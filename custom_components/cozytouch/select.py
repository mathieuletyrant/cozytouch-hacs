"""The select platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .account.entities.tariff import tariff_plans
from .account.entry import CozytouchConfigEntry
from .magellan.entities import select as magellan
from .overkiz.entities.select import build_selects


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities, the Overkiz ones, then the setup's."""
    await magellan.async_setup_entry(hass, config_entry, async_add_entities)

    if overkiz := config_entry.runtime_data.overkiz:
        async_add_entities(build_selects(overkiz))

    # The setup's, not a device's, so under no subentry.
    if entities := tariff_plans(config_entry):
        async_add_entities(entities, False)

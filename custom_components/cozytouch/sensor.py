"""The sensor platform : what each half of the integration shows."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .account.entities.consumption import consumption_sensors
from .account.entry import CozytouchConfigEntry
from .magellan.entities import sensor as magellan
from .overkiz.entities.sensor import build_sensors, replaced


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the Magellan devices' entities, the Overkiz ones, then the setup's."""
    await magellan.async_setup_entry(hass, config_entry, async_add_entities)

    if overkiz := config_entry.runtime_data.overkiz:
        # A setpoint was a sensor before it could be written : see
        # docs/decisions.md.
        registry = er.async_get(hass)
        ours = {
            found.unique_id: found.entity_id
            for found in er.async_entries_for_config_entry(
                registry, config_entry.entry_id
            )
            if found.domain == "sensor"
        }
        for unique_id in replaced(overkiz, list(ours)):
            registry.async_remove(ours[unique_id])

        async_add_entities(build_sensors(overkiz))

    # The setup's, not a device's, so under no subentry.
    if consumed := consumption_sensors(config_entry):
        async_add_entities(consumed, False)

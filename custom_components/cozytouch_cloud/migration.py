"""Take over an account set up under the old domain, cozytouch.

Two ways in. The bridge release (2026.12) hands the entry over itself and
leaves `legacy_entry_id` on it ; the registries are already moved, and this
only finishes. An install that skipped the bridge still holds a cozytouch
entry : the config flow offers to take it over, and this moves its devices
and entities. That entry may also be gduteil/cozytouch's, which can keep
running beside this one. See docs/decisions.md, *A domain of its own*.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.loader import async_get_custom_components

from .magellan.const import DOMAIN, LEGACY_DOMAIN

_LOGGER = logging.getLogger(__name__)

LEGACY_KEY = "legacy_entry_id"
TAKEN_OVER_VERSION = 2


def legacy_entries(hass: HomeAssistant) -> list[ConfigEntry]:
    """Entries the old domain holds in a shape this can take over."""
    return [
        entry
        for entry in hass.config_entries.async_entries(LEGACY_DOMAIN)
        if entry.version == TAKEN_OVER_VERSION
    ]


async def async_legacy_runs(hass: HomeAssistant) -> bool:
    """Code installed under the old domain still sets up an entry of its own.

    Then the old service names and the card's old URL are its to answer.
    """
    if LEGACY_DOMAIN not in await async_get_custom_components(hass):
        return False
    return any(
        entry.disabled_by is None
        for entry in hass.config_entries.async_entries(LEGACY_DOMAIN)
    )


def legacy_is_running(entry: ConfigEntry) -> bool:
    """The old code is still installed and has this entry set up."""
    return entry.state is ConfigEntryState.LOADED


def import_data(old: ConfigEntry) -> dict:
    """The same account, options and subentry ids, pointing back at the old."""
    return {
        "title": old.title,
        "data": {**old.data, LEGACY_KEY: old.entry_id},
        "options": dict(old.options),
        "subentries": [
            {
                "subentry_id": sub.subentry_id,
                "subentry_type": sub.subentry_type,
                "title": sub.title,
                "unique_id": sub.unique_id,
                "data": dict(sub.data),
            }
            for sub in old.subentries.values()
        ],
    }


def moved_identifier(
    identifier: tuple[str, str], old_id: str, new_id: str
) -> tuple[str, str]:
    """A device identifier under the new domain ; other integrations' stay."""
    domain, value = identifier
    if domain != LEGACY_DOMAIN:
        return identifier
    return (DOMAIN, value.replace(old_id, new_id))


async def async_take_over(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Move the old entry's devices and entities onto this one, then drop it."""
    old_id = entry.data.get(LEGACY_KEY)
    if old_id is None:
        return

    entities = er.async_get(hass)
    moved_entities = 0
    for entity in er.async_entries_for_config_entry(entities, old_id):
        # The consumption sensors carry the entry id. An unchanged unique id
        # must not be passed : the registry finds it in use, by itself.
        unique_id = entity.unique_id.replace(old_id, entry.entry_id)
        renamed = {"new_unique_id": unique_id} if unique_id != entity.unique_id else {}
        entities.async_update_entity_platform(
            entity.entity_id,
            DOMAIN,
            new_config_entry_id=entry.entry_id,
            new_config_subentry_id=entity.config_subentry_id,
            **renamed,
        )
        moved_entities += 1

    devices = dr.async_get(hass)
    moved_devices = 0
    for device in dr.async_entries_for_config_entry(devices, old_id):
        for subentry_id in device.config_entries_subentries.get(old_id, {None}):
            devices.async_update_device(
                device.id,
                add_config_entry_id=entry.entry_id,
                add_config_subentry_id=subentry_id,
            )
        devices.async_update_device(
            device.id,
            new_identifiers={
                moved_identifier(identifier, old_id, entry.entry_id)
                for identifier in device.identifiers
            },
            remove_config_entry_id=old_id,
        )
        moved_devices += 1

    if hass.config_entries.async_get_entry(old_id) is not None:
        await hass.config_entries.async_remove(old_id)

    data = dict(entry.data)
    data.pop(LEGACY_KEY)
    hass.config_entries.async_update_entry(entry, data=data)
    _LOGGER.info(
        "Took over %s entities and %s devices from the cozytouch entry %s",
        moved_entities,
        moved_devices,
        old_id,
    )

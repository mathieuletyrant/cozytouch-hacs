"""Take over an account set up under the old domain, cozytouch.

Two ways in. The bridge release (2026.12) hands the entry over itself and
leaves `legacy_entry_id` on it ; the registries are already moved, and this
only finishes. An install that skipped the bridge still holds a cozytouch
entry : the config flow offers to take it over, and this moves its devices
and entities. That entry may also be gduteil/cozytouch's, which can keep
running beside this one ; its 1.4 holds one entry per device (version 1),
and the account's are taken over together. See docs/decisions.md, *A domain
of its own*.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.loader import async_get_custom_components

from .account.const import DOMAIN, LEGACY_DOMAIN, SUBENTRY_TYPE

_LOGGER = logging.getLogger(__name__)

LEGACY_KEY = "legacy_entry_id"
# The entries of 1.4, each of which is a subentry here under its own id.
DEVICE_ENTRIES_KEY = "legacy_device_entry_ids"
TAKEN_OVER_VERSION = 2
DEVICE_ENTRY_VERSION = 1


def account_unique_id(username: str) -> str:
    """What an account's entry is known by, the same under both domains."""
    return f"cozytouch_{username.lower()}"


def legacy_account(hass: HomeAssistant) -> list[ConfigEntry]:
    """One account the old domain holds : its entry, or 1.4's per device.

    Empty when there is nothing to take over. An account set up here already
    is not offered from 1.4's entries, which an update can leave behind.
    """
    entries = hass.config_entries.async_entries(LEGACY_DOMAIN)
    for entry in entries:
        if entry.version == TAKEN_OVER_VERSION:
            return [entry]

    held = {entry.unique_id for entry in hass.config_entries.async_entries(DOMAIN)}
    accounts: dict[str, list[ConfigEntry]] = {}
    for entry in entries:
        if entry.version != DEVICE_ENTRY_VERSION or not (
            {"username", "password", "deviceId"} <= entry.data.keys()
        ):
            continue
        unique_id = account_unique_id(entry.data["username"])
        if unique_id not in held:
            accounts.setdefault(unique_id, []).append(entry)
    return next(iter(accounts.values()), [])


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


def import_device_entries(entries: list[ConfigEntry]) -> dict:
    """1.4's entries as one account, each entry's id kept as a subentry's.

    Its unique ids are built from the entry id as ours are from the subentry
    id, so that is what keeps its entities.
    """
    # A password changed since is right in the entry that still connects.
    account = next((old for old in entries if legacy_is_running(old)), entries[0])
    return {
        "title": account.data["username"],
        "data": {
            "username": account.data["username"],
            "password": account.data["password"],
            DEVICE_ENTRIES_KEY: [old.entry_id for old in entries],
        },
        "options": {
            key: any(old.data.get(key, False) for old in entries)
            for key in ("create_unknown", "dump_json")
        },
        "subentries": [
            {
                "subentry_id": old.entry_id,
                "subentry_type": SUBENTRY_TYPE,
                "title": old.title,
                "unique_id": f"cozytouch_{old.data['deviceId']}",
                "data": {
                    "deviceId": old.data["deviceId"],
                    "name": old.data.get("name", old.title),
                },
            }
            for old in entries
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
    """Move the old entries' devices and entities onto this one, then drop them."""
    await _async_take_over_device_entries(hass, entry)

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


async def _async_take_over_device_entries(
    hass: HomeAssistant, entry: ConfigEntry
) -> None:
    """The same for 1.4's entries : one each, whose id is now a subentry's."""
    old_ids = entry.data.get(DEVICE_ENTRIES_KEY)
    if old_ids is None:
        return

    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    for old_id in old_ids:
        for entity in er.async_entries_for_config_entry(entities, old_id):
            # No time entity is built here : those go with their entry.
            if entity.domain == "time":
                continue
            entities.async_update_entity_platform(
                entity.entity_id,
                DOMAIN,
                new_config_entry_id=entry.entry_id,
                new_config_subentry_id=old_id,
            )

        for device in dr.async_entries_for_config_entry(devices, old_id):
            devices.async_update_device(
                device.id,
                add_config_entry_id=entry.entry_id,
                add_config_subentry_id=old_id,
            )
            devices.async_update_device(
                device.id,
                new_identifiers={
                    (DOMAIN, value) if domain == LEGACY_DOMAIN else (domain, value)
                    for domain, value in device.identifiers
                },
                remove_config_entry_id=old_id,
            )

        if hass.config_entries.async_get_entry(old_id) is not None:
            await hass.config_entries.async_remove(old_id)

    data = dict(entry.data)
    data.pop(DEVICE_ENTRIES_KEY)
    # 1.4's entities predate every cleanup of async_migrate_entry.
    hass.config_entries.async_update_entry(entry, data=data, minor_version=1)
    _LOGGER.info("Took over %s device entries of cozytouch 1.4", len(old_ids))

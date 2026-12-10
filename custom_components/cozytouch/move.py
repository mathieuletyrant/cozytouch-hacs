"""Hand the account over to the next domain, cozytouch_cloud.

The Marketplace cannot update across a domain change, nor uninstall while an
entry of the domain exists : this is the step in between. See
docs/decisions.md, *A domain of its own*.
"""

from __future__ import annotations

from collections.abc import Iterable
from types import MappingProxyType
from typing import Any

from awesomeversion import AwesomeVersion, AwesomeVersionException

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)

from .magellan.const import DOMAIN

NEW_DOMAIN = "cozytouch_cloud"

# The first release under NEW_DOMAIN, betas included.
MOVE_VERSION = AwesomeVersion("2027.1.0b0")

REPOSITORY = "mathieuletyrant/cozytouch-hacs"

MOVE_ISSUE = "move_to_cozytouch_cloud"

# Set on the new entry, so the new code knows it was handed one.
LEGACY_KEY = "legacy_entry_id"


def _is_our_update(state: State) -> bool:
    """The Marketplace's (or HACS's) update entity for this repository."""
    release_url = str(state.attributes.get("release_url") or "")
    picture = str(state.attributes.get("entity_picture") or "")
    return f"github.com/{REPOSITORY}/" in release_url or (
        f"/integration/{DOMAIN}/icon.png" in picture
    )


def offered_version(states: Iterable[State]) -> AwesomeVersion | None:
    """The newest version of this repository Home Assistant knows about."""
    for state in states:
        if not _is_our_update(state):
            continue
        latest = state.attributes.get("latest_version")
        if not latest:
            continue
        try:
            return AwesomeVersion(str(latest))
        except AwesomeVersionException:
            continue
    return None


def move_is_offered(states: Iterable[State]) -> bool:
    """Whether the release under the new domain is out."""
    version = offered_version(states)
    if version is None:
        return False
    try:
        return version >= MOVE_VERSION
    except AwesomeVersionException:
        return False


@callback
def async_check_move(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Raise the move issue once the new release is offered, and only then.

    Before it is out, there is nothing to reinstall onto : preparing would
    leave the account on a domain no installed code serves.
    """
    if move_is_offered(hass.states.async_all("update")):
        ir.async_create_issue(
            hass,
            DOMAIN,
            MOVE_ISSUE,
            data={"entry_id": entry.entry_id},
            is_fixable=True,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=MOVE_ISSUE,
            translation_placeholders={"version": str(offered_version(
                hass.states.async_all("update")
            ))},
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, MOVE_ISSUE)


@callback
def async_watch_move(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Check now, and again whenever an update entity changes."""
    async_check_move(hass, entry)

    @callback
    def _is_update(event_data: dict[str, Any]) -> bool:
        return str(event_data.get("entity_id", "")).startswith("update.")

    @callback
    def _changed(event: Event) -> None:
        async_check_move(hass, entry)

    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _changed, event_filter=_is_update)
    )


def new_entry_for(old: ConfigEntry) -> ConfigEntry:
    """The same account under NEW_DOMAIN : same data, options and subentry ids.

    The subentry ids are kept because every unique id is built from one, so
    nothing has to be renamed but the ids that carry the entry id itself.
    """
    return ConfigEntry(
        domain=NEW_DOMAIN,
        title=old.title,
        data={**old.data, LEGACY_KEY: old.entry_id},
        options=dict(old.options),
        subentries_data=[
            {
                "subentry_id": sub.subentry_id,
                "subentry_type": sub.subentry_type,
                "title": sub.title,
                "unique_id": sub.unique_id,
                "data": dict(sub.data),
            }
            for sub in old.subentries.values()
        ],
        version=old.version,
        minor_version=old.minor_version,
        source=old.source,
        unique_id=old.unique_id,
        discovery_keys=MappingProxyType({}),
        pref_disable_new_entities=old.pref_disable_new_entities,
        pref_disable_polling=old.pref_disable_polling,
    )


def moved_identifier(
    identifier: tuple[str, str], old_id: str, new_id: str
) -> tuple[str, str]:
    """A device identifier under NEW_DOMAIN ; other integrations' stay."""
    domain, value = identifier
    if domain != DOMAIN:
        return identifier
    return (NEW_DOMAIN, value.replace(old_id, new_id))


async def async_prepare_move(hass: HomeAssistant, old: ConfigEntry) -> ConfigEntry:
    """Move the account, its devices and its entities onto NEW_DOMAIN.

    Entity ids, device ids, names, areas, labels, aliases, exposure and
    history are keyed on what does not change here, so they all follow.
    """
    new = new_entry_for(old)

    # Entities that are loaded cannot change platform.
    await hass.config_entries.async_unload(old.entry_id)
    # Set up at once, and failing to : the code is not installed yet.
    await hass.config_entries.async_add(new)
    # Its fix offers to delete the entry, which is the one thing not to do.
    ir.async_delete_issue(hass, "homeassistant", f"integration_not_found.{NEW_DOMAIN}")

    old_id, new_id = old.entry_id, new.entry_id

    entities = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(entities, old_id):
        # The consumption sensors carry the entry id. An unchanged unique id
        # must not be passed : the registry finds it in use, by itself.
        unique_id = entity.unique_id.replace(old_id, new_id)
        renamed = {"new_unique_id": unique_id} if unique_id != entity.unique_id else {}
        entities.async_update_entity_platform(
            entity.entity_id,
            NEW_DOMAIN,
            new_config_entry_id=new_id,
            new_config_subentry_id=entity.config_subentry_id,
            **renamed,
        )

    devices = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, old_id):
        for subentry_id in device.config_entries_subentries.get(old_id, {None}):
            devices.async_update_device(
                device.id,
                add_config_entry_id=new_id,
                add_config_subentry_id=subentry_id,
            )
        devices.async_update_device(
            device.id,
            new_identifiers={
                moved_identifier(identifier, old_id, new_id)
                for identifier in device.identifiers
            },
            remove_config_entry_id=old_id,
        )

    await hass.config_entries.async_remove(old_id)
    return new

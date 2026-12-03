"""The hand-over to cozytouch_cloud : when it is offered, and what it carries.

The repair must appear only once the release under the new domain is offered
by this repository's update entity, and never for another repository's ; the
new entry must carry the account, its options and its subentry ids unchanged,
because every unique id is built from a subentry id. The registry moves
themselves were measured on the test Home Assistant : docs/decisions.md, *A
domain of its own*.
"""

import pytest

from custom_components.cozytouch.move import (
    LEGACY_KEY,
    NEW_DOMAIN,
    move_is_offered,
    moved_identifier,
    new_entry_for,
    offered_version,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import State

OURS = "https://github.com/mathieuletyrant/cozytouch-hacs/releases/tag/{}"


def update(latest, url=OURS, picture=None):
    attributes = {"latest_version": latest, "release_url": url.format(latest)}
    if picture:
        attributes["entity_picture"] = picture
    return State("update.atlantic_cozytouch_update", "on", attributes)


@pytest.mark.parametrize(
    ("latest", "offered"),
    [
        ("2026.12.3", False),
        ("2027.1.0b0", True),
        ("2027.1.0b2", True),
        ("2027.1.0", True),
        ("2027.2.1", True),
        ("not a version", False),
    ],
)
def test_offered_from_the_first_beta_under_the_new_domain(latest, offered):
    assert move_is_offered([update(latest)]) is offered


def test_another_repository_does_not_count():
    other = update("2030.1.0", url="https://github.com/someone/else/releases/tag/{}")
    assert offered_version([other]) is None
    assert not move_is_offered([other])


def test_marketplace_entity_found_by_its_picture():
    found = update(
        "2027.1.0",
        url="https://github.com/renamed/repository/releases/tag/{}",
        picture="/api/brands/integration/cozytouch/icon.png?token=x",
    )
    assert move_is_offered([found])


def test_nothing_offered_without_an_update_entity():
    assert not move_is_offered([])


def test_new_entry_keeps_the_account_and_the_subentry_ids():
    old = ConfigEntry(
        domain="cozytouch",
        title="me@example.com",
        data={"username": "me@example.com", "password": "pw"},
        options={"poll_interval": 120},
        subentries_data=[
            {
                "subentry_id": "SUB1",
                "subentry_type": "device",
                "title": "Salon",
                "unique_id": "cozytouch_1001",
                "data": {"deviceId": 1001},
            }
        ],
        version=2,
        minor_version=5,
        source="user",
        unique_id="cozytouch_me@example.com",
        discovery_keys={},
    )
    new = new_entry_for(old)

    assert new.domain == NEW_DOMAIN
    assert new.entry_id != old.entry_id
    assert new.data == {**old.data, LEGACY_KEY: old.entry_id}
    assert dict(new.options) == {"poll_interval": 120}
    assert (new.version, new.minor_version) == (2, 5)
    assert new.unique_id == old.unique_id
    assert list(new.subentries) == ["SUB1"]
    sub = new.subentries["SUB1"]
    assert (sub.title, sub.unique_id, dict(sub.data)) == (
        "Salon",
        "cozytouch_1001",
        {"deviceId": 1001},
    )


@pytest.mark.parametrize(
    ("identifier", "moved"),
    [
        (("cozytouch", "SUB1"), (NEW_DOMAIN, "SUB1")),
        (("cozytouch", "OLD"), (NEW_DOMAIN, "NEW")),
        (("mqtt", "OLD"), ("mqtt", "OLD")),
    ],
)
def test_device_identifiers(identifier, moved):
    assert moved_identifier(identifier, "OLD", "NEW") == moved

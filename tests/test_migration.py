"""The take-over of an account left under the old domain, cozytouch.

This is the one path that carries somebody's devices and entities across the
rename, so what it must keep is pinned here : the account, its options and its
subentry ids (every unique id is built from one), the entity ids (moved, never
recreated), the unique ids but for those that carry the entry id, the device
ids, and other integrations' identifiers on a shared device. The old entry
goes, and the marker with it, so a second setup moves nothing.

gduteil/cozytouch 1.4 held one entry per device. Those of one account become
one entry, each old entry id kept as a subentry's : 1.4 built its unique ids
from the first as this builds them from the second.

The registries are faked at the module's seam, the way
tests/test_prog_visibility.py fakes them : what the take-over reads is one
entry's entities and devices, and what it does is the calls asserted below.
It was also run end to end on a test Home Assistant and on the maintainer's
account : docs/decisions.md, *A domain of its own*.
"""

import asyncio
from types import MappingProxyType, SimpleNamespace

import pytest

from custom_components.cozytouch_cloud import config_flow, migration
from custom_components.cozytouch_cloud.account.const import DOMAIN, LEGACY_DOMAIN
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState

OLD = "OLDENTRY"
NEW = "NEWENTRY"


def old_entry(state=ConfigEntryState.NOT_LOADED, version=2, disabled_by=None):
    return SimpleNamespace(
        entry_id=OLD,
        domain=LEGACY_DOMAIN,
        version=version,
        disabled_by=disabled_by,
        title="me@example.com",
        unique_id="cozytouch_me@example.com",
        state=state,
        data={"username": "me@example.com", "password": "pw"},
        options={"poll_interval": 120},
        subentries={
            "SUB1": SimpleNamespace(
                subentry_id="SUB1",
                subentry_type="device",
                title="Salon",
                unique_id="cozytouch_1001",
                data={"deviceId": 1001},
            )
        },
    )


# --- what the new entry is created with ----------------------------------


def test_the_account_its_options_and_its_subentry_ids_carry_over():
    moved = migration.import_data(old_entry())

    assert moved["title"] == "me@example.com"
    assert moved["data"] == {
        "username": "me@example.com",
        "password": "pw",
        migration.LEGACY_KEY: OLD,
    }
    assert moved["options"] == {"poll_interval": 120}
    assert moved["subentries"] == [
        {
            "subentry_id": "SUB1",
            "subentry_type": "device",
            "title": "Salon",
            "unique_id": "cozytouch_1001",
            "data": {"deviceId": 1001},
        }
    ]


@pytest.mark.parametrize(
    ("identifier", "moved"),
    [
        ((LEGACY_DOMAIN, "SUB1"), (DOMAIN, "SUB1")),
        ((LEGACY_DOMAIN, OLD), (DOMAIN, NEW)),
        (("mqtt", OLD), ("mqtt", OLD)),
    ],
)
def test_only_our_device_identifiers_move(identifier, moved):
    assert migration.moved_identifier(identifier, OLD, NEW) == moved


@pytest.mark.parametrize(
    ("state", "running"),
    [(ConfigEntryState.LOADED, True), (ConfigEntryState.NOT_LOADED, False)],
)
def test_the_old_code_counts_as_running_only_with_its_entry_loaded(state, running):
    assert migration.legacy_is_running(old_entry(state)) is running


# --- the move itself -------------------------------------------------------


class FakeEntities:
    def __init__(self, entries):
        self.entries = entries
        self.moved = []

    def async_update_entity_platform(self, entity_id, platform, **kwargs):
        self.moved.append((entity_id, platform, kwargs))


class FakeDevices:
    def __init__(self, devices):
        self.devices = devices
        self.updates = []

    def async_update_device(self, device_id, **kwargs):
        self.updates.append((device_id, kwargs))


def take_over(monkeypatch, entities, devices, data, old_exists=True):
    ent_reg = FakeEntities(entities)
    dev_reg = FakeDevices(devices)
    monkeypatch.setattr(
        migration,
        "er",
        SimpleNamespace(
            async_get=lambda hass: ent_reg,
            async_entries_for_config_entry=lambda reg, entry_id: (
                reg.entries if entry_id == OLD else []
            ),
        ),
    )
    monkeypatch.setattr(
        migration,
        "dr",
        SimpleNamespace(
            async_get=lambda hass: dev_reg,
            async_entries_for_config_entry=lambda reg, entry_id: (
                reg.devices if entry_id == OLD else []
            ),
        ),
    )
    removed, updated = [], []

    async def async_remove(entry_id):
        removed.append(entry_id)

    hass = SimpleNamespace(
        config_entries=SimpleNamespace(
            async_get_entry=lambda entry_id: object() if old_exists else None,
            async_remove=async_remove,
            async_update_entry=lambda entry, data, **kwargs: updated.append(data),
        )
    )
    entry = SimpleNamespace(entry_id=NEW, data=data)
    asyncio.run(migration.async_take_over(hass, entry))
    return ent_reg, dev_reg, removed, updated


def entity(entity_id, unique_id, subentry="SUB1"):
    return SimpleNamespace(
        entity_id=entity_id,
        domain=entity_id.split(".")[0],
        unique_id=unique_id,
        config_subentry_id=subentry,
    )


def test_entities_move_under_their_own_entity_id_and_subentry(monkeypatch):
    ent_reg, _, removed, updated = take_over(
        monkeypatch,
        [
            entity("climate.salon", "cozytouch_SUB1_climate_7"),
            entity(
                "sensor.energy_today",
                f"cozytouch_{OLD}_consumption_energy_today",
                subentry=None,
            ),
        ],
        [],
        {"username": "u", migration.LEGACY_KEY: OLD},
    )

    assert ent_reg.moved == [
        # An unchanged unique id is not passed : the registry finds it in use.
        (
            "climate.salon",
            DOMAIN,
            {"new_config_entry_id": NEW, "new_config_subentry_id": "SUB1"},
        ),
        # The consumption sensors are keyed on the entry id, which changes.
        (
            "sensor.energy_today",
            DOMAIN,
            {
                "new_config_entry_id": NEW,
                "new_config_subentry_id": None,
                "new_unique_id": f"cozytouch_{NEW}_consumption_energy_today",
            },
        ),
    ]
    assert removed == [OLD]
    assert updated == [{"username": "u"}]


def test_devices_keep_their_id_and_other_integrations_identifiers(monkeypatch):
    device = SimpleNamespace(
        id="device-1",
        identifiers={(LEGACY_DOMAIN, "SUB1"), ("mqtt", "x")},
        config_entries_subentries={OLD: {"SUB1"}},
    )
    _, dev_reg, _, _ = take_over(
        monkeypatch, [], [device], {migration.LEGACY_KEY: OLD}
    )

    assert dev_reg.updates == [
        ("device-1", {"add_config_entry_id": NEW, "add_config_subentry_id": "SUB1"}),
        (
            "device-1",
            {
                "new_identifiers": {(DOMAIN, "SUB1"), ("mqtt", "x")},
                "remove_config_entry_id": OLD,
            },
        ),
    ]


def test_after_the_bridge_it_only_clears_the_marker(monkeypatch):
    """The 2026.12 bridge moved the registries and removed its entry already."""
    ent_reg, dev_reg, removed, updated = take_over(
        monkeypatch, [], [], {"username": "u", migration.LEGACY_KEY: OLD},
        old_exists=False,
    )

    assert (ent_reg.moved, dev_reg.updates, removed) == ([], [], [])
    assert updated == [{"username": "u"}]


def test_an_entry_set_up_here_is_left_alone(monkeypatch):
    ent_reg, dev_reg, removed, updated = take_over(
        monkeypatch, [entity("climate.salon", "x")], [], {"username": "u"}
    )

    assert (ent_reg.moved, dev_reg.updates, removed, updated) == ([], [], [], [])


# --- the config flow step ------------------------------------------------


def flow_over(monkeypatch, old):
    disabled = []

    async def async_set_disabled_by(entry_id, disabler):
        disabled.append((entry_id, disabler))

    flow = config_flow.ConfigFlow()
    flow.hass = SimpleNamespace(
        config_entries=SimpleNamespace(
            async_entries=lambda domain: [old] if domain == LEGACY_DOMAIN else [],
            async_set_disabled_by=async_set_disabled_by,
        )
    )
    flow.handler = DOMAIN
    flow.context = {"source": "user"}
    flow.flow_id = "flow"

    async def async_set_unique_id(unique_id, **kwargs):
        flow.context["unique_id"] = unique_id

    monkeypatch.setattr(flow, "async_set_unique_id", async_set_unique_id)
    monkeypatch.setattr(flow, "_abort_if_unique_id_configured", lambda: None)
    return flow, disabled


def test_adding_the_integration_asks_whether_to_take_over_or_run_alongside(
    monkeypatch,
):
    flow, _ = flow_over(monkeypatch, old_entry())

    result = asyncio.run(flow.async_step_user())

    assert result["type"] == "menu"
    assert result["step_id"] == "choose"
    assert result["menu_options"] == ["take_over", "alongside"]


def test_taking_over_names_the_old_account(monkeypatch):
    flow, _ = flow_over(monkeypatch, old_entry())

    result = asyncio.run(flow.async_step_take_over())

    assert result["type"] == "form"
    assert result["step_id"] == "take_over"
    assert result["description_placeholders"] == {"title": "me@example.com"}
    assert flow.context["unique_id"] == "cozytouch_me@example.com"


def test_alongside_asks_for_an_account_and_leaves_the_old_one_running(monkeypatch):
    """gduteil/cozytouch's users try this one beside theirs."""
    flow, disabled = flow_over(monkeypatch, old_entry(ConfigEntryState.LOADED))

    result = asyncio.run(flow.async_step_alongside())

    assert result["type"] == "form"
    assert result["step_id"] == "user"
    assert disabled == []


def test_an_entry_of_another_shape_is_not_offered(monkeypatch):
    """A version this has never seen."""
    flow, _ = flow_over(monkeypatch, old_entry(version=3))

    result = asyncio.run(flow.async_step_user())

    assert result["step_id"] == "user"


# --- 1.4's entries, one per device ----------------------------------------


def device_entry(entry_id, deviceId, username="Me@example.com", **fields):
    data = {
        "deviceId": deviceId,
        "name": f"Device {deviceId}",
        "username": username,
        "password": "pw",
        "create_unknown": False,
        "dump_json": False,
        **fields.pop("data", {}),
    }
    return SimpleNamespace(
        **{
            "entry_id": entry_id,
            "domain": LEGACY_DOMAIN,
            "version": 1,
            "title": f"Title {deviceId}",
            "unique_id": f"cozytouch_{deviceId}",
            "state": ConfigEntryState.LOADED,
            "data": data,
            **fields,
        }
    )


def holding(legacy, ours=()):
    return SimpleNamespace(
        config_entries=SimpleNamespace(
            async_entries=lambda domain: list(
                legacy if domain == LEGACY_DOMAIN else ours
            )
        )
    )


def test_the_entries_of_one_account_are_taken_together():
    tank = device_entry("A", 1)
    other = device_entry("B", 2, username="else@example.com")
    room = device_entry("C", 3, username="me@example.com")

    assert migration.legacy_account(holding([tank, other, room])) == [tank, room]


def test_an_account_entry_goes_before_those_of_1_4():
    account = old_entry()

    assert migration.legacy_account(holding([device_entry("A", 1), account])) == [
        account
    ]


def test_an_account_set_up_here_is_not_offered_again():
    """Entries 1.4 left behind when its user added the account anew."""
    ours = [SimpleNamespace(unique_id="cozytouch_me@example.com")]

    assert migration.legacy_account(holding([device_entry("A", 1)], ours)) == []


def test_a_second_account_is_offered_once_the_first_is_taken():
    ours = [SimpleNamespace(unique_id="cozytouch_me@example.com")]
    other = device_entry("B", 2, username="else@example.com")

    assert migration.legacy_account(
        holding([device_entry("A", 1), other], ours)
    ) == [other]


def test_an_entry_without_its_account_is_left_out():
    bare = device_entry("A", 1)
    del bare.data["deviceId"]

    assert migration.legacy_account(holding([bare])) == []


def test_each_old_entry_becomes_a_subentry_under_its_own_id():
    moved = migration.import_device_entries(
        [
            device_entry(
                "A", 1, state=ConfigEntryState.SETUP_ERROR, data={"password": "old"}
            ),
            device_entry("B", 2, data={"create_unknown": True}),
        ]
    )

    assert moved["title"] == "Me@example.com"
    # The password of the one that connects.
    assert moved["data"] == {
        "username": "Me@example.com",
        "password": "pw",
        migration.DEVICE_ENTRIES_KEY: ["A", "B"],
    }
    assert moved["options"] == {"create_unknown": True, "dump_json": False}
    assert moved["subentries"][1] == {
        "subentry_id": "B",
        "subentry_type": "device",
        "title": "Title 2",
        "unique_id": "cozytouch_2",
        "data": {"deviceId": 2, "name": "Device 2"},
    }


def test_taking_over_1_4_stops_every_entry_of_the_account(monkeypatch):
    olds = [
        device_entry("A", 1),
        device_entry("B", 2, state=ConfigEntryState.NOT_LOADED),
        device_entry("C", 3),
    ]
    flow, disabled = flow_over(monkeypatch, None)
    flow.hass.config_entries.async_entries = holding(olds).config_entries.async_entries

    form = asyncio.run(flow.async_step_take_over())
    result = asyncio.run(flow.async_step_take_over({}))

    assert form["description_placeholders"] == {"title": "Me@example.com"}
    assert flow.context["unique_id"] == "cozytouch_me@example.com"
    assert disabled == [
        ("A", ConfigEntryDisabler.USER),
        ("C", ConfigEntryDisabler.USER),
    ]
    assert result["type"] == "create_entry"
    assert [sub["subentry_id"] for sub in result["subentries"]] == ["A", "B", "C"]


def test_a_take_over_with_nothing_left_to_take_stops(monkeypatch):
    """The account was set up in another window meanwhile."""
    flow, _ = flow_over(monkeypatch, None)
    flow.hass.config_entries.async_entries = lambda domain: []

    result = asyncio.run(flow.async_step_take_over({}))

    assert (result["type"], result["reason"]) == ("abort", "already_configured")


def test_1_4_entities_keep_their_unique_id_and_gain_a_subentry(monkeypatch):
    entities = [
        entity("select.tank_mode", f"cozytouch_{OLD}_87", subentry=None),
        entity("datetime.away", f"{OLD}_0", subentry=None),
        entity("time.slot", f"cozytouch_{OLD}_245", subentry=None),
    ]
    device = SimpleNamespace(
        id="device-1", identifiers={(LEGACY_DOMAIN, OLD), ("mqtt", "x")}
    )

    ent_reg, dev_reg, removed, updated = take_over(
        monkeypatch,
        entities,
        [device],
        {"username": "u", migration.DEVICE_ENTRIES_KEY: [OLD]},
    )

    # No time entity is built here, and the old id stays in the unique ids.
    moved = {"new_config_entry_id": NEW, "new_config_subentry_id": OLD}
    assert ent_reg.moved == [
        ("select.tank_mode", DOMAIN, moved),
        ("datetime.away", DOMAIN, moved),
    ]
    assert dev_reg.updates == [
        ("device-1", {"add_config_entry_id": NEW, "add_config_subentry_id": OLD}),
        (
            "device-1",
            {
                "new_identifiers": {(DOMAIN, OLD), ("mqtt", "x")},
                "remove_config_entry_id": OLD,
            },
        ),
    ]
    assert removed == [OLD]
    assert updated == [{"username": "u"}]


# --- running beside the old domain's code ---------------------------------


def legacy_hass(monkeypatch, installed, entries):
    async def custom_components(_hass):
        return {LEGACY_DOMAIN: object()} if installed else {}

    monkeypatch.setattr(migration, "async_get_custom_components", custom_components)
    return SimpleNamespace(
        config_entries=SimpleNamespace(
            async_entries=lambda domain: entries if domain == LEGACY_DOMAIN else []
        )
    )


@pytest.mark.parametrize(
    ("installed", "entries", "runs"),
    [
        (True, [old_entry()], True),
        (True, [old_entry(version=1)], True),
        (True, [old_entry(disabled_by=ConfigEntryDisabler.USER)], False),
        (True, [], False),
        (False, [old_entry()], False),
    ],
    ids=["enabled", "any-shape", "disabled", "no-entry", "not-installed"],
)
def test_the_old_code_runs_while_installed_with_an_enabled_entry(
    monkeypatch, installed, entries, runs
):
    hass = legacy_hass(monkeypatch, installed, entries)

    assert asyncio.run(migration.async_legacy_runs(hass)) is runs


@pytest.mark.parametrize(
    ("state", "disabled"),
    [
        (ConfigEntryState.LOADED, [(OLD, ConfigEntryDisabler.USER)]),
        (ConfigEntryState.NOT_LOADED, []),
    ],
)
def test_taking_over_creates_the_account_and_stops_old_code(
    monkeypatch, state, disabled
):
    flow, was_disabled = flow_over(monkeypatch, old_entry(state))

    result = asyncio.run(flow.async_step_take_over({}))

    assert was_disabled == disabled
    assert result["type"] == "create_entry"
    assert result["data"][migration.LEGACY_KEY] == OLD
    assert [sub["subentry_id"] for sub in result["subentries"]] == ["SUB1"]
    assert result["options"] == {"poll_interval": 120}


def test_options_are_a_plain_mapping(monkeypatch):
    """A MappingProxyType from storage is copied, not handed on."""
    old = old_entry()
    old.options = MappingProxyType({"poll_interval": 60})

    assert type(migration.import_data(old)["options"]) is dict

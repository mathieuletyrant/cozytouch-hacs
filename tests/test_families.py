"""The device families `scripts/test_ha/families.py` photographs.

Pins the manifest against what it points at : every family names a dump the
fake cloud can serve, Magellan devices or an Overkiz setup, no fixture
sits beside the manifest unlisted, and the
`family-shots` skill's table names the same families. It does not start a
Home Assistant -- the harness does, on a pull request -- so a green run here
says the set is whole, never that a page is right.
"""

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAMILIES = ROOT / "scripts" / "test_ha" / "families"
MANIFEST = json.loads((FAMILIES / "families.json").read_text())
SKILL = ROOT / ".claude" / "skills" / "family-shots" / "SKILL.md"


def test_every_family_names_a_whole_dump():
    for family in MANIFEST:
        data = json.loads((FAMILIES / family["dump"]).read_text())["data"]
        assert data["setup"]["id"], family["name"]
        # An account all on the Overkiz side lists no Magellan device, and
        # then has to bring the Overkiz setup the fake serves.
        overkiz = data.get("overkizSetup", {}).get("devices", [])
        assert data["devices"] or overkiz, family["name"]
        assert all(device["deviceURL"] for device in overkiz), family["name"]
        zones = {zone["id"] for zone in data["zones"]}
        devices = {device["deviceId"] for device in data["devices"]}
        for device in data["devices"]:
            assert device["zoneId"] in zones, (family["name"], device["name"])
            assert device["masterDeviceId"] in devices | {None}, family["name"]
            assert device["capabilities"]["values"], (family["name"], device["name"])


def test_every_family_says_what_kind_of_device_it_is():
    """The Kind column of the report : what a reader scans for first."""
    for family in MANIFEST:
        assert family.get("kind", "").strip(), family["name"]


def test_family_names_are_unique_and_plain():
    names = [family["name"] for family in MANIFEST]
    assert len(names) == len(set(names))
    assert all(re.fullmatch(r"[a-z0-9_]+", name) for name in names)


def test_no_fixture_is_left_out_of_the_manifest():
    listed = {(FAMILIES / family["dump"]).resolve() for family in MANIFEST}
    present = {p.resolve() for p in FAMILIES.glob("*.json")} - {
        (FAMILIES / "families.json").resolve()
    }
    assert present <= listed


def test_the_skill_lists_the_same_families():
    documented = set(re.findall(r"^\| `([a-z0-9_]+)` \|", SKILL.read_text(), re.M))
    assert documented == {family["name"] for family in MANIFEST}

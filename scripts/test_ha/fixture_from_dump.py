"""Turn a reporter's diagnostics dump into a fixture that can be committed.

A dump names its owner's rooms and carries their device, zone and setup ids ;
`navizone.json` was cleaned of them by hand. This does the same to any full
dump, so a family's fixture is one command away from the report that showed
the family :

    python scripts/test_ha/fixture_from_dump.py DUMP.json \
        scripts/test_ha/families/<family>.json --about "Takao M2, issue #246"

What stays is what the fake cloud serves : the setup, its zones, every
device's identity and capability values, the consumption and tariff answers.
What goes : the entry, the write logs, the Overkiz setup (addresses that are
serial numbers), and every id and name --

- device, zone and setup ids are renumbered from 1000, 2000 and 3000 ;
- zones are renamed `Pièce N`, the gateway's `Zone 1` ; a device's custom
  name becomes its model's, numbered when two would read the same ;
- the consumption series' device ids, zone ids and zone labels follow ;
- the capabilities that carry text (names, serial numbers, the Wi-Fi
  network) are replaced, a zone's name by its new one, and a unit's
  `zigbee_mac_address` (100044) by its rank.

It then reads its own output back and refuses to write it if an original id
or name is still in it. That check is the reason to use this rather than an
editor ; read the diff anyway before committing, as for any reporter's data.
"""

import argparse
import copy
import json
import pathlib
import re

# Capabilities whose value is free text : room names, serial numbers, SSID.
# The same list docs/research/corpus.md masks.
TEXT_CAPABILITIES = {"88", "94", "98", "154", "155", "219", "335"}

# A unit's hardware address, eight bytes : replaced by the device's rank.
ADDRESS_CAPABILITIES = {"100044"}

DEVICE_BASE, ZONE_BASE, SETUP_ID = 1000, 2000, 3000

# A zone type the app gives the technical zone a gateway sits in.
KEPT_ZONE_NAMES = {"Zone 1"}


def clean(dump: dict, about: str) -> tuple[dict, set[str]]:
    """The fixture, and every original string that must not survive in it."""
    data = dump["data"]
    secrets: set[str] = set()

    devices = data["devices"]
    deviceIds = {d["deviceId"]: DEVICE_BASE + i for i, d in enumerate(devices)}
    masters = {d.get("masterDeviceId") for d in devices}
    gatewayZones = {d["zoneId"] for d in devices if d["deviceId"] in masters}

    zoneIds, zoneNames, zones = {}, {}, []
    rooms = 0
    for index, zone in enumerate(data["zones"]):
        zoneIds[zone["id"]] = ZONE_BASE + index
        if zone["id"] in gatewayZones:
            name = "Zone 1"
        else:
            rooms += 1
            name = f"Pièce {rooms}"
        zoneNames[zone["name"]] = name
        zones.append({**zone, "id": ZONE_BASE + index, "name": name})
    # A device may sit in a zone the dump does not list.
    for device in devices:
        zoneIds.setdefault(device["zoneId"], ZONE_BASE + len(zoneIds))

    setup = copy.deepcopy(data["setup"])
    secrets.add(str(setup.get("id")))
    setup["id"] = SETUP_ID
    if "address" in setup:
        setup["address"] = "1 rue de Test"
    setup["name"] = "setup1"
    setup["absence"] = {}

    cleaned, taken = [], set()
    for index, device in enumerate(devices):
        custom = device.get("customName")
        if custom not in (None, device["name"], device.get("longName")):
            secrets.add(custom)
            custom = device.get("longName") or device["name"]
        if custom is not None and custom in taken:
            custom = f"{custom.strip()} {index + 1}"
        taken.add(custom)

        values = {}
        for capabilityId, value in device["capabilities"]["values"].items():
            if capabilityId in TEXT_CAPABILITIES and isinstance(value, str):
                if not re.fullmatch(r"[-\d.]*", value):
                    secrets.add(value)
                value = zoneNames.get(value, "TEST")
            if capabilityId in ADDRESS_CAPABILITIES:
                secrets.add(value)
                value = f"[0,0,0,254,255,0,0,{index}]"
            values[capabilityId] = value

        master = device.get("masterDeviceId")
        cleaned.append(
            {
                "deviceId": deviceIds[device["deviceId"]],
                "name": device["name"],
                "modelId": device["modelId"],
                "productId": device.get("productId"),
                "zoneId": zoneIds[device["zoneId"]],
                "tags": [
                    tag
                    for tag in device.get("tags") or []
                    if tag.get("label") == "iothubChildrenIds"
                ],
                "customName": custom,
                "longName": device.get("longName"),
                "modelFamily": device.get("modelFamily"),
                "productRange": device.get("productRange"),
                "masterDeviceId": deviceIds.get(master) if master else None,
                "isAvailable": device.get("isAvailable", True),
                "capabilities": {
                    "values": values,
                    "modificationDates": device["capabilities"].get(
                        "modificationDates", {}
                    ),
                },
            }
        )

    secrets.update(str(i) for i in deviceIds)
    secrets.update(str(i) for i in zoneIds)
    secrets.update(n for n in zoneNames if n not in KEPT_ZONE_NAMES)

    fixture = {
        "_about": about,
        "data": {"setup": setup, "zones": zones, "devices": cleaned},
    }
    for key in ("consumptions", "tariffs"):
        if data.get(key):
            fixture["data"][key] = renumbered(
                data[key],
                {"deviceId": deviceIds, "zoneId": zoneIds, "zoneLabel": zoneNames},
            )
    return fixture, {s for s in secrets if s and s != "None"}


def renumbered(answer: object, maps: dict[str, dict]) -> object:
    """A consumption or tariff answer with its ids and labels replaced."""
    if isinstance(answer, list):
        return [renumbered(item, maps) for item in answer]
    if not isinstance(answer, dict):
        return answer
    return {
        key: maps[key].get(value, value)
        if key in maps and not isinstance(value, (dict, list))
        else renumbered(value, maps)
        for key, value in answer.items()
    }


def leaks(text: str, secrets: set[str]) -> list[str]:
    """The originals still readable in the fixture, whole words only."""
    return [
        secret
        for secret in sorted(secrets)
        if re.search(rf"(?<![\w.]){re.escape(secret)}(?![\w.])", text)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dump", type=pathlib.Path)
    parser.add_argument("out", type=pathlib.Path)
    parser.add_argument("--about", required=True, help="what was captured, and where")
    args = parser.parse_args()

    fixture, secrets = clean(json.loads(args.dump.read_text()), args.about)
    text = json.dumps(fixture, indent=1, ensure_ascii=False) + "\n"
    # The new names and ids are allowed to collide with nothing : they are
    # ours. An original that equals one of them is no leak.
    ours = {"TEST", "setup1"} | {f"Pièce {n}" for n in range(1, 100)}
    found = leaks(text.replace(json.dumps(args.about), '""'), secrets - ours)
    if found:
        raise SystemExit(f"Still in the fixture, not written : {found}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
    print(f"{len(fixture['data']['devices'])} devices -> {args.out}")


if __name__ == "__main__":
    main()

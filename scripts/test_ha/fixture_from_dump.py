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

A PassAPC account's devices are on the Overkiz side. Its Overkiz setup comes
from the dump's own `overkizSetup` when it has one, or from the official
`overkiz` integration's diagnostics of the same account (`--overkiz FILE`) ;
either way the gateway becomes `0000-0000-0001`, addresses are numbered, and
every state that names or places the hardware reads `TEST`. The fake cloud
serves it in place of its made-up heat pump.

A raw `setupviewv2` is read too -- what the older integration's "dump a JSON
file" option writes, and what most reports on gduteil/cozytouch carry : a
list of setups, or one. It has the setup, the zones and every device, but no
consumption and no tariffs, so the fixture has none either.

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


def clean(dump: dict, about: str, overkiz: dict | None = None) -> tuple[dict, set[str]]:
    """The fixture, and every original string that must not survive in it."""
    data = dump["data"]
    secrets: set[str] = set()

    # An account whose devices are all on the Overkiz side lists none here,
    # and its dump leaves the three keys out : an empty setup stands in.
    data = {"setup": {"rateLimit": 30}, "zones": [], "devices": [], **data}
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

    # A series can name a device the setup view does not list.
    for series in (data.get("consumptions") or {}).get("answer") or []:
        if series.get("deviceId") is not None:
            deviceIds.setdefault(series["deviceId"], DEVICE_BASE + 900 + len(deviceIds))
    secrets.update(str(i) for i in deviceIds)

    fixture = {
        "_about": about,
        "data": {"setup": setup, "zones": zones, "devices": cleaned},
    }
    tariffIds: dict[int, int] = {}
    for route in (data.get("tariffs") or {}).values():
        for tariff in (route or {}).get("answer") or []:
            if tariff.get("id"):
                tariffIds.setdefault(tariff["id"], 5000 + len(tariffIds))
    secrets.update(str(i) for i in tariffIds)
    maps = {
        "consumptions": {
            "deviceId": deviceIds,
            "zoneId": zoneIds,
            "zoneLabel": zoneNames,
        },
        "tariffs": {"id": tariffIds, "setupId": {setup.get("id"): SETUP_ID}},
    }
    for key in ("consumptions", "tariffs"):
        if data.get(key):
            fixture["data"][key] = renumbered(data[key], maps[key])
    overkiz = overkiz or data.get("overkizSetup") or {}
    if overkiz.get("devices"):
        cleaned_overkiz = overkiz_setup(overkiz, secrets)
        fixture["data"]["overkizSetup"] = cleaned_overkiz
        # A model's reference is the product's, not its owner's : the same
        # text masked in a Magellan capability may stay here.
        secrets -= {
            row["value"]
            for device in cleaned_overkiz["devices"]
            for row in device["states"] + device["attributes"]
            if row["name"] in ("core:ProductModelNameState", "io:ModelState")
        }
    return fixture, {s for s in secrets if s and s != "None"}


def from_setup_view(raw: list | dict) -> dict:
    """A raw `setupviewv2` answer, in the shape of a diagnostics dump."""
    setup = raw[0] if isinstance(raw, list) else raw
    devices = [
        {
            **{k: v for k, v in device.items() if k != "capabilities"},
            "capabilities": {
                "values": {
                    str(c["capabilityId"]): c.get("value")
                    for c in device["capabilities"]
                },
                "modificationDates": {
                    str(c["capabilityId"]): c["modificationDate"]
                    for c in device["capabilities"]
                    if c.get("modificationDate") is not None
                },
            },
        }
        for device in setup["devices"]
    ]
    kept = {
        k: v for k, v in setup.items() if k not in ("devices", "zones", "gateways")
    }
    # What the app's setup carries and the older captures predate.
    kept = {"currency": "EUR", "rateLimit": 30, **kept}
    zones = setup.get("zones", [])
    return {"data": {"setup": kept, "zones": zones, "devices": devices}}


GATEWAY = "0000-0000-0001"

# The states that name or place hardware : overkiz/dump.py's list.
PRIVATE_STATE = re.compile(
    r"^core:NameState$|Serial|Address|IPv[46]|Infra|SSID|Mac|Location|Owner"
    r"|Pin|Key|Token|Password|Credential"
)


def overkiz_setup(setup: dict, secrets: set[str]) -> dict:
    """An Overkiz setup as its API gives it, without what identifies it.

    Reads both shapes : the API's own, which the official integration's
    diagnostics keep (`definition`, rows of states), and this
    integration's dump, which folds them into mappings.
    """
    addresses: dict[str, int] = {}

    def url(original: str) -> str:
        scheme, _, rest = original.partition("://")
        gateway, _, path = rest.partition("/")
        if set(gateway) - set("*-REDACTED"):
            secrets.add(gateway)
        address, hash_, part = path.partition("#")
        if scheme == "internal":
            return f"internal://{GATEWAY}/{address}{hash_}{part}"
        if address.isdigit() and len(address) > 3:
            secrets.add(address)
        number = addresses.setdefault(address, len(addresses) + 1)
        return f"{scheme}://{GATEWAY}/{number}{hash_}{part}"

    def rows(values: object) -> list[dict]:
        if isinstance(values, dict):
            values = [{"name": name, "value": value} for name, value in values.items()]
        cleaned = []
        for row in values or []:
            value = row.get("value")
            masked = isinstance(value, str) and (
                "REDACTED" in value or not value.strip(" *")
            )
            if PRIVATE_STATE.search(row["name"]) or masked:
                if (
                    isinstance(value, str)
                    and value.strip(" *")
                    and "REDACTED" not in value
                ):
                    secrets.add(value)
                value = "TEST"
            cleaned.append({"name": row["name"], "value": value})
        return cleaned

    devices = []
    for device in setup.get("devices") or []:
        definition = device.get("definition") or {
            "commands": [
                {"commandName": name, "nparams": nparams}
                for name, nparams in (device.get("commands") or {}).items()
            ],
            "states": [
                {"qualifiedName": name, **declared}
                for name, declared in (device.get("declaredStates") or {}).items()
            ],
        }
        devices.append(
            {
                "deviceURL": url(device["deviceURL"]),
                "label": device.get("widget"),
                "controllableName": device.get("controllableName"),
                "widget": device.get("widget"),
                "uiClass": device.get("uiClass"),
                "type": device.get("type"),
                "available": device.get("available", True),
                "enabled": device.get("enabled", True),
                "definition": {
                    "commands": definition.get("commands") or [],
                    "states": definition.get("states") or [],
                },
                "states": rows(device.get("states")),
                "attributes": rows(device.get("attributes")),
            }
        )
    gateways = [
        {"gatewayId": GATEWAY, "type": gateway.get("type"), "alive": True}
        for gateway in setup.get("gateways") or [{}]
    ]
    return {"gateways": gateways, "devices": devices}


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
    parser.add_argument(
        "--overkiz",
        type=pathlib.Path,
        help="the official overkiz integration's diagnostics of the same account",
    )
    args = parser.parse_args()

    official = json.loads(args.overkiz.read_text()) if args.overkiz else {}
    dump = json.loads(args.dump.read_text())
    if "data" not in dump:
        dump = from_setup_view(dump)
    fixture, secrets = clean(
        dump,
        args.about,
        official.get("data", {}).get("setup"),
    )
    text = json.dumps(fixture, indent=1, ensure_ascii=False) + "\n"
    # The new names and ids are allowed to collide with nothing : they are
    # ours. An original that equals one of them is no leak.
    ours = {"TEST", "setup1", "**REDACTED**"} | {
        f"Pièce {n}" for n in range(1, 100)
    }
    found = leaks(text.replace(json.dumps(args.about), '""'), secrets - ours)
    if found:
        raise SystemExit(f"Still in the fixture, not written : {found}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
    print(f"{len(fixture['data']['devices'])} devices -> {args.out}")


if __name__ == "__main__":
    main()

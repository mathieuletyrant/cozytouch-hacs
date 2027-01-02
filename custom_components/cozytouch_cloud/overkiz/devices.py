"""What an Overkiz device is, read off the device itself.

A device URL is `scheme://gateway/address#part` : one address is one
appliance, and its parts are the heat pump, its zones and their sensors.
See docs/decisions.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

MAIN_PART = 1
# An entity's unique id : the prefix, the device URL, a key.
ENTITY = re.compile(r"^overkiz_(.+#\d+)_")


def address(url: str) -> str:
    """The appliance a device belongs to : its URL without the part."""
    return url.partition("#")[0]


def main_url(url: str) -> str:
    """The main component of the appliance a device belongs to, as a URL."""
    return f"{address(url)}#{MAIN_PART}"


def url_of(unique_id: str) -> str:
    """The device an entity of this half reads, empty for any other id."""
    found = ENTITY.match(unique_id)
    return found.group(1) if found else ""


def part(url: str) -> int | None:
    """Which part of its appliance a device is, None when it has none."""
    number = url.partition("#")[2]
    return int(number) if number.isdigit() else None


def state(device: dict, name: str) -> Any:
    """A state's value by name, None when the device does not report it."""
    for entry in device.get("states") or []:
        if entry.get("name") == name:
            return entry.get("value")
    return None


# The server's data types whose value an event carries as text.
CASTS = {1: int, 2: float, 10: json.loads, 11: json.loads}
BOOLEAN = 6


def typed(row: dict) -> Any:
    """A state's value as the setup would carry it, from an event's text."""
    value = row.get("value")
    if not isinstance(value, str):
        return value
    if row.get("type") == BOOLEAN:
        return value == "true"
    cast = CASTS.get(row.get("type"))
    if cast is None:
        return value
    try:
        return cast(value)
    except ValueError:
        return value


def apply_events(devices: dict[str, dict], events: list[dict]) -> bool:
    """Bring the devices up to date ; True when the list itself changed.

    See docs/decisions.md.
    """
    relisted = False
    for event in events:
        name = event.get("name")
        device = devices.get(event.get("deviceURL") or "")
        if name in ("DeviceCreatedEvent", "DeviceUpdatedEvent", "DeviceRemovedEvent"):
            relisted = True
        if device is None:
            continue

        if name == "DeviceStateChangedEvent":
            rows = {row.get("name"): row for row in device.setdefault("states", [])}
            for changed in event.get("deviceStates") or []:
                row = rows.get(changed.get("name"))
                if row is None:
                    row = {"name": changed.get("name")}
                    device["states"].append(row)
                row["type"] = changed.get("type")
                row["value"] = typed(changed)
        elif name == "DeviceAvailableEvent":
            device["available"] = True
        elif name in ("DeviceUnavailableEvent", "DeviceDisabledEvent"):
            device["available"] = False
    return relisted


def attribute(device: dict, name: str) -> Any:
    """An attribute's value by name, None when the device has none."""
    for entry in device.get("attributes") or []:
        if entry.get("name") == name:
            return entry.get("value")
    return None


def declared(device: dict, name: str) -> bool:
    """Whether a device's definition lists a state, read or not."""
    return any(
        entry.get("qualifiedName") == name
        for entry in (device.get("definition") or {}).get("states") or []
    )


def declared_values(device: dict, name: str) -> list[str]:
    """The values a device says a state can take, in its order."""
    for entry in (device.get("definition") or {}).get("states") or []:
        if entry.get("qualifiedName") == name:
            return list(entry.get("values") or [])
    return []


def commands(device: dict) -> set[str]:
    """The names of the commands a device says it takes."""
    return {
        entry.get("commandName")
        for entry in (device.get("definition") or {}).get("commands") or []
    }


def option(value: str) -> str:
    """A declared value as the key a translation file can hold."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", value).lower()


def is_appliance(device: dict) -> bool:
    """Whether the app draws a tile for it : heat pump, zone, hot water."""
    return device.get("uiClass") in ("HeatingSystem", "WaterHeatingSystem")


def is_zone(device: dict) -> bool:
    """Whether a device is a zone of its appliance rather than its body."""
    # A zone control's main component carries the word too.
    return (
        device.get("uiClass") == "HeatingSystem"
        and "Zone" in (device.get("widget") or "")
        and part(device.get("deviceURL") or "") != MAIN_PART
    )


def is_hot_water(device: dict) -> bool:
    """Whether a device is the appliance's hot water tank."""
    return device.get("uiClass") == "WaterHeatingSystem"


def main_of(url: str, devices: dict[str, dict]) -> dict | None:
    """The main component of the appliance a device belongs to."""
    return devices.get(main_url(url))


def owner(url: str, devices: dict[str, dict]) -> str | None:
    """The tile a device is shown under.

    A zone's temperature sensor is the part after the zone ; every other
    sensor is the appliance's own.
    """
    device = devices.get(url)
    if device is None:
        return None
    if is_appliance(device):
        return url

    number = part(url)
    if number is None:
        return None

    base = address(url)
    if "ZoneTemperatureSensor" in (device.get("controllableName") or ""):
        zone = f"{base}#{number - 1}"
        if zone in devices and is_zone(devices[zone]):
            return zone

    main = main_url(url)
    return main if main in devices and is_appliance(devices[main]) else None


# The part that reads the room on a towel dryer ; part 5 reads 0 on both seen.
DRYER_ROOM_PART = 7


def dryer_sensor(url: str, devices: dict[str, dict]) -> dict | None:
    """The sensor reading the room a towel dryer is in, None without one."""
    return devices.get(f"{address(url)}#{DRYER_ROOM_PART}")


def zone_sensor(url: str, devices: dict[str, dict]) -> dict | None:
    """The temperature sensor of a zone, None when it has none."""
    number = part(url)
    if number is None:
        return None
    candidate = f"{address(url)}#{number + 1}"
    return devices.get(candidate) if owner(candidate, devices) == url else None

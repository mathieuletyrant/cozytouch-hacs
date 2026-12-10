"""What an Overkiz device is, read off the device itself.

A device URL is `scheme://gateway/address#part` : one address is one
appliance, and its parts are the heat pump, its zones and their sensors.
See docs/decisions.md.
"""

from __future__ import annotations

from typing import Any

MAIN_PART = 1


def address(url: str) -> str:
    """The appliance a device belongs to : its URL without the part."""
    return url.partition("#")[0]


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


def attribute(device: dict, name: str) -> Any:
    """An attribute's value by name, None when the device has none."""
    for entry in device.get("attributes") or []:
        if entry.get("name") == name:
            return entry.get("value")
    return None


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


def is_appliance(device: dict) -> bool:
    """Whether the app draws a tile for it : the heat pump and each zone."""
    return device.get("uiClass") == "HeatingSystem"


def is_zone(device: dict) -> bool:
    """Whether a device is a zone of its appliance rather than its body."""
    return is_appliance(device) and "Zone" in (device.get("widget") or "")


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

    main = f"{base}#{MAIN_PART}"
    return main if main in devices and is_appliance(devices[main]) else None


def zone_sensor(url: str, devices: dict[str, dict]) -> dict | None:
    """The temperature sensor of a zone, None when it has none."""
    number = part(url)
    if number is None:
        return None
    candidate = f"{address(url)}#{number + 1}"
    return devices.get(candidate) if owner(candidate, devices) == url else None

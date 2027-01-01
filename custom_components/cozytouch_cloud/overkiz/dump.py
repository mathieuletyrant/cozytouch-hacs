"""The Overkiz setup, cut down to what a diagnostics dump may carry.

A whitelist : what is not named here does not reach the dump. See
docs/decisions.md.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict
import re
from typing import Any

from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .client import read_setup

GATEWAY_FIELDS = (
    "type",
    "subType",
    "mode",
    "alive",
    "connectivity",
    "upToDate",
    "updateStatus",
)

DEVICE_FIELDS = (
    "controllableName",
    "widget",
    "uiClass",
    "type",
    "available",
    "enabled",
)

# States whose value names the household, its network or the hardware.
PRIVATE_STATE = re.compile(
    r"^core:NameState$|Serial|Address|IPv[46]|Infra|SSID|Mac|Location|Owner"
    r"|Pin|Key|Token|Password|Credential"
)

# The gateway's own components : its network, its name, nothing to map.
PRIVATE_SCHEME = "internal"


class Addresses:
    """Stand-ins for device addresses, the same one for the same address.

    A device URL is `scheme://gateway/address#part`. The gateway and the
    address identify the hardware ; the scheme and the part say what the
    device is and which devices are one appliance, which is what a dump is
    read for.
    """

    def __init__(self) -> None:
        """Start with no address seen."""
        self._seen: dict[str, int] = {}

    def stand_in(self, url: str) -> str:
        """The URL with its gateway redacted and its address numbered."""
        scheme, separator, rest = url.partition("://")
        if not separator:
            return REDACTED

        _, _, path = rest.partition("/")
        address, hash_, part = path.partition("#")
        number = self._seen.setdefault(address, len(self._seen) + 1)
        return f"{scheme}://{REDACTED}/{number}{hash_}{part}"


def _values(rows: list[dict], private: bool) -> dict[str, Any]:
    """States or attributes by name, the private ones redacted."""
    return {
        row["name"]: REDACTED
        if private or PRIVATE_STATE.search(row["name"])
        else row.get("value")
        for row in rows
        if "name" in row
    }


def _describe_device(device: dict, addresses: Addresses) -> dict[str, Any]:
    url = device.get("deviceURL", "")
    private = url.startswith(f"{PRIVATE_SCHEME}://")
    definition = device.get("definition") or {}

    return {
        "deviceURL": addresses.stand_in(url),
        **{field: device[field] for field in DEVICE_FIELDS if field in device},
        "commands": {
            command["commandName"]: command.get("nparams")
            for command in definition.get("commands") or []
        },
        "declaredStates": {
            state["qualifiedName"]: {
                key: state[key] for key in ("type", "values") if key in state
            }
            for state in definition.get("states") or []
        },
        "states": _values(device.get("states") or [], private),
        "attributes": _values(device.get("attributes") or [], private),
    }


def describe_setup(setup: dict, addresses: Addresses) -> dict[str, Any]:
    """The gateways and devices of a setup, without what places the account."""
    return {
        "gateways": [
            {field: gateway[field] for field in GATEWAY_FIELDS if field in gateway}
            for gateway in setup.get("gateways") or []
        ],
        "devices": [
            _describe_device(device, addresses)
            for device in setup.get("devices") or []
        ],
    }


def describe_writes(writes: Iterable[dict], addresses: Addresses) -> list[dict]:
    """The changes sent to Overkiz, each device under its stand-in."""
    return [
        written
        | {
            "commands": {
                addresses.stand_in(url): sequence
                for url, sequence in written["commands"].items()
            }
        }
        for written in writes
    ]


async def async_setup_dump(
    hass: HomeAssistant, jwt: str, addresses: Addresses
) -> dict[str, Any]:
    """Read the Overkiz setup once, for a dump.

    A session of its own, so the server's cookie never lands in the jar
    Home Assistant shares between integrations.
    """
    session = async_create_clientsession(hass, auto_cleanup=False)
    try:
        answer = asdict(await read_setup(session, jwt))
    finally:
        session.detach()

    setup = answer.pop("setup")
    return answer | (describe_setup(setup, addresses) if setup else {})

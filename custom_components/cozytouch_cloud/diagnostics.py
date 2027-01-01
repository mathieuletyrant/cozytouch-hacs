"""Diagnostics for the Atlantic Cozytouch integration.

What the API says about the account, one click away, with the account details
taken out. See docs/decisions.md.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.core import HomeAssistant

from .account.account import device_urls
from .account.entry import CozytouchConfigEntry
from .magellan.hub import describe_account
from .overkiz.dump import Addresses, async_setup_dump, describe_writes

# The catalogue's own encoding of what a value is. Numbers in the payload,
# words in the dump, because a dump is read by a person.
# The member of the catalogue's `accessType` that says a value takes a write.
ACCESS_WRITE = 4

CAPABILITY_TYPES = {
    1: "int",
    2: "float",
    3: "string",
    4: "bool",
    5: "enum",
    6: "other",
    7: "struct",
}

# Credentials, and everything that would place the account at an address.
TO_REDACT = {
    "username",
    "password",
    "address",
    "formattedAddress",
    "latitude",
    "longitude",
    "locality",
    "postalCode",
    "gatewaySerialNumber",
    "serialNumber",
    # On a consumption series ; a device URL names the gateway's serial.
    "deviceUrl",
}

# Capabilities whose value is redacted too : Home Assistant redacts by key,
# and these sit under their id. The serial numbers (94, 98, 335), the
# Wi-Fi's name (219) and the Zigbee address (100044). See docs/decisions.md.
CAPABILITIES_TO_REDACT = frozenset({94, 98, 219, 335, 100044})


def redact_capabilities(dump: dict) -> dict:
    """The dump with the values of `CAPABILITIES_TO_REDACT` taken out.

    One the device sends empty stays empty : that it is not fed is worth
    reading.
    """
    for device in dump.get("devices", []):
        values = device["capabilities"]["values"]
        for capabilityId in CAPABILITIES_TO_REDACT & values.keys():
            if values[capabilityId] is not None:
                values[capabilityId] = REDACTED
    return dump


def describe(row: dict) -> dict:
    """One catalogue row, cut down to what a reader of a dump needs.

    Atlantic's `name` is an internal identifier and its `description` is a
    line of prose; both are here, because the identifier is what a report can
    be searched for and the prose is what says what the thing is. The rest is
    only carried where the catalogue states it.
    """
    described: dict[str, Any] = {
        "name": row.get("name"),
        "description": row.get("description"),
        "type": CAPABILITY_TYPES.get(row.get("type"), row.get("type")),
        # Whether a value can be written is the first question asked about
        # an unmapped id, and guessing it wrong is how a control that writes
        # into the void gets shipped.
        "writable": bool((row.get("accessType") or 0) & ACCESS_WRITE),
    }

    for field in ("unit", "min", "max", "resolution"):
        if row.get(field) is not None:
            described[field] = row[field]

    enum = row.get("enum") or {}
    if enum.get("values"):
        # A bitmask is declared as an enum whose keys are the bit values, so
        # this is both tables at once and the id says which it is.
        described["values"] = {
            str(member["Key"]): member["Value"] for member in enum["values"]
        }

    return described


def series_urls(devices, consumptions, addresses: Addresses) -> dict[int, dict]:
    """The devices a consumption series gives a `deviceUrl`.

    The URL is the Overkiz one, with the stand-in the Overkiz setup of the
    same dump gives it. `listed` is false for a device the setup view does
    not carry at all. See docs/decisions.md.
    """
    listed = {device.get("deviceId") for device in devices}
    return {
        deviceId: {"url": addresses.stand_in(url), "listed": deviceId in listed}
        for deviceId, url in device_urls(consumptions).items()
    }


async def overkiz_setup(
    hass: HomeAssistant,
    runtime: Any,
    addresses: Addresses,
) -> dict[str, Any] | None:
    """What Atlantic's Overkiz server says of this account, or None unasked.

    See docs/decisions.md.
    """
    if runtime.overkiz is not None:
        return await runtime.overkiz.async_setup_dump(addresses)

    if not runtime.magellan.may_be_on_overkiz():
        return None

    jwt = await runtime.account.fetch_overkiz_jwt()
    if jwt is None:
        return {"error": "no token"}

    return await async_setup_dump(hass, jwt, addresses)


def _with_what_atlantic_says(dump: dict, catalogue: dict[int, dict]) -> dict:
    """Add the vendor's answer for every id this account's devices report.

    Every id they report, and not only the unmapped ones: an id named
    *wrongly* makes an entity that looks perfectly fine and reads the wrong
    thing, and nothing makes that visible unless the vendor's type, unit and
    enum sit beside ours to be compared against.

    And only the ids they report. The catalogue covers Atlantic's whole range,
    405 capabilities across boilers, heat pumps, ventilation and tanks; on the
    account this was measured with, 91 of them are reported and the other 314
    describe hardware nobody there owns. Carrying all of them would put the
    same two hundred kilobytes in every report on earth. Once, for the account,
    rather than under each device, since two rooms of one installation report
    the same ids. See docs/decisions.md.
    """
    if not catalogue:
        return dump

    reported = {
        capabilityId
        for device in dump.get("devices", [])
        for capabilityId in (device.get("capabilities") or {}).get("values", {})
    }

    return dump | {
        # An id the catalogue does not carry gets no entry, which is a reading
        # too: three ids this integration ships are absent from it.
        "atlanticSays": {
            capabilityId: describe(catalogue[capabilityId])
            for capabilityId in sorted(reported)
            if capabilityId in catalogue
        }
    }


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: CozytouchConfigEntry
) -> dict[str, Any]:
    """Return what the API reports for this account, minus the account itself.

    One dump per account, covering every device the setup view returned.
    """
    runtime = entry.runtime_data

    # One request per dump, never on the poll, and an empty answer is not an
    # error: the dump is still the dump. See docs/decisions.md.
    catalogue = await runtime.magellan.fetch_capability_catalogue()

    # Read for the dump alone, as the catalogue is. See docs/decisions.md.
    tariffs = await runtime.account.fetch_tariffs()

    # The setup first : its devices are numbered in its own order, and the
    # series below then point at them by the same numbers.
    addresses = Addresses()
    overkiz = await overkiz_setup(hass, runtime, addresses)

    return async_redact_data(
        {
            "entry": {
                "options": dict(entry.options),
                # data carries the credentials; only the non-secret keys are useful.
                "data": {
                    key: value
                    for key, value in entry.data.items()
                    if key not in ("username", "password")
                },
                "devices": {
                    subentry_id: subentry.data.get("deviceId")
                    for subentry_id, subentry in entry.subentries.items()
                },
            },
            "online": runtime.account.online,
            # Atlantic not answering, as the connectivity sensor shows it.
            # See docs/decisions.md.
            "outage": runtime.account.outage_report(),
            # Oldest first, so a report carries what the log would have said.
            # See docs/decisions.md.
            "writeRefusals": list(runtime.magellan.write_refusals),
            # Every recent write, landed or not, with Atlantic's answers.
            # See docs/decisions.md.
            "writes": list(runtime.magellan.writes),
            # As the endpoint answered, so a report shows what a meter sends
            # -- or that this setup has none. See docs/decisions.md.
            "consumptions": {
                # What 164 says ; False means the endpoint was never asked.
                "declared": runtime.magellan.consumption_declared(),
                "status": runtime.account.consumptions_status,
                "answer": runtime.account.consumptions,
            },
            "tariffs": tariffs,
            # What was sent to change them, and Atlantic's answers.
            "tariffWrites": list(runtime.account.tariff_writes),
            "overkiz": series_urls(
                runtime.magellan.devices, runtime.account.consumptions, addresses
            ),
            "overkizSetup": overkiz,
            # What was sent there and how it ended. See docs/decisions.md.
            "overkizWrites": describe_writes(
                runtime.overkiz.writes if runtime.overkiz else [], addresses
            ),
            **_with_what_atlantic_says(
                redact_capabilities(describe_account(runtime.magellan, entry)),
                catalogue,
            ),
        },
        TO_REDACT,
    )

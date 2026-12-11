"""What a config entry carries while it runs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.config_entries import ConfigEntry


@dataclass
class CozytouchRuntimeData:
    """One account, and one hub per device, keyed by the device's subentry.

    Only the account is typed : this folder imports neither protocol. See
    docs/decisions.md.
    """

    account: Any
    # A `magellan.hub.Hub` each.
    hubs: dict[str, Any]
    coordinator: Any
    # An `overkiz.coordinator.OverkizCoordinator`, None where that server has
    # nothing for the account.
    overkiz: Any = None
    # The `magellan.client.Client` : the devices the setup view lists, and
    # the writes to them.
    magellan: Any = None


type CozytouchConfigEntry = ConfigEntry[CozytouchRuntimeData]

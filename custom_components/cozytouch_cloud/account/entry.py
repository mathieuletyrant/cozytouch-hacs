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


type CozytouchConfigEntry = ConfigEntry[CozytouchRuntimeData]

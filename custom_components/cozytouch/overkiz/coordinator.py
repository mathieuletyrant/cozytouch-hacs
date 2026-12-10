"""The Overkiz side of an account : one read of its devices on a beat.

Read-only. See docs/decisions.md.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import Connection, Refused, Unreachable
from .devices import is_appliance

_LOGGER = logging.getLogger(__name__)

POLL_INTERVAL = timedelta(seconds=60)


class OverkizCoordinator(DataUpdateCoordinator[dict[str, dict]]):
    """Every Overkiz device of the account, by its URL."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        domain: str,
        fetch_jwt: Callable[[], Awaitable[str | None]],
    ) -> None:
        """Open nothing yet : the first refresh is what logs in."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name="Cozytouch_overkiz_" + config_entry.entry_id,
            update_interval=POLL_INTERVAL,
        )
        self.domain = domain
        # A session of its own : the login's cookie must not sit in the jar
        # every integration shares.
        self._session = async_create_clientsession(hass)
        self._connection = Connection(self._session, fetch_jwt)

    async def _async_update_data(self) -> dict[str, dict]:
        try:
            devices = await self._connection.devices()
        except Refused as err:
            # Asked once and not again : see docs/decisions.md.
            self.update_interval = None
            raise UpdateFailed(f"Overkiz refused the session: {err}") from err
        except Unreachable as err:
            raise UpdateFailed(f"Overkiz did not answer: {err}") from err

        return {
            device["deviceURL"]: device
            for device in devices
            if isinstance(device, dict) and device.get("deviceURL")
        }

    def shows_devices(self) -> bool:
        """Whether the last read holds something a tile is drawn for."""
        return any(is_appliance(device) for device in (self.data or {}).values())

    async def async_close(self) -> None:
        """Log out and let the session go."""
        await self._connection.close()
        self._session.detach()

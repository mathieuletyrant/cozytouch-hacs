"""The Overkiz side of an account : its devices read on a beat, and written.

See docs/decisions.md.
"""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import asdict
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .client import Connection, Failed, Refused, Unreachable
from .devices import apply_events, is_appliance
from .dump import Addresses, describe_setup
from .writes import REFRESH_DELAY

_LOGGER = logging.getLogger(__name__)

# The beat on the event feed where the entry names none, and the longest one
# a listener is trusted to outlive : see docs/decisions.md.
POLL_INTERVAL = timedelta(seconds=30)
LONGEST_BEAT = timedelta(minutes=5)
# How often everything is read again whatever the events said.
FULL_READ_EVERY = timedelta(hours=24)
# When the events are asked for again after a change, in seconds.
AFTER_A_CHANGE = (3, 10)
# How long a refused session is left alone : see docs/decisions.md.
REFUSED_INTERVAL = timedelta(hours=1)

# The app's own : see docs/decisions.md.
EXECUTION_POLL = 2
EXECUTION_POLLS = 60

LABEL = "Home Assistant"

# How many changes the dump carries. See docs/decisions.md.
WRITES_KEPT = 30

Commands = dict[str, list[tuple[str, list]]]


def beat_of(interval: timedelta) -> timedelta:
    """An entry's refresh interval, as the event feed can follow it."""
    return min(interval, LONGEST_BEAT)


class OverkizCoordinator(DataUpdateCoordinator[dict[str, dict]]):
    """Every Overkiz device of the account, by its URL."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        domain: str,
        fetch_jwt: Callable[[], Awaitable[str | None]],
        beat: timedelta = POLL_INTERVAL,
    ) -> None:
        """Open nothing yet : the first refresh is what logs in.

        `beat` is the entry's own refresh interval.
        """
        self._beat = beat_of(beat)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name="Cozytouch_overkiz_" + config_entry.entry_id,
            update_interval=self._beat,
        )
        self.domain = domain
        # A session of its own : the login's cookie must not sit in the jar
        # every integration shares.
        self._session = async_create_clientsession(hass)
        self._connection = Connection(self._session, fetch_jwt)
        self._writing = asyncio.Lock()
        # Hours an override started here lasts, by zone : see number.py.
        self.override_hours: dict[str, int] = {}
        # Absence dates picked here and not sent yet, by appliance.
        self.absence_dates: dict[str, dict[str, datetime]] = {}
        # The last changes sent, newest last, for the dump.
        self.writes: deque[dict] = deque(maxlen=WRITES_KEPT)
        # The last reads that failed, newest last, for the dump.
        self.failures: deque[dict] = deque(maxlen=WRITES_KEPT)

    async def _async_update_data(self) -> dict[str, dict]:
        try:
            data = await self._read()
        except Refused as err:
            self.update_interval = REFUSED_INTERVAL
            self._note(f"refused: {err}")
            raise UpdateFailed(f"Overkiz refused the session: {err}") from err
        except Unreachable as err:
            self._note(f"unreachable: {err}")
            raise UpdateFailed(f"Overkiz did not answer: {err}") from err

        self.update_interval = getattr(self, "_beat", POLL_INTERVAL)
        return data

    def _note(self, failure: str) -> None:
        failures = getattr(self, "failures", None)
        if failures is not None:
            failures.append(
                {"at": dt_util.utcnow().isoformat(timespec="seconds"), "error": failure}
            )

    async def _read(self) -> dict[str, dict]:
        """Everything once a session, then only what the server says changed.

        See docs/decisions.md.
        """
        link = self._connection
        held = getattr(self, "data", None)
        read_at = getattr(self, "_read_at", None)
        session = getattr(self, "_session_read", None)
        due = read_at is None or dt_util.utcnow() - read_at >= FULL_READ_EVERY

        if held and not due and session == link.sessions:
            relisted = apply_events(held, await link.events())
            if not relisted and session == link.sessions:
                return held

        devices = await link.devices()
        # Before the next poll, so nothing between the read and it is lost.
        await link.events()
        self._read_at = dt_util.utcnow()
        self._session_read = link.sessions
        return {
            device["deviceURL"]: device
            for device in devices
            if isinstance(device, dict) and device.get("deviceURL")
        }

    async def _apply(self, commands: Commands, told: bool = True) -> bool:
        """Send one execution and wait for it ; `told` raises its failure.

        False when it was still running at the end of the wait.
        """
        actions = [
            {
                "deviceURL": url,
                "commands": [
                    {"name": name, "parameters": parameters}
                    for name, parameters in sequence
                ],
            }
            for url, sequence in commands.items()
            if sequence
        ]
        if not actions:
            return True

        exec_id = await self._connection.execute(LABEL, actions)
        for _ in range(EXECUTION_POLLS):
            if not await self._connection.running(exec_id):
                break
            await asyncio.sleep(EXECUTION_POLL)
        else:
            return False

        if told and (failure := await self._connection.failure(exec_id)):
            raise Failed(failure)
        return True

    async def async_execute(
        self,
        commands: Commands,
        refreshes: Commands | None = None,
        delay: float = REFRESH_DELAY,
    ) -> None:
        """Send commands, wait for them, ask the devices again and read.

        One change at a time, so a refresh is never sent ahead of the
        change it follows.
        """
        async with self._writing:
            written = {
                "at": dt_util.utcnow().isoformat(timespec="seconds"),
                "commands": {
                    url: [[name, parameters] for name, parameters in sequence]
                    for url, sequence in commands.items()
                },
                "result": "sent",
            }
            self.writes.append(written)
            try:
                ended = await self._apply(commands)
                written["result"] = "done" if ended else "still running"
                if refreshes:
                    await asyncio.sleep(delay)
                    await self._apply(refreshes, told=False)
            except Failed as err:
                written["result"] = f"failed: {err}"
                await self.async_refresh()
                raise HomeAssistantError(
                    f"Overkiz did not carry out the command: {err}"
                ) from err
            except (Refused, Unreachable) as err:
                if written["result"] == "sent":
                    written["result"] = f"{type(err).__name__.lower()}: {err}"
                raise HomeAssistantError(f"Overkiz did not answer: {err}") from err

        await self.async_refresh()
        self._read_again_later()

    def _read_again_later(self) -> None:
        """Ask for the events again once the device has had time to report."""

        async def read(_now: datetime) -> None:
            await self.async_request_refresh()

        for seconds in AFTER_A_CHANGE:
            self.config_entry.async_on_unload(
                async_call_later(self.hass, seconds, read)
            )

    async def async_setup_dump(self, addresses: Addresses) -> dict[str, Any]:
        """The setup for a dump, read in this session, and how the beat goes.

        See docs/decisions.md.
        """
        answer = asdict(await self._connection.setup())
        setup = answer.pop("setup")
        failure = self.last_exception
        return (
            answer
            | {
                "session": "shared",
                "poll": {
                    "ok": self.last_update_success,
                    "error": str(failure) if failure else None,
                    "every": self.update_interval.total_seconds()
                    if self.update_interval
                    else None,
                    "failures": list(getattr(self, "failures", [])),
                },
            }
            | (describe_setup(setup, addresses) if setup else {})
        )

    def shows_devices(self) -> bool:
        """Whether the last read holds something a tile is drawn for."""
        return any(is_appliance(device) for device in (self.data or {}).values())

    async def async_close(self) -> None:
        """Log out and let the session go."""
        await self._connection.close()
        self._session.detach()

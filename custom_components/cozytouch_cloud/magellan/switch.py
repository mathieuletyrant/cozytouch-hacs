"""The switches of the Magellan devices, the absence's among them."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.core import callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from ..account.entry import CozytouchConfigEntry
from .entity import CapabilityEntity
from .hub import Hub, add_capability_entities, away_window_is_valid
from .infos import CapabilityInfos, CapabilityType

# What an absence nobody dated lasts, and how soon it starts.
DEFAULT_ABSENCE = timedelta(days=2).total_seconds()
SOON = timedelta(minutes=1).total_seconds()


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a switch per capability that goes on and off."""
    add_capability_entities(
        config_entry,
        async_add_entities,
        {
            CapabilityType.SWITCH: CozytouchSwitch,
            CapabilityType.AWAY_MODE_SWITCH: CozytouchAwayModeSwitch,
        },
    )


class CozytouchSwitch(CapabilityEntity, SwitchEntity):
    """A capability written with one value for on and another for off."""

    _id_kind = "switch_"
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(
        self, coordinator: Hub, capability: CapabilityInfos, subentry_id: str
    ) -> None:
        """Take the two values from the row, 1 and 0 where it names none."""
        super().__init__(coordinator, capability, subentry_id)
        self._on = capability.get("value_on", "1")
        self._off = capability.get("value_off", "0")

    @property
    def is_on(self) -> bool | None:
        """Unknown while the cloud sends no value (#252)."""
        reported = self._reported()
        return None if reported is None else reported == self._on

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Write the row's on."""
        await self.coordinator.write([(self._capability.capabilityId, self._on)])

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Write the row's off."""
        await self.coordinator.write([(self._capability.capabilityId, self._off)])


class CozytouchAwayModeSwitch(CozytouchSwitch):
    """The absence, on for one under way as for one still to start.

    The cloud takes a moment to report what was asked, so the switch shows
    the request until the first update after it went through.
    """

    _asked: bool | None = None
    _sending = False

    @property
    def is_on(self) -> bool:
        """What was just asked for, otherwise what the device reports."""
        if self._asked is not None:
            return self._asked
        return self._reported() not in (None, self._off)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Show the request once more, then go back to the device."""
        super()._handle_coordinator_update()
        if not self._sending:
            self._asked = None

    async def _ask(self, on: bool, start: int | None, end: int | None) -> None:
        self._asked = on
        self._sending = True
        try:
            await self.coordinator.set_away_mode(start, end)
        except BaseException:
            # Refused : the next read is the device's, not this guess.
            self._asked = None
            raise
        finally:
            self._sending = False

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Send the window the pickers hold, completed where it is not one.

        A start missing or past becomes the next minute, an end missing or
        before the start two days later.
        """
        start, end = self.coordinator.away_window
        start = max(start or 0, dt_util.utcnow().timestamp() + SOON)
        if not away_window_is_valid(start, end):
            end = start + DEFAULT_ABSENCE
        await self._ask(True, int(start), int(end))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Clear the window, which ends the absence."""
        await self._ask(False, None, None)

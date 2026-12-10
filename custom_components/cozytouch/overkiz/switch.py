"""A zone's override, to see one running and to end it."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity

from . import writes
from .coordinator import OverkizCoordinator
from .devices import MAIN_PART, address, commands, is_zone, state
from .entity import OverkizEntity

COMMAND = "setDerogationOnOffState"


class OverkizDerogation(OverkizEntity, SwitchEntity):
    """The temporary setpoint a zone holds in place of its program's."""

    _attr_translation_key = "overkiz_derogation"

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """The zone's own, under its tile."""
        super().__init__(coordinator, url, url, writes.DEROGATION)

    @property
    def is_on(self) -> bool | None:
        """Whether an override is running."""
        device = self.device
        return state(device, writes.DEROGATION) == "on" if device else None

    async def _write(self, value: str) -> None:
        device = self.device
        main = self.coordinator.data.get(f"{address(self._url)}#{MAIN_PART}")
        refreshes = writes.zone_refreshes(device, main) if device else []
        await self.coordinator.async_execute(
            {self._url: [(COMMAND, [value])]}, {self._url: refreshes}
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start one at the override setpoint the zone already holds."""
        await self._write("on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        """End it ; the zone goes back to its mode's setpoint."""
        await self._write("off")


def build_switches(coordinator: OverkizCoordinator) -> list[OverkizDerogation]:
    """One switch per zone that takes the command."""
    return [
        OverkizDerogation(coordinator, url)
        for url, device in coordinator.data.items()
        if is_zone(device)
        and COMMAND in commands(device)
        and state(device, writes.DEROGATION) is not None
    ]

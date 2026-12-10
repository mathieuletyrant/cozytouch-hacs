"""The heat pump's mode, as the app's choice of stopped, heating or cooling."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity

from . import writes
from .coordinator import OverkizCoordinator
from .devices import address, commands, declared_values, is_zone, state
from .entity import OverkizEntity

COMMAND = "setPassAPCOperatingMode"


def has_operating_mode(device: dict) -> bool:
    """Whether a device's operating mode is one to choose rather than read."""
    return COMMAND in commands(device) and state(
        device, writes.OPERATING_MODE
    ) is not None


class OverkizOperatingMode(OverkizEntity, SelectEntity):
    """What the whole system does ; every zone follows."""

    _attr_translation_key = "overkiz_operating_mode"

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """The heat pump's own, under its tile."""
        super().__init__(coordinator, url, url, writes.OPERATING_MODE)

    @property
    def current_option(self) -> str | None:
        """The mode as the device reports it."""
        device = self.device
        return state(device, writes.OPERATING_MODE) if device else None

    @property
    def options(self) -> list[str]:
        """What the app offers of what the device declares, and the current."""
        device = self.device
        if device is None:
            return []

        declared = declared_values(device, writes.OPERATING_MODE)
        options = [
            mode
            for mode in writes.OFFERED_OPERATING_MODES
            if not declared or mode in declared
        ]
        current = self.current_option
        if current and current not in options:
            options.append(current)
        return options

    async def async_select_option(self, option: str) -> None:
        """Change the mode, then ask every zone what it now does."""
        device = self.device
        after = {**device, "states": [{"name": writes.OPERATING_MODE, "value": option}]}
        refreshes = {
            url: writes.zone_refreshes(zone, after)
            for url, zone in self.coordinator.data.items()
            if is_zone(zone) and address(url) == address(self._url)
        }
        await self.coordinator.async_execute(
            {self._url: [(COMMAND, [option])]}, refreshes
        )


def build_selects(coordinator: OverkizCoordinator) -> list[OverkizOperatingMode]:
    """One select per heat pump that takes the command."""
    return [
        OverkizOperatingMode(coordinator, url)
        for url, device in coordinator.data.items()
        if has_operating_mode(device)
    ]

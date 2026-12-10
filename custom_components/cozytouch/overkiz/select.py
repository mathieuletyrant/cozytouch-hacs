"""The choices : the heat pump's mode, and a boiler's hot water mode."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription

from . import writes
from .coordinator import OverkizCoordinator
from .devices import (
    address,
    commands,
    declared_values,
    is_hot_water,
    is_zone,
    main_of,
    option,
    state,
)
from .entity import OverkizEntity

DHW_MODE = "io:PassAPCDHWModeState"
PRODUCT_TYPE = "io:PassAPCProductTypeState"


def _on_a_heat_pump(device: dict, main: dict | None) -> bool:
    return not is_zone(device) and not is_hot_water(device)


def _on_a_boilers_tank(device: dict, main: dict | None) -> bool:
    return is_hot_water(device) and bool(main) and state(main, PRODUCT_TYPE) == "boiler"


@dataclass(frozen=True, kw_only=True)
class OverkizSelectDescription(SelectEntityDescription):
    """A state with values to choose from, and the command that writes it."""

    command: str
    # What the app offers ; a value outside it shows only while current.
    offered: tuple[str, ...]
    applies: Callable[[dict, dict | None], bool]


SELECTS = (
    OverkizSelectDescription(
        key=writes.OPERATING_MODE,
        command="setPassAPCOperatingMode",
        translation_key="overkiz_operating_mode",
        offered=writes.OFFERED_OPERATING_MODES,
        applies=_on_a_heat_pump,
    ),
    OverkizSelectDescription(
        key=DHW_MODE,
        command="setPassAPCDHWMode",
        translation_key="overkiz_dhw_mode",
        offered=("comfort", "eco", "internalScheduling"),
        applies=_on_a_boilers_tank,
    ),
)


def select_for(
    device: dict, main: dict | None, key: str
) -> OverkizSelectDescription | None:
    """The select a state makes on a device that takes its command."""
    for description in SELECTS:
        if (
            description.key == key
            and description.command in commands(device)
            and state(device, key) is not None
            and description.applies(device, main)
        ):
            return description
    return None


class OverkizSelect(OverkizEntity, SelectEntity):
    """One choice of one device."""

    entity_description: OverkizSelectDescription

    def __init__(
        self,
        coordinator: OverkizCoordinator,
        url: str,
        description: OverkizSelectDescription,
    ) -> None:
        """Under the tile of the device that holds the state."""
        super().__init__(coordinator, url, url, description.key)
        self.entity_description = description

    def _zones(self) -> dict[str, dict]:
        return {
            url: zone
            for url, zone in self.coordinator.data.items()
            if is_zone(zone) and address(url) == address(self._url)
        }

    def _values(self) -> list[str]:
        device = self.device
        if device is None:
            return []

        description = self.entity_description
        declared = declared_values(device, description.key)
        values = [
            value
            for value in description.offered
            if not declared or value in declared
        ]
        if description.key == writes.OPERATING_MODE and not (
            writes.cooling_is_possible(list(self._zones().values()))
        ):
            values = [value for value in values if value != "cooling"]

        current = state(device, description.key)
        if current and current not in values:
            values.append(current)
        return values

    @property
    def current_option(self) -> str | None:
        """The value as the device reports it."""
        device = self.device
        value = state(device, self.entity_description.key) if device else None
        return option(value) if isinstance(value, str) else None

    @property
    def options(self) -> list[str]:
        """What the app offers of what the device declares, and the current."""
        return [option(value) for value in self._values()]

    async def async_select_option(self, option_chosen: str) -> None:
        """Write the value, then ask what follows it to read itself again."""
        value = next(
            (value for value in self._values() if option(value) == option_chosen),
            option_chosen,
        )
        description = self.entity_description
        device = self.device

        if description.key == writes.OPERATING_MODE:
            after = {"states": [{"name": writes.OPERATING_MODE, "value": value}]}
            refreshes = {
                url: writes.zone_refreshes(zone, after)
                for url, zone in self._zones().items()
            }
        else:
            main = main_of(self._url, self.coordinator.data)
            refreshes = {self._url: writes.refreshes(device, main) if device else []}

        await self.coordinator.async_execute(
            {self._url: [(description.command, [value])]}, refreshes
        )


def build_selects(coordinator: OverkizCoordinator) -> list[OverkizSelect]:
    """One select per choice a device takes the command for."""
    devices = coordinator.data
    return [
        OverkizSelect(coordinator, url, description)
        for url, device in devices.items()
        for description in SELECTS
        if select_for(device, main_of(url, devices), description.key) is description
    ]

"""The choices : the heat pump's mode, a boiler's hot water mode, a program."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.exceptions import HomeAssistantError

from . import program, writes
from .commands import Command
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


def _on_a_heater(device: dict, main: dict | None) -> bool:
    return writes.is_heater(device)


def _on_a_boilers_tank(device: dict, main: dict | None) -> bool:
    return is_hot_water(device) and bool(main) and state(main, PRODUCT_TYPE) == "boiler"


@dataclass(frozen=True, kw_only=True)
class OverkizSelectDescription(SelectEntityDescription):
    """A state with values to choose from, and the command that writes it."""

    command: Command
    # What the app offers ; a value outside it shows only while current.
    offered: tuple[str, ...]
    applies: Callable[[dict, dict | None], bool]


SELECTS = (
    OverkizSelectDescription(
        key=writes.OPERATING_MODE,
        command=Command.SET_PASS_APC_OPERATING_MODE,
        translation_key="overkiz_operating_mode",
        offered=writes.OFFERED_OPERATING_MODES,
        applies=_on_a_heat_pump,
    ),
    OverkizSelectDescription(
        key=DHW_MODE,
        command=Command.SET_PASS_APC_DHW_MODE,
        translation_key="overkiz_dhw_mode",
        offered=("comfort", "eco", "internalScheduling"),
        applies=_on_a_boilers_tank,
    ),
    OverkizSelectDescription(
        key=writes.HEATER_MODE,
        command=Command.SET_DHW_MODE,
        translation_key="overkiz_heater_mode",
        offered=writes.HEATER_MODES,
        applies=_on_a_heater,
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
        heat_pump = description.key == writes.OPERATING_MODE
        offered = (
            writes.offered_operating_modes(device) if heat_pump else description.offered
        )
        values = [
            value
            for value in offered
            if not declared or value in declared or value == writes.AUTO
        ]
        if heat_pump and not (
            writes.cooling_is_possible(list(self._zones().values()))
        ):
            values = [value for value in values if value != "cooling"]

        current = self._current()
        if current and current not in values:
            values.append(current)
        return values

    def _current(self) -> str | None:
        device = self.device
        if device is None:
            return None
        if self.entity_description.key == writes.OPERATING_MODE:
            return writes.operating_mode(device)
        return state(device, self.entity_description.key)

    @property
    def current_option(self) -> str | None:
        """The value as the device reports it."""
        value = self._current()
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

        if description.key == writes.OPERATING_MODE and device:
            sequence = writes.set_operating_mode(device, value)
            if writes.is_zone_control(device):
                refreshes = {self._url: writes.zones_refreshes(device, value)}
            else:
                after = {"states": [{"name": writes.OPERATING_MODE, "value": value}]}
                refreshes = {
                    url: writes.zone_refreshes(zone, after)
                    for url, zone in self._zones().items()
                }
            await self.coordinator.async_execute(
                {self._url: sequence}, refreshes, writes.refresh_delay(device)
            )
            return

        sequence: list[writes.Step] = [(description.command, [value])]
        if description.key == writes.HEATER_MODE and device:
            try:
                sequence = writes.heater_set_mode(device, value)
            except writes.NotPossible as err:
                raise HomeAssistantError(f"Not possible: {err}") from err
        await self.coordinator.async_execute(
            {self._url: sequence}, {self._url: self._refreshes()}
        )


class OverkizActiveProgram(OverkizEntity, SelectEntity):
    """Which of the heat pump's programs a zone follows on a side.

    The app never changes it : see docs/decisions.md.
    """

    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: OverkizCoordinator, url: str, side: str) -> None:
        """Under the zone's tile, one per side."""
        self._state = f"core:Active{program.SIDES[side]}TimeProgramState"
        self._command = Command(f"setActive{program.SIDES[side]}TimeProgram")
        super().__init__(coordinator, url, url, self._state)
        self._attr_translation_key = f"overkiz_active_{side}_program"

    @property
    def current_option(self) -> str | None:
        """The program's number."""
        device = self.device
        value = state(device, self._state) if device else None
        return str(value) if value is not None else None

    @property
    def options(self) -> list[str]:
        """The programs the heat pump holds."""
        main = main_of(self._url, self.coordinator.data)
        return program.held(main) if main else []

    async def async_select_option(self, option_chosen: str) -> None:
        """Name another program for the zone to follow."""
        await self.coordinator.async_execute(
            {self._url: [(self._command, [option_chosen])]}
        )


def active_program_sides(zone: dict, main: dict | None) -> list[str]:
    """The sides a zone can be given another program on."""
    if main is None or len(program.held(main)) < 2:
        return []
    return [
        side
        for side, name in program.SIDES.items()
        if Command(f"setActive{name}TimeProgram") in commands(zone)
        and state(zone, f"core:Active{name}TimeProgramState") is not None
        and not (side == "cooling" and program.is_common(main))
    ]


def build_selects(coordinator: OverkizCoordinator) -> list[SelectEntity]:
    """One select per choice a device takes the command for."""
    devices = coordinator.data
    return [
        OverkizSelect(coordinator, url, description)
        for url, device in devices.items()
        for description in SELECTS
        if select_for(device, main_of(url, devices), description.key) is description
    ] + [
        OverkizActiveProgram(coordinator, url, side)
        for url, device in devices.items()
        if is_zone(device)
        for side in active_program_sides(device, main_of(url, devices))
    ]

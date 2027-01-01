"""What is on or off : an override, the hot water, its boost, an absence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.exceptions import HomeAssistantError

from . import absence, writes
from .commands import Command
from .coordinator import OverkizCoordinator
from .devices import commands, state
from .entity import OverkizEntity


@dataclass(frozen=True, kw_only=True)
class OverkizSwitchDescription(SwitchEntityDescription):
    """An on/off state, and the command that writes it."""

    command: Command


SWITCHES = (
    OverkizSwitchDescription(
        key=writes.DEROGATION,
        command=Command.SET_DEROGATION_ON_OFF_STATE,
        translation_key="overkiz_derogation",
    ),
    OverkizSwitchDescription(
        key="core:DHWOnOffState",
        command=Command.SET_DHW_ON_OFF_STATE,
        translation_key="overkiz_dhw",
    ),
    OverkizSwitchDescription(
        key="core:BoostOnOffState",
        command=Command.SET_BOOST_ON_OFF_STATE,
        translation_key="overkiz_boost",
    ),
)


def switch_for(device: dict, key: str) -> OverkizSwitchDescription | None:
    """The switch a state makes on a device that takes its command."""
    for description in SWITCHES:
        if (
            description.key == key
            and description.command in commands(device)
            and state(device, key) is not None
        ):
            return description
    return None


class OverkizSwitch(OverkizEntity, SwitchEntity):
    """One on/off state of one device."""

    entity_description: OverkizSwitchDescription

    def __init__(
        self,
        coordinator: OverkizCoordinator,
        url: str,
        description: OverkizSwitchDescription,
    ) -> None:
        """Under the tile of the device that holds the state."""
        super().__init__(coordinator, url, url, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Whether the device says on."""
        device = self.device
        return state(device, self.entity_description.key) == "on" if device else None

    async def _write(self, value: str) -> None:
        await self.coordinator.async_execute(
            {self._url: [(self.entity_description.command, [value])]},
            {self._url: self._refreshes()},
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Write on."""
        await self._write("on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Write off."""
        await self._write("off")


class OverkizAbsenceSwitch(OverkizEntity, SwitchEntity):
    """An appliance's absence, between the two dates beside it."""

    _attr_translation_key = "overkiz_absence"

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """Under the appliance's own tile."""
        super().__init__(coordinator, url, url, "absence")

    @property
    def is_on(self) -> bool | None:
        """Whether an absence runs or is still to come."""
        device = self.device
        return absence.is_away(device) if device else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Send the absence the two dates describe."""
        await absence.async_start(self.coordinator, self._url)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """End the absence."""
        await absence.async_cancel(self.coordinator, self._url)


class OverkizHeaterBoost(OverkizEntity, SwitchEntity):
    """A water heater's boost, for the days the number beside it holds."""

    _attr_translation_key = "overkiz_boost"

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """Under the water heater's own tile."""
        super().__init__(coordinator, url, url, "boost")

    @property
    def is_on(self) -> bool | None:
        """Whether the heater says it is boosted."""
        device = self.device
        return writes.heater_is_boosted(device) if device else None

    async def _write(self, on: bool) -> None:
        device = self.device or {}
        try:
            sequence = writes.heater_boost(
                device, on, self.coordinator.boost_days.get(self._url)
            )
        except writes.NotPossible as err:
            raise HomeAssistantError(f"Not possible: {err}") from err
        await self.coordinator.async_execute(
            {self._url: sequence}, {self._url: self._refreshes()}
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start the boost."""
        await self._write(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """End the boost."""
        await self._write(False)


def build_switches(
    coordinator: OverkizCoordinator,
) -> list[SwitchEntity]:
    """One switch per on/off state a device takes the command for."""
    return [
        OverkizSwitch(coordinator, url, description)
        for url, device in coordinator.data.items()
        for description in SWITCHES
        if switch_for(device, description.key) is description
    ] + [
        OverkizAbsenceSwitch(coordinator, url)
        for url, device in coordinator.data.items()
        if absence.is_dated_here(device)
    ] + [
        OverkizHeaterBoost(coordinator, url)
        for url, device in coordinator.data.items()
        if writes.heater_takes_boost(device)
    ]

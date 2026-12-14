"""A hot water tank as one entity : off, its mode, its boost, its setpoint.

The switches, the mode and the two setpoints stay beside it ; this is the
card Home Assistant draws for a tank. See docs/decisions.md.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.water_heater import (
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
)
from homeassistant.const import ATTR_TEMPERATURE, STATE_OFF, STATE_ON, UnitOfTemperature
from homeassistant.exceptions import HomeAssistantError

from . import writes
from .commands import Command
from .coordinator import OverkizCoordinator
from .devices import commands, is_hot_water, main_url, option, state
from .entity import OverkizEntity
from .select import DHW_MODE, select_for

ON_OFF = "core:DHWOnOffState"
BOOST = "core:BoostOnOffState"
PROFILE = "io:PassAPCDHWProfileState"
TARGET = "core:TargetDHWTemperatureState"
COMFORT = "core:ComfortTargetDHWTemperatureState"
ECO = "core:EcoTargetDHWTemperatureState"

WATER = "core:TemperatureState"

BOOSTED = "boost"
# The bounds are ours : see docs/decisions.md.
LOWEST, HIGHEST = 30, 65

# see docs/decisions.md
NATIVE_TEMPERATURES = hasattr(WaterHeaterEntity, "native_temperature_unit")


class OverkizWaterHeater(OverkizEntity, WaterHeaterEntity):
    """One tank, under its own tile."""

    _attr_translation_key = "overkiz_hot_water"
    _attr_min_temp = LOWEST
    _attr_max_temp = HIGHEST
    _attr_target_temperature_step = 1

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """Bind to the tank."""
        super().__init__(coordinator, url, url, "water_heater")

    def _takes(self, command: str) -> bool:
        device = self.device
        return bool(device) and command in commands(device)

    def _modes(self) -> list[str]:
        """The modes the tank's select offers, none where it has no select."""
        device = self.device
        if device is None:
            return []
        main = self.coordinator.data.get(main_url(self._url))
        description = select_for(device, main, DHW_MODE)
        return list(description.offered) if description else []

    @property
    def supported_features(self) -> WaterHeaterEntityFeature:
        """What this tank takes a command for."""
        features = WaterHeaterEntityFeature.OPERATION_MODE
        if self._takes(Command.SET_DHW_ON_OFF_STATE):
            features |= WaterHeaterEntityFeature.ON_OFF
        if self._takes(Command.SET_COMFORT_TARGET_DHW_TEMPERATURE):
            features |= WaterHeaterEntityFeature.TARGET_TEMPERATURE
        return features

    @property
    def operation_list(self) -> list[str]:
        """Off, then the modes or plain on, then the boost."""
        offered = [option(mode) for mode in self._modes()] or [STATE_ON]
        if self._takes(Command.SET_DHW_ON_OFF_STATE):
            offered.insert(0, STATE_OFF)
        if self._takes(Command.SET_BOOST_ON_OFF_STATE):
            offered.append(BOOSTED)
        return offered

    @property
    def current_operation(self) -> str | None:
        """Off before anything else, the boost before the mode."""
        device = self.device
        if device is None:
            return None
        if state(device, ON_OFF) == "off":
            return STATE_OFF
        if state(device, BOOST) == "on":
            return BOOSTED
        mode = state(device, DHW_MODE)
        if self._modes() and isinstance(mode, str):
            return option(mode)
        return STATE_ON

    @property
    def _target(self) -> float | None:
        device = self.device
        if device is None:
            return None
        target = state(device, TARGET)
        return target if target is not None else state(device, COMFORT)

    if NATIVE_TEMPERATURES:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def native_target_temperature(self) -> float | None:
            """What the tank heats to now, as it reports it."""
            return self._target

    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def target_temperature(self) -> float | None:
            """What the tank heats to now, as it reports it."""
            return self._target

    def _setpoint(self) -> tuple[str, str]:
        """The setpoint in use, and the command that writes it."""
        device = self.device or {}
        mode = state(device, DHW_MODE)
        in_eco = mode == "eco" or (
            mode == "internalScheduling" and state(device, PROFILE) == "eco"
        )
        if in_eco and self._takes(Command.SET_ECO_TARGET_DHW_TEMPERATURE):
            return ECO, Command.SET_ECO_TARGET_DHW_TEMPERATURE
        return COMFORT, Command.SET_COMFORT_TARGET_DHW_TEMPERATURE

    async def _send(self, steps: list[writes.Step]) -> None:
        if steps:
            await self.coordinator.async_execute(
                {self._url: steps}, {self._url: self._refreshes()}
            )

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Write the setpoint the tank is heating to, a whole number."""
        _, command = self._setpoint()
        await self._send([(command, [int(kwargs[ATTR_TEMPERATURE])])])

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        """Turn the tank on where it is off, then the boost or the mode."""
        device = self.device or {}
        steps: list[writes.Step] = []
        if operation_mode == STATE_OFF:
            steps.append((Command.SET_DHW_ON_OFF_STATE, ["off"]))
        elif state(device, ON_OFF) == "off":
            steps.append((Command.SET_DHW_ON_OFF_STATE, ["on"]))

        if operation_mode == BOOSTED:
            steps.append((Command.SET_BOOST_ON_OFF_STATE, ["on"]))
        elif operation_mode != STATE_OFF:
            if state(device, BOOST) == "on":
                steps.append((Command.SET_BOOST_ON_OFF_STATE, ["off"]))
            mode = next(
                (m for m in self._modes() if option(m) == operation_mode), None
            )
            if mode is not None:
                steps.append((Command.SET_PASS_APC_DHW_MODE, [mode]))

        await self._send(steps)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the hot water on."""
        await self._send([(Command.SET_DHW_ON_OFF_STATE, ["on"])])

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the hot water off."""
        await self._send([(Command.SET_DHW_ON_OFF_STATE, ["off"])])


class OverkizHeater(OverkizEntity, WaterHeaterEntity):
    """A water heater of its own : its mode, its boost, its one setpoint.

    See docs/decisions.md, *A water heater on no heat pump*.
    """

    _attr_translation_key = "overkiz_heater"
    _attr_min_temp = writes.HEATER_LOWEST
    _attr_target_temperature_step = 1

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """Bind to the heater."""
        super().__init__(coordinator, url, url, "water_heater")

    def _takes(self, command: str) -> bool:
        device = self.device
        return bool(device) and command in commands(device)

    @property
    def supported_features(self) -> WaterHeaterEntityFeature:
        """What this heater takes a command for."""
        features = WaterHeaterEntityFeature(0)
        if self._takes(Command.SET_DHW_MODE):
            features |= WaterHeaterEntityFeature.OPERATION_MODE
        if self._takes(Command.SET_TARGET_TEMPERATURE):
            features |= WaterHeaterEntityFeature.TARGET_TEMPERATURE
        return features

    @property
    def max_temp(self) -> float:
        """What the mode it is in takes."""
        device = self.device
        return writes.heater_highest(device) if device else writes.HEATER_HIGHEST

    @property
    def operation_list(self) -> list[str]:
        """The three modes, then the boost where it takes one."""
        device = self.device
        offered = [option(mode) for mode in writes.HEATER_MODES]
        if device and writes.heater_takes_boost(device):
            offered.append(BOOSTED)
        return offered

    @property
    def current_operation(self) -> str | None:
        """The boost before the mode."""
        device = self.device
        if device is None:
            return None
        if writes.heater_is_boosted(device):
            return BOOSTED
        mode = state(device, writes.HEATER_MODE)
        return option(mode) if isinstance(mode, str) else None

    def _read(self, name: str) -> float | None:
        device = self.device
        return state(device, name) if device else None

    if NATIVE_TEMPERATURES:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def native_target_temperature(self) -> float | None:
            """What the heater heats to."""
            return self._read(writes.HEATER_TARGET)

        @property
        def native_current_temperature(self) -> float | None:
            """The water, as the heater reads it."""
            return self._read(WATER)

    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def target_temperature(self) -> float | None:
            """What the heater heats to."""
            return self._read(writes.HEATER_TARGET)

        @property
        def current_temperature(self) -> float | None:
            """The water, as the heater reads it."""
            return self._read(WATER)

    async def _send(self, steps) -> None:
        device = self.device or {}
        try:
            sequence = steps(device)
        except writes.NotPossible as err:
            raise HomeAssistantError(f"Not possible: {err}") from err
        await self.coordinator.async_execute(
            {self._url: sequence}, {self._url: self._refreshes()}
        )

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Write the setpoint, a whole number."""
        temperature = kwargs[ATTR_TEMPERATURE]
        await self._send(lambda d: writes.heater_set_temperature(d, temperature))

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        """Start the boost, or end it and choose the mode."""
        days = self.coordinator.boost_days.get(self._url)

        def steps(device: dict) -> list[writes.Step]:
            if operation_mode == BOOSTED:
                return writes.heater_boost(device, True, days)
            mode = next(
                m for m in writes.HEATER_MODES if option(m) == operation_mode
            )
            ended = (
                writes.heater_boost(device, False)
                if writes.heater_is_boosted(device)
                else []
            )
            return [*ended, *writes.heater_set_mode(device, mode)]

        await self._send(steps)


def build_water_heaters(coordinator: OverkizCoordinator) -> list[WaterHeaterEntity]:
    """One per tank that says whether it is on, one per heater of its own."""
    return [
        OverkizWaterHeater(coordinator, url)
        for url, device in coordinator.data.items()
        if is_hot_water(device) and state(device, ON_OFF) is not None
    ] + [
        OverkizHeater(coordinator, url)
        for url, device in coordinator.data.items()
        if writes.is_heater(device)
    ]

"""A zone, as a climate entity : what it is doing, and the app's changes."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    PRESET_COMFORT,
    PRESET_ECO,
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.exceptions import HomeAssistantError

from . import writes
from .commands import Command
from .coordinator import OverkizCoordinator
from .devices import MAIN_PART, address, commands, is_zone, state, zone_sensor
from .entity import OverkizEntity

PRESET_PROG = "prog"
PRESET_OVERRIDE = "override"
PRESET_MANUAL = "manual"

PRESET_OF_MODE = {
    writes.PROG: PRESET_PROG,
    writes.COMFORT: PRESET_COMFORT,
    writes.MANUAL: PRESET_MANUAL,
    "eco": PRESET_ECO,
}
MODE_OF_PRESET = {
    PRESET_PROG: writes.PROG,
    PRESET_COMFORT: writes.COMFORT,
    PRESET_MANUAL: writes.COMFORT,
}

HVAC_OF_SIDE = {writes.HEATING: HVACMode.HEAT, writes.COOLING: HVACMode.COOL}

WRITES = {Command.SET_HEATING_ON_OFF_STATE, Command.SET_PASS_APC_HEATING_MODE}


class OverkizZoneClimate(OverkizEntity, ClimateEntity):
    """A zone : its mode, its setpoint, its temperature."""

    _attr_name = None
    _attr_translation_key = "overkiz_zone"
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 0.5

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """A zone is its own tile."""
        super().__init__(coordinator, url, url, "climate")
        self._main_url = f"{address(url)}#{MAIN_PART}"

    @property
    def _main(self) -> dict | None:
        return self.coordinator.data.get(self._main_url)

    @property
    def _writable(self) -> bool:
        device = self.device
        return device is not None and commands(device) >= WRITES

    @property
    def supported_features(self) -> ClimateEntityFeature:
        """Everything the app changes, on a zone that declares the commands."""
        if not self._writable:
            return ClimateEntityFeature(0)
        return (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.PRESET_MODE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        )

    @property
    def hvac_mode(self) -> HVACMode | None:
        """What the system is doing when the zone asks for it, off otherwise."""
        device = self.device
        if device is None:
            return None

        main = self._main
        if main is None:
            if state(device, "core:HeatingOnOffState") == "on":
                return HVACMode.HEAT
            if state(device, "core:CoolingOnOffState") == "on":
                return HVACMode.COOL
            return HVACMode.OFF

        if writes.zone_is_on(device, main):
            return HVAC_OF_SIDE[writes.side(main)]
        return HVACMode.OFF

    @property
    def hvac_modes(self) -> list[HVACMode]:
        """Off, and what the system is doing : a zone does not choose a side."""
        if not self._writable:
            mode = self.hvac_mode
            return [mode] if mode else []

        current = writes.side(self._main)
        return [HVACMode.OFF, *([HVAC_OF_SIDE[current]] if current else [])]

    @property
    def preset_mode(self) -> str | None:
        """The override while one runs, otherwise the zone's mode."""
        device = self.device
        if device is None:
            return None
        if state(device, writes.DEROGATION) == "on":
            return PRESET_OVERRIDE
        return PRESET_OF_MODE.get(writes.zone_mode(device, self._main))

    @property
    def preset_modes(self) -> list[str]:
        """The two the app writes, and the one the zone is in if another."""
        device = self.device
        if device is None:
            return []

        zone_control = writes.is_zone_control(self._main)
        presets = [PRESET_MANUAL if zone_control else PRESET_COMFORT]
        drying = state(self._main, writes.OPERATING_MODE) == "drying"
        if writes.prog_is_available(device, self._main) and not (
            zone_control and drying
        ):
            presets.insert(0, PRESET_PROG)

        current = self.preset_mode
        if current and current not in presets:
            presets.append(current)
        return presets

    @property
    def target_temperature(self) -> float | None:
        """The setpoint the zone is holding."""
        device = self.device
        return state(device, "core:TargetTemperatureState") if device else None

    @property
    def current_temperature(self) -> float | None:
        """The zone's own sensor, the part after it."""
        sensor = zone_sensor(self._url, self.coordinator.data)
        return state(sensor, "core:TemperatureState") if sensor else None

    async def _send(self, sequence: list[writes.Step]) -> None:
        device = self.device
        refreshes = writes.zone_refreshes(device, self._main) if device else []
        await self.coordinator.async_execute(
            {self._url: sequence},
            {self._url: refreshes},
            writes.refresh_delay(self._main),
        )

    def _zone(self) -> dict:
        device = self.device
        if device is None or not self._writable:
            raise HomeAssistantError("This zone takes no command")
        return device

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Turn the zone off, or on for what the system is doing."""
        device = self._zone()
        if hvac_mode not in self.hvac_modes:
            raise HomeAssistantError(
                "A zone follows the heat pump : change the heat pump's mode"
            )
        try:
            sequence = writes.zone_switch(
                device, self._main, hvac_mode != HVACMode.OFF
            )
        except writes.NotPossible as err:
            raise HomeAssistantError(f"Not possible: {err}") from err
        await self._send(sequence)

    async def async_turn_on(self) -> None:
        """Turn the zone on for what the system is doing."""
        modes = [mode for mode in self.hvac_modes if mode != HVACMode.OFF]
        if not modes:
            raise HomeAssistantError("The heat pump is stopped")
        await self.async_set_hvac_mode(modes[0])

    async def async_turn_off(self) -> None:
        """Turn the zone off."""
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Put the zone on its program or on comfort."""
        device = self._zone()
        mode = MODE_OF_PRESET.get(preset_mode)
        if mode is None:
            raise HomeAssistantError(f"{preset_mode} is shown, not chosen")
        try:
            sequence = writes.zone_set_mode(device, self._main, mode)
        except writes.NotPossible as err:
            raise HomeAssistantError(f"Not possible: {err}") from err
        await self._send(sequence)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Write the setpoint the zone's mode reads."""
        device = self._zone()
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        try:
            sequence = writes.zone_set_temperature(
                device,
                self._main,
                float(temperature),
                getattr(self.coordinator, "override_hours", {}).get(self._url),
            )
        except writes.NotPossible as err:
            raise HomeAssistantError(f"Not possible: {err}") from err
        await self._send(sequence)


def build_climates(coordinator: OverkizCoordinator) -> list[OverkizZoneClimate]:
    """One climate entity per zone."""
    return [
        OverkizZoneClimate(coordinator, url)
        for url, device in coordinator.data.items()
        if is_zone(device)
    ]

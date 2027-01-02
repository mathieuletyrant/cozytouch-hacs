"""A zone, as a climate entity : what it is doing, and the app's changes."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.components.climate import (
    PRESET_BOOST,
    PRESET_COMFORT,
    PRESET_ECO,
    PRESET_NONE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.exceptions import HomeAssistantError

from . import writes
from .commands import Command
from .coordinator import OverkizCoordinator
from .devices import commands, dryer_sensor, is_zone, main_of, state, zone_sensor
from .entity import OverkizEntity

PRESET_PROG = "prog"
PRESET_OVERRIDE = "override"
PRESET_MANUAL = "manual"
PRESET_DRYING = "drying"

PRESET_OF_MODE = {
    writes.PROG: PRESET_PROG,
    writes.COMFORT: PRESET_COMFORT,
    writes.MANUAL: PRESET_MANUAL,
    writes.ECO: PRESET_ECO,
}
MODE_OF_PRESET = {
    PRESET_PROG: writes.PROG,
    PRESET_COMFORT: writes.COMFORT,
    PRESET_MANUAL: writes.COMFORT,
    PRESET_ECO: writes.ECO,
}

HVAC_OF_SIDE = {writes.HEATING: HVACMode.HEAT, writes.COOLING: HVACMode.COOL}

WRITES = {Command.SET_HEATING_ON_OFF_STATE, Command.SET_PASS_APC_HEATING_MODE}

# see docs/decisions.md, *The temperatures go under the names...*
NATIVE_TEMPERATURES = hasattr(ClimateEntity, "native_current_temperature")


class OverkizClimate(OverkizEntity, ClimateEntity):
    """What a climate entity of this half shows, whichever Home Assistant runs."""

    _attr_name = None
    _attr_target_temperature_step = 0.5

    if NATIVE_TEMPERATURES:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def native_target_temperature(self) -> float | None:
            """The setpoint the device is holding."""
            return self._target

        @property
        def native_current_temperature(self) -> float | None:
            """The temperature of its own sensor."""
            return self._measured

    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def target_temperature(self) -> float | None:
            """The setpoint the device is holding."""
            return self._target

        @property
        def current_temperature(self) -> float | None:
            """The temperature of its own sensor."""
            return self._measured

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """A zone or a towel dryer is its own tile."""
        super().__init__(coordinator, url, url, "climate")

    @property
    def _target(self) -> float | None:
        raise NotImplementedError

    @property
    def _measured(self) -> float | None:
        raise NotImplementedError


class OverkizZoneClimate(OverkizClimate):
    """A zone : its mode, its setpoint, its temperature."""

    _attr_translation_key = "overkiz_zone"

    @property
    def _main(self) -> dict | None:
        return main_of(self._url, self.coordinator.data)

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
        """The app's two, eco beside comfort, and the zone's own if another."""
        device = self.device
        if device is None:
            return []

        zone_control = writes.is_zone_control(self._main)
        # see docs/decisions.md, *A zone can be left in eco*
        presets = [PRESET_MANUAL] if zone_control else [PRESET_COMFORT, PRESET_ECO]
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
    def _target(self) -> float | None:
        device = self.device
        return state(device, "core:TargetTemperatureState") if device else None

    @property
    def _measured(self) -> float | None:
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

    async def _change(self, build: Callable[..., list[writes.Step]], *args) -> None:
        """Send what a change of the zone comes to, or say why it cannot."""
        try:
            sequence = build(self._zone(), self._main, *args)
        except writes.NotPossible as err:
            raise HomeAssistantError(f"Not possible: {err}") from err
        await self._send(sequence)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Turn the zone off, or on for what the system is doing."""
        self._zone()
        if hvac_mode not in self.hvac_modes:
            raise HomeAssistantError(
                "A zone follows the heat pump : change the heat pump's mode"
            )
        await self._change(writes.zone_switch, hvac_mode != HVACMode.OFF)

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
        """Put the zone on its program, on comfort or on eco."""
        self._zone()
        mode = MODE_OF_PRESET.get(preset_mode)
        if mode is None or preset_mode not in self.preset_modes:
            raise HomeAssistantError(f"{preset_mode} is shown, not chosen")
        await self._change(writes.zone_set_mode, mode)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Write the setpoint the zone's mode reads."""
        self._zone()
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        await self._change(
            writes.zone_set_temperature,
            float(temperature),
            self.coordinator.override_hours.get(self._url),
        )


HVAC_OF_DRYER = {
    writes.DRYER_MANUAL: HVACMode.HEAT,
    writes.DRYER_PROG: HVACMode.AUTO,
    "auto": HVACMode.AUTO,
    writes.DRYER_OFF: HVACMode.OFF,
}
DRYER_OF_HVAC = {
    HVACMode.OFF: writes.DRYER_OFF,
    HVACMode.HEAT: writes.DRYER_MANUAL,
    HVACMode.AUTO: writes.DRYER_PROG,
}
DRYER_OF_PRESET = {
    PRESET_NONE: writes.DRYER_NORMAL,
    PRESET_BOOST: writes.DRYER_BOOST,
    PRESET_DRYING: writes.DRYER_DRYING,
}
PRESET_OF_DRYER = {value: preset for preset, value in DRYER_OF_PRESET.items()}


class OverkizTowelDryerClimate(OverkizClimate):
    """A towel dryer, cut down to its boost while the boiler heats it.

    See docs/decisions.md, *A towel dryer on central heating*.
    """

    _attr_translation_key = "overkiz_towel_dryer"
    _attr_min_temp = writes.DRYER_FROST

    @property
    def max_temp(self) -> float:
        """What the dryer declares, or the app's 28."""
        declared = state(self.device or {}, "core:MaximumTargetTemperatureState")
        return 28 if declared is None else declared

    @property
    def _on_central_heating(self) -> bool:
        return writes.dryer_on_central_heating(self.device or {})

    @property
    def _takes_temporary(self) -> bool:
        return Command.SET_TOWEL_DRYER_TEMPORARY_STATE in commands(self.device or {})

    @property
    def supported_features(self) -> ClimateEntityFeature:
        """The boost alone on central heating, everything otherwise."""
        features = ClimateEntityFeature(0)
        if self._takes_temporary:
            features |= ClimateEntityFeature.PRESET_MODE
        if not self._on_central_heating:
            features |= (
                ClimateEntityFeature.TARGET_TEMPERATURE
                | ClimateEntityFeature.TURN_ON
                | ClimateEntityFeature.TURN_OFF
            )
        return features

    @property
    def hvac_mode(self) -> HVACMode | None:
        """Its mode ; on central heating, whether its own element is boosted."""
        if self._on_central_heating:
            boosted = self.preset_mode == PRESET_BOOST
            return HVACMode.HEAT if boosted else HVACMode.OFF
        return HVAC_OF_DRYER.get(state(self.device or {}, writes.DRYER_MODE))

    @property
    def hvac_modes(self) -> list[HVACMode]:
        """Off, manual and its program ; no choice on central heating."""
        if self._on_central_heating:
            return [self.hvac_mode]
        return list(DRYER_OF_HVAC)

    @property
    def preset_mode(self) -> str | None:
        """The boost or the drying while one runs."""
        return PRESET_OF_DRYER.get(state(self.device or {}, writes.DRYER_TEMPORARY))

    @property
    def preset_modes(self) -> list[str]:
        """None, boost, and drying where its own element heats."""
        if self._on_central_heating:
            return [PRESET_NONE, PRESET_BOOST]
        return list(DRYER_OF_PRESET)

    @property
    def _target(self) -> float | None:
        if self._on_central_heating:
            return None
        return writes.dryer_setpoint(self.device or {})

    @property
    def _measured(self) -> float | None:
        if self._on_central_heating:
            return None
        sensor = dryer_sensor(self._url, self.coordinator.data)
        return state(sensor, "core:TemperatureState") if sensor else None

    async def _change(self, build: Callable[..., list[writes.Step]], value) -> None:
        """Send what a change comes to, or say why it cannot."""
        try:
            sequence = build(self.device or {}, value)
        except writes.NotPossible as err:
            raise HomeAssistantError(f"Not possible: {err}") from err
        await self.coordinator.async_execute(
            {self._url: sequence}, {self._url: self._refreshes()}
        )

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Turn it off, or on in manual or on its program."""
        await self._change(writes.dryer_set_mode, DRYER_OF_HVAC[hvac_mode])

    async def async_turn_on(self) -> None:
        """Turn it on in manual."""
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_turn_off(self) -> None:
        """Turn it off."""
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Start the boost or the drying, or end the one running."""
        await self._change(writes.dryer_set_temporary, DRYER_OF_PRESET[preset_mode])

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Write the setpoint its mode reads."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is not None:
            await self._change(writes.dryer_set_temperature, float(temperature))


def build_climates(coordinator: OverkizCoordinator) -> list[OverkizClimate]:
    """One climate entity per zone and per towel dryer."""
    return [
        OverkizZoneClimate(coordinator, url)
        for url, device in coordinator.data.items()
        if is_zone(device)
    ] + [
        OverkizTowelDryerClimate(coordinator, url)
        for url, device in coordinator.data.items()
        if writes.is_towel_dryer(device)
    ]

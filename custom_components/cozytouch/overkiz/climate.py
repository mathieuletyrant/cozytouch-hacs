"""A zone, as a climate entity that shows and does not yet write."""

from __future__ import annotations

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.exceptions import HomeAssistantError

from .coordinator import OverkizCoordinator
from .devices import is_zone, state, zone_sensor
from .entity import OverkizEntity


class OverkizZoneClimate(OverkizEntity, ClimateEntity):
    """What a zone is doing : its mode, its setpoint, its temperature."""

    _attr_name = None
    _attr_supported_features = ClimateEntityFeature(0)
    _attr_temperature_unit = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """A zone is its own tile."""
        super().__init__(coordinator, url, url, "climate")

    @property
    def hvac_mode(self) -> HVACMode | None:
        """Heating or cooling by the zone's own switches, off with neither."""
        device = self.device
        if device is None:
            return None
        if state(device, "core:HeatingOnOffState") == "on":
            return HVACMode.HEAT
        if state(device, "core:CoolingOnOffState") == "on":
            return HVACMode.COOL
        return HVACMode.OFF

    @property
    def hvac_modes(self) -> list[HVACMode]:
        """Only the mode it is in : nothing is written yet."""
        mode = self.hvac_mode
        return [mode] if mode else []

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

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Refuse : this side is read-only for now."""
        raise HomeAssistantError("This device is read-only for now")


def build_climates(coordinator: OverkizCoordinator) -> list[OverkizZoneClimate]:
    """One climate entity per zone."""
    return [
        OverkizZoneClimate(coordinator, url)
        for url, device in coordinator.data.items()
        if is_zone(device)
    ]

"""The water heater of a tank, beside its mode select."""

from __future__ import annotations

from homeassistant.components.water_heater import (
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from ..account.entry import CozytouchConfigEntry
from .entity import CapabilityEntity
from .hub import Hub, add_capability_entities
from .infos import CapabilityInfos, CapabilityType
from .tank import declared_dhw_modes

DEFAULT_MIN_TEMPERATURE = 50.0
DEFAULT_MAX_TEMPERATURE = 65.0

# see docs/decisions.md
NATIVE_TEMPERATURES = hasattr(WaterHeaterEntity, "native_temperature_unit")


def water_heater_for(
    coordinator: Hub, capability: CapabilityInfos, subentry_id: str
):
    """One entity per tank, built beside its mode select.

    The ids it reads come from the mode's row, so a tank wired differently
    needs a row and no code. See docs/decisions.md.
    """
    if "setpointCapabilityId" not in capability:
        return []
    if coordinator.get_capability_value(capability.setpointCapabilityId, None) is None:
        return []
    return CozytouchWaterHeater(coordinator, capability, subentry_id)


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a water heater per tank that has a setpoint."""
    add_capability_entities(
        config_entry,
        async_add_entities,
        {CapabilityType.SELECT: water_heater_for},
    )


def _as_float(value) -> float | None:
    """A reading as a number, None when the device sent none."""
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


class CozytouchWaterHeater(CapabilityEntity, WaterHeaterEntity):
    """The tank : its setpoint, its mode, and the water in it."""

    _attr_supported_features = (
        WaterHeaterEntityFeature.TARGET_TEMPERATURE
        | WaterHeaterEntityFeature.OPERATION_MODE
    )

    _id_kind = "water_heater_"

    def __init__(
        self, coordinator: Hub, capability: CapabilityInfos, subentry_id: str
    ) -> None:
        """Take the modes the tank declares, and a range until it states one."""
        super().__init__(coordinator, capability, subentry_id)
        self._attr_translation_key = "hot_water"
        self._attr_icon = "mdi:water-boiler"
        modes = dict(
            self.coordinator.get_model_infos().get(capability.modelList, {})
        )
        if "dhwModesCapabilityId" in capability:
            modes = declared_dhw_modes(
                modes,
                self.coordinator.get_capability_value(
                    capability.dhwModesCapabilityId, None
                ),
                self.coordinator.get_capability_value(capability.capabilityId, None),
            )
        self._modes: dict[int, str] = modes
        self._attr_operation_list = list(modes.values())
        self._attr_current_operation = None
        self._current: float | None = None
        self._target: float | None = None
        self._attr_target_temperature_step = capability.get("step", 1)
        self._attr_min_temp = DEFAULT_MIN_TEMPERATURE
        self._attr_max_temp = DEFAULT_MAX_TEMPERATURE

    if NATIVE_TEMPERATURES:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def native_current_temperature(self) -> float | None:
            """The water in the tank."""
            return self._current

        @property
        def native_target_temperature(self) -> float | None:
            """The setpoint."""
            return self._target

    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def current_temperature(self) -> float | None:
            """The water in the tank."""
            return self._current

        @property
        def target_temperature(self) -> float | None:
            """The setpoint."""
            return self._target

    def _read(self, key: str) -> float | None:
        """The reading of the id the row wires under `key`, if any.

        Several ids are read in the row's order, the first one reported.
        """
        wired = self._capability.get(key)
        if wired is None:
            return None
        for capabilityId in wired if isinstance(wired, tuple) else (wired,):
            value = _as_float(self.coordinator.get_capability_value(capabilityId, None))
            if value is not None:
                return value
        return None

    @callback
    def _handle_coordinator_update(self) -> None:
        """Read the tank back from the hub."""
        lowest = self._read("lowestValueCapabilityId")
        highest = self._read("highestValueCapabilityId")
        if lowest is not None and highest is not None and lowest < highest:
            self._attr_min_temp = lowest
            self._attr_max_temp = highest

        self._target = self._read("setpointCapabilityId")
        self._current = self._read("currentValueCapabilityIds")

        mode = _as_float(
            self.coordinator.get_capability_value(self._capability.capabilityId, None)
        )
        self._attr_current_operation = (
            None if mode is None else self._modes.get(int(mode))
        )

        super()._handle_coordinator_update()

    async def async_set_temperature(self, **kwargs) -> None:
        """Write the setpoint the temperature number writes."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        temperature = max(self.min_temp, min(float(temperature), self.max_temp))
        await self.coordinator.write(
            [(self._capability.setpointCapabilityId, str(temperature))]
        )

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        """Write the mode the mode select writes."""
        for value, mode in self._modes.items():
            if mode == operation_mode:
                await self.coordinator.write(
                    [(self._capability.capabilityId, str(value))]
                )
                return

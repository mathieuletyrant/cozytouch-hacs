"""The setpoints somebody can change, one number per state that takes one."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
    RestoreNumber,
)
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.exceptions import HomeAssistantError

from . import writes
from .commands import Command
from .coordinator import OverkizCoordinator
from .devices import commands, is_zone, state
from .entity import OverkizEntity


@dataclass(frozen=True, kw_only=True)
class OverkizNumberDescription(NumberEntityDescription):
    """A state, and the command that writes it."""

    command: Command
    # A second state and command sent in the same group, as the app does.
    together: tuple[str, str] | None = None
    whole: bool = False
    # Which devices it is for, where the state's name alone does not say.
    applies: Callable[[dict], bool] | None = None


# The bounds are ours : see docs/decisions.md.
def _setpoint(
    key: str, command: str, translation_key: str, low: float, high: float, **more
) -> OverkizNumberDescription:
    return OverkizNumberDescription(
        key=key,
        command=command,
        translation_key=translation_key,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=low,
        native_max_value=high,
        native_step=1 if more.get("whole") else 0.5,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        **more,
    )


ABSENCE_HEATING = "core:AbsenceHeatingTargetTemperatureState"
ABSENCE_COOLING = "core:AbsenceCoolingTargetTemperatureState"

NUMBERS = (
    _setpoint(
        "core:ComfortHeatingTargetTemperatureState",
        Command.SET_COMFORT_HEATING_TARGET_TEMPERATURE,
        "overkiz_comfort_heating",
        7,
        35,
    ),
    _setpoint(
        "core:EcoHeatingTargetTemperatureState",
        Command.SET_ECO_HEATING_TARGET_TEMPERATURE,
        "overkiz_eco_heating",
        7,
        35,
    ),
    _setpoint(
        "core:ComfortCoolingTargetTemperatureState",
        Command.SET_COMFORT_COOLING_TARGET_TEMPERATURE,
        "overkiz_comfort_cooling",
        7,
        35,
    ),
    _setpoint(
        "core:EcoCoolingTargetTemperatureState",
        Command.SET_ECO_COOLING_TARGET_TEMPERATURE,
        "overkiz_eco_cooling",
        7,
        35,
    ),
    _setpoint(
        "core:HeatingTargetTemperatureState",
        Command.SET_HEATING_TARGET_TEMPERATURE,
        "overkiz_heating_target",
        7,
        35,
    ),
    _setpoint(
        "core:CoolingTargetTemperatureState",
        Command.SET_COOLING_TARGET_TEMPERATURE,
        "overkiz_cooling_target",
        7,
        35,
    ),
    _setpoint(
        "core:DerogatedTargetTemperatureState",
        Command.SET_DEROGATED_TARGET_TEMPERATURE,
        "overkiz_derogated_temperature",
        7,
        35,
    ),
    _setpoint(
        ABSENCE_HEATING,
        Command.SET_ABSENCE_HEATING_TARGET_TEMPERATURE,
        "overkiz_absence_heating",
        5,
        35,
        together=(ABSENCE_COOLING, Command.SET_ABSENCE_COOLING_TARGET_TEMPERATURE),
    ),
    _setpoint(
        ABSENCE_COOLING,
        Command.SET_ABSENCE_COOLING_TARGET_TEMPERATURE,
        "overkiz_absence_cooling",
        5,
        35,
        together=(ABSENCE_HEATING, Command.SET_ABSENCE_HEATING_TARGET_TEMPERATURE),
    ),
    _setpoint(
        "core:ComfortTargetDHWTemperatureState",
        Command.SET_COMFORT_TARGET_DHW_TEMPERATURE,
        "overkiz_dhw_comfort",
        30,
        65,
        whole=True,
    ),
    _setpoint(
        "core:EcoTargetDHWTemperatureState",
        Command.SET_ECO_TARGET_DHW_TEMPERATURE,
        "overkiz_dhw_eco",
        30,
        65,
        whole=True,
    ),
    # A water heater's one setpoint : its main control, so no category.
    OverkizNumberDescription(
        key=writes.HEATER_TARGET,
        command=Command.SET_TARGET_TEMPERATURE,
        translation_key="overkiz_heater_target",
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        native_min_value=writes.HEATER_LOWEST,
        native_max_value=writes.HEATER_HIGHEST,
        native_step=1,
        mode=NumberMode.BOX,
        whole=True,
        applies=writes.is_heater,
    ),
)


def number_for(device: dict, key: str) -> OverkizNumberDescription | None:
    """The number a state makes on a device that takes its command."""
    for description in NUMBERS:
        if (
            description.key == key
            and description.command in commands(device)
            and state(device, key) is not None
            and (description.applies is None or description.applies(device))
        ):
            return description
    return None


class OverkizNumber(OverkizEntity, NumberEntity):
    """One setpoint of one device."""

    entity_description: OverkizNumberDescription

    def __init__(
        self,
        coordinator: OverkizCoordinator,
        url: str,
        description: OverkizNumberDescription,
    ) -> None:
        """Under the tile of the device that holds the state."""
        super().__init__(coordinator, url, url, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """The setpoint as the device reports it."""
        device = self.device
        return state(device, self.entity_description.key) if device else None

    @property
    def native_max_value(self) -> float:
        """The description's, but for a water heater, whose mode moves it."""
        device = self.device
        if device and self.entity_description.key == writes.HEATER_TARGET:
            return writes.heater_highest(device)
        return super().native_max_value

    async def async_set_native_value(self, value: float) -> None:
        """Write it, with the one the app sends beside it where it does."""
        description = self.entity_description
        device = self.device
        written = int(value) if description.whole else value
        sequence: list[writes.Step] = [(description.command, [written])]
        if description.key == writes.HEATER_TARGET and device:
            try:
                sequence = writes.heater_set_temperature(device, value)
            except writes.NotPossible as err:
                raise HomeAssistantError(f"Not possible: {err}") from err

        if description.together and device:
            other_state, other_command = description.together
            other = state(device, other_state)
            if other is not None and other_command in commands(device):
                pair = [sequence[0], (other_command, [other])]
                sequence = pair if "Heating" in description.command else pair[::-1]

        await self.coordinator.async_execute(
            {self._url: sequence}, {self._url: self._refreshes()}
        )


class OverkizOverrideHours(OverkizEntity, RestoreNumber):
    """How long an override started from Home Assistant lasts.

    Kept here and not on the device : the app sends the duration with each
    override, and nothing reads one back.
    """

    _attr_translation_key = "overkiz_derogation_hours"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_native_min_value = 1
    _attr_native_max_value = 24
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """The zone's own, under its tile."""
        super().__init__(coordinator, url, url, "derogation_hours")

    @property
    def native_value(self) -> float | None:
        """The hours chosen, unknown until somebody chooses."""
        return self.coordinator.override_hours.get(self._url)

    async def async_added_to_hass(self) -> None:
        """Take back what was chosen before the restart."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last and last.native_value is not None:
            self.coordinator.override_hours[self._url] = int(last.native_value)

    async def async_set_native_value(self, value: float) -> None:
        """Keep it for the next override ; nothing is sent now."""
        self.coordinator.override_hours[self._url] = int(value)
        self.async_write_ha_state()


class OverkizBoostDays(OverkizEntity, RestoreNumber):
    """How long a boost started from Home Assistant lasts.

    Kept here, as the override's hours are : see docs/decisions.md.
    """

    _attr_translation_key = "overkiz_boost_days"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_native_min_value, _attr_native_max_value = writes.BOOST_DAYS
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: OverkizCoordinator, url: str) -> None:
        """The water heater's own, under its tile."""
        super().__init__(coordinator, url, url, "boost_days")

    @property
    def native_value(self) -> float | None:
        """The days chosen, one until somebody chooses."""
        return self.coordinator.boost_days.get(self._url, writes.BOOST_DAYS[0])

    async def async_added_to_hass(self) -> None:
        """Take back what was chosen before the restart."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last and last.native_value is not None:
            self.coordinator.boost_days[self._url] = int(last.native_value)

    async def async_set_native_value(self, value: float) -> None:
        """Keep it for the next boost ; nothing is sent now."""
        self.coordinator.boost_days[self._url] = int(value)
        self.async_write_ha_state()


def build_numbers(coordinator: OverkizCoordinator) -> list[NumberEntity]:
    """Every setpoint a device takes, and each zone's override duration."""
    numbers: list[NumberEntity] = []
    for url, device in coordinator.data.items():
        numbers.extend(
            OverkizNumber(coordinator, url, description)
            for description in NUMBERS
            if number_for(device, description.key) is description
        )
        if is_zone(device) and Command.SET_DEROGATION_TIME in commands(device):
            numbers.append(OverkizOverrideHours(coordinator, url))
        if writes.heater_takes_boost(device):
            numbers.append(OverkizBoostDays(coordinator, url))
    return numbers

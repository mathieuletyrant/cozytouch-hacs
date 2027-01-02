"""The sensors an Overkiz device's states make, by the state's name."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)

from .absence import STATES as ABSENCE_STATES, absence_date, is_dated_here
from .coordinator import OverkizCoordinator
from .devices import (
    DRYER_ROOM_PART,
    attribute,
    declared,
    declared_values,
    is_hot_water,
    is_zone,
    main_of,
    option,
    owner,
    part,
    state,
)
from .entity import OverkizEntity
from .number import number_for
from .select import select_for
from .switch import switch_for
from .writes import HEATER_BOOST_DAYS, is_heater, is_towel_dryer

ENERGY_UNITS = {
    "core:ElectricalEnergyInWh": UnitOfEnergy.WATT_HOUR,
    "core:ElectricalEnergyInkWh": UnitOfEnergy.KILO_WATT_HOUR,
}

# Which meter a part is, by a word of its controllable name.
ENERGY_KEYS = {
    "Total": "overkiz_energy_total",
    "HeatingRelated": "overkiz_energy_heating",
    "CoolingRelated": "overkiz_energy_cooling",
    "DHWRelated": "overkiz_energy_dhw",
}


def _temperature(key: str, translation_key: str | None) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        translation_key=translation_key,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    )


def _power(key: str, translation_key: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        translation_key=translation_key,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
    )


def _enum(key: str, translation_key: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key, translation_key=translation_key, device_class=SensorDeviceClass.ENUM
    )


SETPOINTS = (
    _temperature(
        "core:ComfortHeatingTargetTemperatureState", "overkiz_comfort_heating"
    ),
    _temperature("core:EcoHeatingTargetTemperatureState", "overkiz_eco_heating"),
    _temperature(
        "core:ComfortCoolingTargetTemperatureState", "overkiz_comfort_cooling"
    ),
    _temperature("core:EcoCoolingTargetTemperatureState", "overkiz_eco_cooling"),
    _temperature("core:TargetTemperatureState", "overkiz_target_temperature"),
    _temperature(
        "core:DerogatedTargetTemperatureState", "overkiz_derogated_temperature"
    ),
    _temperature(
        "core:AbsenceHeatingTargetTemperatureState", "overkiz_absence_heating"
    ),
    _temperature(
        "core:AbsenceCoolingTargetTemperatureState", "overkiz_absence_cooling"
    ),
    _temperature("core:TargetDHWTemperatureState", "overkiz_dhw_target"),
    _temperature("core:ComfortTargetDHWTemperatureState", "overkiz_dhw_comfort"),
    _temperature("core:EcoTargetDHWTemperatureState", "overkiz_dhw_eco"),
)

ENUMS = (
    _enum("io:PassAPCOperatingModeState", "overkiz_operating_mode"),
    _enum("io:PassAPCHeatingModeState", "overkiz_heating_mode"),
    _enum("io:PassAPCCoolingModeState", "overkiz_cooling_mode"),
    _enum("io:PassAPCHeatingProfileState", "overkiz_heating_profile"),
    _enum("io:PassAPCCoolingProfileState", "overkiz_cooling_profile"),
    _enum("io:PassAPCDHWModeState", "overkiz_dhw_mode"),
    _enum("io:PassAPCDHWProfileState", "overkiz_dhw_profile"),
    _enum("io:DHWModeState", "overkiz_heater_mode"),
)
# A water heater of its own : see docs/decisions.md.
SLOTS = "io:ProgrammingSlotsState"
NO_SLOT = "00:00"
HEATER = (
    _temperature(
        "io:MiddleWaterTemperatureState", "overkiz_middle_water_temperature"
    ),
    # The unit is the official integration's : see docs/decisions.md.
    _power("io:PowerHeatPumpState", "overkiz_heat_pump_power"),
    _power("io:PowerHeatElectricalState", "overkiz_booster_power"),
    SensorEntityDescription(
        key=HEATER_BOOST_DAYS,
        translation_key="overkiz_boost_remaining",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
    ),
    SensorEntityDescription(
        key="io:AwayModeDurationState", translation_key="overkiz_away_duration"
    ),
    SensorEntityDescription(key=SLOTS, translation_key="overkiz_heating_slots"),
    SensorEntityDescription(
        key="io:OperatingRangeState",
        translation_key="overkiz_operating_range",
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="io:DHWCapacityState",
        translation_key="overkiz_tank_capacity",
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="io:HeatPumpOperatingTimeState",
        translation_key="overkiz_heat_pump_time",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="io:ElectricBoosterOperatingTimeState",
        translation_key="overkiz_booster_time",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)


DRYER_BOOST_REMAINING = SensorEntityDescription(
    key=HEATER_BOOST_DAYS,
    translation_key="overkiz_boost_remaining",
    device_class=SensorDeviceClass.DURATION,
    native_unit_of_measurement=UnitOfTime.MINUTES,
)


def slots(value) -> str | None:
    """The slots a heater may heat in, as one line ; an unused one left out."""
    if not isinstance(value, dict):
        return None
    spans = [
        f"{slot['start']}-{slot['end']}"
        for _, slot in sorted(value.items())
        if isinstance(slot, dict)
        and slot.get("start")
        and slot.get("end")
        and (slot["start"], slot["end"]) != (NO_SLOT, NO_SLOT)
    ]
    return ", ".join(spans) or None

ERROR_CODE = SensorEntityDescription(
    key="core:ErrorCodeState",
    translation_key="overkiz_error_code",
    entity_category=EntityCategory.DIAGNOSTIC,
)

# see docs/decisions.md, *A zone can be left in eco*
RADIO_SIGNAL = SensorEntityDescription(
    key="core:RSSILevelState",
    translation_key="overkiz_radio_signal",
    native_unit_of_measurement=PERCENTAGE,
    state_class=SensorStateClass.MEASUREMENT,
    entity_category=EntityCategory.DIAGNOSTIC,
    entity_registry_enabled_default=False,
)

# see docs/decisions.md, *The override's time left and the absence's dates*
DEROGATION_REMAINING = SensorEntityDescription(
    key="io:DerogationRemainingTimeState",
    translation_key="overkiz_derogation_remaining",
    device_class=SensorDeviceClass.DURATION,
    native_unit_of_measurement=UnitOfTime.MINUTES,
)

ABSENCE_DATES = (
    SensorEntityDescription(
        key="core:AbsenceStartDateTimeState",
        translation_key="overkiz_absence_start",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    SensorEntityDescription(
        key="core:AbsenceEndDateTimeState",
        translation_key="overkiz_absence_end",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
)


def _is_a_control(device: dict, main: dict | None, key: str) -> bool:
    """Whether another platform shows this state as something to change."""
    return bool(
        number_for(device, key)
        or (key in ABSENCE_STATES.values() and is_dated_here(device))
        or switch_for(device, key)
        or select_for(device, main, key)
    )


def _reads_nothing(device: dict, main: dict | None) -> bool:
    """A towel dryer's other temperature, 0 on every one seen."""
    return (
        main is not None
        and is_towel_dryer(main)
        and state(device, "core:TemperatureState") is not None
        and part(device["deviceURL"]) != DRYER_ROOM_PART
    )


def _temperature_name(device: dict, main: dict | None) -> str:
    if main is not None and is_towel_dryer(main):
        return "overkiz_room_temperature"
    return (
        "overkiz_water_temperature"
        if is_hot_water(device)
        else "overkiz_outside_temperature"
    )


def _descriptions(
    device: dict, main: dict | None, zone_owned: bool
) -> list[SensorEntityDescription]:
    """Every sensor a device's states make."""
    found = [
        description
        for description in (
            *SETPOINTS,
            *ENUMS,
            ERROR_CODE,
            DEROGATION_REMAINING,
            RADIO_SIGNAL,
        )
        if state(device, description.key) is not None
        and not _is_a_control(device, main, description.key)
    ]
    if is_heater(device):
        found.extend(
            description
            for description in HEATER
            if state(device, description.key) is not None
        )
    found.extend(
        description
        for description in ABSENCE_DATES
        if declared(device, description.key)
        and not _is_a_control(device, main, description.key)
    )

    if is_towel_dryer(device) and state(device, HEATER_BOOST_DAYS) is not None:
        found.append(DRYER_BOOST_REMAINING)

    if state(
        device, "core:TemperatureState"
    ) is not None and not _reads_nothing(device, main):
        found.append(
            _temperature(
                "core:TemperatureState",
                None if zone_owned else _temperature_name(device, main),
            )
        )

    unit = ENERGY_UNITS.get(attribute(device, "core:MeasuredValueType"))
    if unit and state(device, "core:ElectricEnergyConsumptionState") is not None:
        name = device.get("controllableName") or ""
        found.append(
            SensorEntityDescription(
                key="core:ElectricEnergyConsumptionState",
                translation_key=next(
                    (key for word, key in ENERGY_KEYS.items() if word in name), None
                ),
                device_class=SensorDeviceClass.ENERGY,
                native_unit_of_measurement=unit,
                suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
                state_class=SensorStateClass.TOTAL_INCREASING,
            )
        )

    return found


class OverkizSensor(OverkizEntity, SensorEntity):
    """One state of one device."""

    entity_description: SensorEntityDescription

    def __init__(
        self,
        coordinator: OverkizCoordinator,
        url: str,
        owner_url: str,
        description: SensorEntityDescription,
    ) -> None:
        """Take the options an enumeration declares from the device itself."""
        super().__init__(coordinator, url, owner_url, description.key)
        self.entity_description = description
        if description.device_class is SensorDeviceClass.ENUM:
            self._attr_options = [
                option(value)
                for value in declared_values(coordinator.data[url], description.key)
            ]

    @property
    def native_value(self):
        """The state as read, an enumeration's value as its option."""
        device = self.device
        value = state(device, self.entity_description.key) if device else None
        if self.entity_description.device_class is SensorDeviceClass.ENUM:
            if not isinstance(value, str) or option(value) not in self.options:
                return None
            return option(value)
        if self.entity_description.device_class is SensorDeviceClass.TIMESTAMP:
            return absence_date(value)
        if self.entity_description.key == SLOTS:
            return slots(value)
        return value


def build_sensors(coordinator: OverkizCoordinator) -> list[OverkizSensor]:
    """Every sensor of every device shown under a tile."""
    devices = coordinator.data
    sensors = []
    for url, device in devices.items():
        owner_url = owner(url, devices)
        if owner_url is None:
            continue
        sensors.extend(
            OverkizSensor(coordinator, url, owner_url, description)
            for description in _descriptions(
                device, main_of(url, devices), is_zone(devices[owner_url])
            )
        )
    return sensors


def replaced(coordinator: OverkizCoordinator, unique_ids: list[str]) -> list[str]:
    """The sensors of an earlier version whose state is a control now, or nothing.

    Only where the device is listed and takes the command : a sensor whose
    device is missing from one read is left alone.
    """
    devices = coordinator.data
    gone = []
    for unique_id in unique_ids:
        url, _, key = unique_id.removeprefix("overkiz_").rpartition("_")
        device = devices.get(url)
        if (
            unique_id.startswith("overkiz_")
            and device is not None
            and (
                _is_a_control(device, main_of(url, devices), key)
                or (
                    key == "core:TemperatureState"
                    and _reads_nothing(device, main_of(url, devices))
                )
            )
        ):
            gone.append(unique_id)
    return gone

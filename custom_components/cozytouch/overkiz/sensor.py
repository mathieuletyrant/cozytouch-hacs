"""The sensors an Overkiz device's states make, by the state's name."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfEnergy,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.util import dt as dt_util

from .coordinator import OverkizCoordinator
from .devices import (
    attribute,
    declared,
    declared_values,
    is_zone,
    main_of,
    option,
    owner,
    state,
)
from .entity import OverkizEntity
from .number import number_for
from .select import select_for
from .switch import switch_for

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


@dataclass(frozen=True, kw_only=True)
class OverkizSensorDescription(SensorEntityDescription):
    """A sensor read from the state its key names."""


def _temperature(key: str, translation_key: str | None) -> OverkizSensorDescription:
    return OverkizSensorDescription(
        key=key,
        translation_key=translation_key,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    )


def _enum(key: str, translation_key: str) -> OverkizSensorDescription:
    return OverkizSensorDescription(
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
)

ERROR_CODE = OverkizSensorDescription(
    key="core:ErrorCodeState",
    translation_key="overkiz_error_code",
    entity_category=EntityCategory.DIAGNOSTIC,
)

# see docs/decisions.md, *The override's time left and the absence's dates*
DEROGATION_REMAINING = OverkizSensorDescription(
    key="io:DerogationRemainingTimeState",
    translation_key="overkiz_derogation_remaining",
    device_class=SensorDeviceClass.DURATION,
    native_unit_of_measurement=UnitOfTime.MINUTES,
)

ABSENCE_DATES = (
    OverkizSensorDescription(
        key="core:AbsenceStartDateTimeState",
        translation_key="overkiz_absence_start",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    OverkizSensorDescription(
        key="core:AbsenceEndDateTimeState",
        translation_key="overkiz_absence_end",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
)


def absence_date(value: object) -> datetime | None:
    """The moment an absence date names, None for one that names no day."""
    if not isinstance(value, dict):
        return None
    try:
        day, month = int(value.get("day") or 0), int(value.get("month") or 0)
        if not day or not month:
            return None
        return datetime(
            int(value.get("year") or 0) or dt_util.now().year,
            month,
            day,
            int(value.get("hour") or 0),
            int(value.get("minute") or 0),
            int(value.get("second") or 0),
            tzinfo=dt_util.get_default_time_zone(),
        )
    except (TypeError, ValueError):
        return None


def _is_a_control(device: dict, main: dict | None, key: str) -> bool:
    """Whether another platform shows this state as something to change."""
    return bool(
        number_for(device, key)
        or switch_for(device, key)
        or select_for(device, main, key)
    )


def _descriptions(
    device: dict, main: dict | None, zone_owned: bool
) -> list[OverkizSensorDescription]:
    """Every sensor a device's states make."""
    found = [
        description
        for description in (*SETPOINTS, *ENUMS, ERROR_CODE, DEROGATION_REMAINING)
        if state(device, description.key) is not None
        and not _is_a_control(device, main, description.key)
    ]
    found.extend(
        description
        for description in ABSENCE_DATES
        if declared(device, description.key)
    )

    if state(device, "core:TemperatureState") is not None:
        found.append(
            _temperature(
                "core:TemperatureState",
                None if zone_owned else "overkiz_outside_temperature",
            )
        )

    unit = ENERGY_UNITS.get(attribute(device, "core:MeasuredValueType"))
    if unit and state(device, "core:ElectricEnergyConsumptionState") is not None:
        name = device.get("controllableName") or ""
        found.append(
            OverkizSensorDescription(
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

    entity_description: OverkizSensorDescription

    def __init__(
        self,
        coordinator: OverkizCoordinator,
        url: str,
        owner_url: str,
        description: OverkizSensorDescription,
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
    """The sensors of an earlier version whose state is a control now.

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
            and _is_a_control(device, main_of(url, devices), key)
        ):
            gone.append(unique_id)
    return gone

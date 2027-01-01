"""What the setup consumed today, as sensors on the installation's device.

A room's own readings are the Magellan half's, on the room's device : see
`magellan/sensor.py`. See docs/decisions.md.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfEnergy, UnitOfVolume
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import consumption
from .const import DOMAIN, UNIQUE_ID_PREFIX
from .entry import CozytouchConfigEntry


@dataclass(frozen=True, kw_only=True)
class ConsumptionDescription(SensorEntityDescription):
    """One reading of the consumption endpoint : which series, which field.

    `mode` None is the whole day ; a tariff period otherwise.
    """

    series: int
    field: str = "quantity"
    mode: int | None = None


CONSUMPTION_SENSORS = (
    ConsumptionDescription(
        key="energy_today",
        translation_key="energy_today",
        series=consumption.ELECTRICITY,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
    ),
    ConsumptionDescription(
        key="energy_peak_today",
        translation_key="energy_peak_today",
        series=consumption.ELECTRICITY,
        mode=consumption.PEAK,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:weather-sunny",
    ),
    ConsumptionDescription(
        key="energy_offpeak_today",
        translation_key="energy_offpeak_today",
        series=consumption.ELECTRICITY,
        mode=consumption.OFFPEAK,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        icon="mdi:weather-night",
    ),
    ConsumptionDescription(
        key="energy_cost_today",
        translation_key="energy_cost_today",
        series=consumption.ELECTRICITY,
        field="cost",
        device_class=SensorDeviceClass.MONETARY,
    ),
    ConsumptionDescription(
        key="water_today",
        translation_key="water_today",
        series=consumption.WATER,
        device_class=SensorDeviceClass.WATER,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        suggested_display_precision=0,
    ),
)


def consumption_descriptions(
    consumptions, zoneId: int | None = None
) -> list[ConsumptionDescription]:
    """The daily readings an answer carries, and only those.

    A tariff split only where the series has used one, and a cost only in a
    currency somebody has seen. The setup's, or one zone's. See
    docs/decisions.md.
    """
    days = consumption.latest_days(consumptions, zoneId)

    descriptions = []
    for description in CONSUMPTION_SENSORS:
        day = days.get(description.series)
        if day is None:
            continue
        if description.mode is not None and not (
            {consumption.PEAK, consumption.OFFPEAK} <= day.modes
        ):
            continue
        if description.field == "cost":
            if day.currency is None:
                continue
            description = dataclasses.replace(
                description, native_unit_of_measurement=day.currency
            )
        descriptions.append(description)

    return descriptions


def consumption_sensors(config_entry: CozytouchConfigEntry) -> list:
    """The setup's daily readings, on the installation's device."""
    runtime = config_entry.runtime_data
    return [
        CozytouchConsumptionSensor(
            runtime.coordinator, runtime.account, config_entry, description
        )
        for description in consumption_descriptions(runtime.account.consumptions)
    ]


class CozytouchConsumptionSensor(CoordinatorEntity, SensorEntity):
    """The day so far on one consumption series, for the whole setup.

    TOTAL with the day's start as `last_reset`, which is what a daily bucket
    is ; the cost has no other state class it may take. See
    docs/decisions.md.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.TOTAL
    entity_description: ConsumptionDescription

    def __init__(
        self,
        coordinator,
        account,
        config_entry: CozytouchConfigEntry,
        description: ConsumptionDescription,
    ) -> None:
        """Initialize the consumption sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._account = account
        self._attr_unique_id = (
            f"{UNIQUE_ID_PREFIX}_{config_entry.entry_id}_consumption_{description.key}"
        )
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, config_entry.entry_id)},
            manufacturer="Atlantic",
            name=account.setup.get("name") or "Cozytouch",
            model="Installation",
        )

    _zoneId: int | None = None

    def _day(self) -> consumption.Day | None:
        return consumption.latest_days(self._account.consumptions, self._zoneId).get(
            self.entity_description.series
        )

    @property
    def available(self) -> bool:
        """Only while the latest answer still carries this series."""
        return super().available and self._day() is not None

    @property
    def native_value(self) -> float | None:
        """The day so far, whole or for one tariff period."""
        day = self._day()
        if day is None:
            return None

        description = self.entity_description
        if description.mode is None:
            return day.total(description.field)

        return day.of_mode(description.field, description.mode)

    @property
    def last_reset(self) -> datetime.datetime | None:
        """The start of the day the reading is for, as the API dates it."""
        day = self._day()
        if day is None:
            return None

        return datetime.datetime.fromtimestamp(day.date, tz=datetime.UTC)

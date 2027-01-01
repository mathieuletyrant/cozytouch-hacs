"""The sensors of the Magellan devices : readings, dates and consumption."""

from __future__ import annotations

from collections.abc import Callable
import datetime
from functools import partial
from typing import Any, NamedTuple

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
    UnitOfPressure,
    UnitOfSoundPressure,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
    UnitOfVolumeFlowRate,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from ..account import consumption
from ..account.const import UNIQUE_ID_PREFIX
from ..account.consumption_entities import (
    ConsumptionDescription,
    CozytouchConsumptionSensor,
    consumption_descriptions,
)
from ..account.entry import CozytouchConfigEntry
from . import readings
from .capability import describe_capability_value
from .const import JSON_ARRAY
from .entity import CapabilityEntity
from .hub import (
    CozytouchDeviceEntity,
    Hub,
    add_capability_entities,
    device_info_for,
    device_of,
)
from .infos import CapabilityInfos, CapabilityType


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add what each device reads, then what is known of it beside that."""
    add_capability_entities(config_entry, async_add_entities, SENSOR_BUILDERS)

    # No capability makes these two dates : one comes with all of them, the
    # other is the account's. Each only where there is one to show.
    for subentry_id, hub in config_entry.runtime_data.hubs.items():
        dates = [
            sensor(hub, subentry_id)
            for sensor, date in (
                (CozytouchLastUpdateSensor, hub.get_last_modification_date()),
                (CozytouchLastPollSensor, hub.get_last_poll()),
            )
            if date is not None
        ]
        if dates:
            async_add_entities(dates, True, config_subentry_id=subentry_id)

    # A room's own readings, under its device. The setup's are added by the
    # root platform.
    for subentry_id, consumed in zone_consumption_sensors(config_entry).items():
        async_add_entities(consumed, False, config_subentry_id=subentry_id)


class CozytouchSensor(CapabilityEntity, SensorEntity):
    """A capability shown as the device sends it, or as its row names it."""

    def __init__(
        self, coordinator: Hub, capability: CapabilityInfos, subentry_id: str
    ) -> None:
        """Keep the capability's own name for one no translation covers."""
        super().__init__(coordinator, capability, subentry_id)
        self.entity_description = SensorEntityDescription(
            key=f"capability_{capability.capabilityId}", name=capability.name
        )

    def _described(self) -> str | None:
        raw = self._reported()
        if raw is None or self._capability.get("value_type") == JSON_ARRAY:
            return None
        return describe_capability_value(self._capability.capabilityId, raw)

    @property
    def native_value(self) -> Any:
        """The row's word for the value, or the value where it has none."""
        if self._capability.get("value_type") == JSON_ARRAY:
            return "array"
        return self._reported() if (said := self._described()) is None else said

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The number behind the words, for whoever investigates a device."""
        return None if self._described() is None else {"raw": self._reported()}


class CozytouchDecodedSensor(CozytouchSensor):
    """A capability whose string is an encoding, read by one function of it."""

    def __init__(
        self,
        coordinator: Hub,
        capability: CapabilityInfos,
        subentry_id: str,
        decode: Callable[[CapabilityInfos, str | None], Any],
    ) -> None:
        """Initialize the sensor with the way its value reads."""
        super().__init__(coordinator, capability, subentry_id)
        self._decode = decode

    @property
    def native_value(self) -> Any:
        """The value decoded, None where it says nothing."""
        return self._decode(self._capability, self._reported())

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Nothing beside the state."""
        return None


class CozytouchAbsenceDateSensor(CozytouchDecodedSensor):
    """One end of the absence window, as text."""

    def __init__(
        self,
        coordinator: Hub,
        capability: CapabilityInfos,
        subentry_id: str,
        index: int,
    ) -> None:
        """Name the sensor after its end, since both share one capability."""
        super().__init__(
            coordinator,
            capability,
            subentry_id,
            lambda _, raw: readings.absence_bound(raw, index),
        )
        self._attr_unique_id = f"{subentry_id}_{index}"
        self._attr_translation_key = capability.timestamps[index].name
        self._attr_icon = capability.timestamps[index].icon


class Measure(NamedTuple):
    """How Home Assistant is told of a kind of quantity."""

    device_class: SensorDeviceClass | None
    state_class: SensorStateClass
    unit: str


class CozytouchMeasureSensor(CozytouchDecodedSensor):
    """A quantity in a unit, kept in the statistics.

    The unit is the kind's usual one unless the row states its own, since
    the vendor picks per capability -- kW on one power, W on the next.
    """

    def __init__(
        self,
        coordinator: Hub,
        capability: CapabilityInfos,
        subentry_id: str,
        measure: Measure,
    ) -> None:
        """Initialize the sensor as a quantity of this kind."""
        unit = capability.get("displayed_unit_of_measurement", measure.unit)
        # Every counter arrives in Wh, whatever unit its row shows it in.
        factor = 0.001 if unit == UnitOfEnergy.KILO_WATT_HOUR else 1.0
        super().__init__(
            coordinator,
            capability,
            subentry_id,
            lambda _, raw: readings.quantity(raw, factor),
        )
        self._attr_device_class = measure.device_class
        self._attr_state_class = measure.state_class
        self._attr_native_unit_of_measurement = unit


class CozytouchErrorCodeSensor(CozytouchSensor):
    """A fault-code capability, decoded to the codes that are active."""

    @property
    def native_value(self) -> str | None:
        """The active codes, or that there is none."""
        return readings.decode_error_code(self._reported())

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """What the vendor's table says about the codes that are active.

        Attributes rather than the state, which stays the code : a label runs
        past what a state may hold, and the state is what automations already
        match on. See docs/decisions.md.
        """
        described = self.coordinator.get_faults().get(
            self._capability.capabilityId
        )
        if not described:
            return None

        return {
            "error_label": "\n".join(fault["label"] for fault in described),
            "probable_cause": "\n".join(
                fault["cause"] for fault in described if fault["cause"]
            ),
            "repair_instructions": "\n".join(
                fault["repair"] for fault in described if fault["repair"]
            ),
        }


class _CozytouchDeviceTimestampSensor(CozytouchDeviceEntity, SensorEntity):
    """A diagnostic timestamp that answers for the whole device."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: Hub, subentry_id: str) -> None:
        """Initialize the timestamp sensor."""
        super().__init__(coordinator, subentry_id)
        # Not keyed on a capability id like every other entity here, because it
        # answers for all of them. The translation key is a name no capability
        # can take: capability.py only ever produces ids.
        self._attr_unique_id = (
            f"{UNIQUE_ID_PREFIX}_{subentry_id}_{self._attr_translation_key}"
        )


class CozytouchLastUpdateSensor(_CozytouchDeviceTimestampSensor):
    """When the device last changed any of the values it reports.

    Answers what a frozen reading cannot : is the hardware still reporting, or
    has it fallen off Atlantic's cloud ? A staleness threshold on top of this
    is deliberately not attempted. See docs/decisions.md.
    """

    _attr_translation_key = "last_device_update"

    @property
    def native_value(self) -> datetime.datetime | None:
        """The newest date the device reports, as an aware datetime.

        UTC, because an epoch is absolute -- which is what keeps this out of
        the double-offset trap the away-mode timestamp sensor is in.
        """
        epoch = self.coordinator.get_last_modification_date()
        if epoch is None:
            return None

        return datetime.datetime.fromtimestamp(epoch, tz=datetime.UTC)


class CozytouchLastPollSensor(_CozytouchDeviceTimestampSensor):
    """When the integration last fetched the account from the API.

    The other half of what `CozytouchLastUpdateSensor` answers : that one says
    when the hardware last changed a value, this one when anybody last asked.
    Per device though the date is the account's. See docs/decisions.md.
    """

    _attr_translation_key = "last_poll"

    @property
    def available(self) -> bool:
        """Available as long as a poll ever succeeded.

        Deliberately not the CoordinatorEntity reading. See docs/decisions.md.
        """
        return self.coordinator.get_last_poll() is not None

    @property
    def native_value(self) -> datetime.datetime | None:
        """When the account's setup view last answered, as an aware datetime."""
        return self.coordinator.get_last_poll()


def zone_consumption_sensors(config_entry: CozytouchConfigEntry) -> dict[str, list]:
    """A room's own readings, where the series name its zone : by subentry.

    Only for a zone one added device stands in. See docs/decisions.md.
    """
    runtime = config_entry.runtime_data
    metered = consumption.zones(runtime.account.consumptions)
    if not metered:
        return {}

    subentries: dict[int, list[str]] = {}
    for subentry_id in config_entry.subentries:
        device = device_of(runtime.hubs[subentry_id])
        if device is not None and device.get("zoneId") in metered:
            subentries.setdefault(device["zoneId"], []).append(subentry_id)

    return {
        found[0]: sensors
        for zoneId, found in subentries.items()
        if len(found) == 1
        and (sensors := _zone_sensors(config_entry, zoneId, found[0]))
    }


def _zone_sensors(
    config_entry: CozytouchConfigEntry, zoneId: int, subentry_id: str
) -> list:
    """One zone's readings, on the device of `subentry_id`."""
    runtime = config_entry.runtime_data
    return [
        CozytouchZoneConsumptionSensor(
            runtime.coordinator,
            runtime.account,
            config_entry,
            description,
            zoneId,
            runtime.hubs[subentry_id],
            subentry_id,
        )
        for description in consumption_descriptions(
            runtime.account.consumptions, zoneId
        )
    ]


class CozytouchZoneConsumptionSensor(CozytouchConsumptionSensor):
    """The day so far in one zone, on the device that stands in it."""

    def __init__(
        self,
        coordinator,
        account,
        config_entry: CozytouchConfigEntry,
        description: ConsumptionDescription,
        zoneId: int | None,
        hub: Hub,
        subentry_id: str,
    ) -> None:
        """Initialize the zone's consumption sensor."""
        super().__init__(coordinator, account, config_entry, description)
        self._zoneId = zoneId
        self._hub = hub
        self._subentry_id = subentry_id
        self._attr_unique_id = (
            f"{UNIQUE_ID_PREFIX}_{subentry_id}_consumption_{description.key}"
        )

    @property
    def device_info(self) -> DeviceInfo:
        """The device of the room, as its other entities declare it."""
        return device_info_for(self._hub, self._subentry_id)


def _absence(capability: CapabilityInfos, raw: str | None) -> str | None:
    """The absence's state, as the key its translation has."""
    return {
        capability.value_off: "off",
        capability.value_pending: "pending",
        capability.value_on: "on",
    }.get(raw)


def _on_off(capability: CapabilityInfos, raw: str | None) -> str:
    return "on" if raw == capability.get("value_on", "1") else "off"


def _absence_dates(
    coordinator: Hub, capability: CapabilityInfos, subentry_id: str
) -> list[CozytouchAbsenceDateSensor]:
    """The two ends of the absence window, which are one capability."""
    return [
        CozytouchAbsenceDateSensor(coordinator, capability, subentry_id, index)
        for index in range(len(capability.timestamps))
    ]


# What each type's string reads as, where it is not shown as it comes.
DECODERS: dict[CapabilityType, Callable[[CapabilityInfos, str | None], Any]] = {
    CapabilityType.SWITCH: _on_off,
    CapabilityType.BINARY: _on_off,
    CapabilityType.AWAY_MODE_SWITCH: _absence,
    CapabilityType.TIMEZONE: lambda _, raw: readings.utc_offset(raw),
    CapabilityType.PROG: lambda capability, raw: readings.setpoint_slots(
        capability.capabilityId, raw
    ),
    CapabilityType.PROGTIME: lambda _, raw: readings.time_ranges(raw),
}

# An instant value is a MEASUREMENT and a counter TOTAL_INCREASING ; a tank
# is VOLUME_STORAGE, not VOLUME ; a percentage has no device class. Home
# Assistant rejects or misreads the other pairs, and a unit its device class
# does not cover. See docs/decisions.md.
MEASURES = {
    CapabilityType.ENERGY: Measure(
        SensorDeviceClass.ENERGY,
        SensorStateClass.TOTAL_INCREASING,
        UnitOfEnergy.WATT_HOUR,
    ),
    CapabilityType.FLOW_RATE: Measure(
        SensorDeviceClass.VOLUME_FLOW_RATE,
        SensorStateClass.MEASUREMENT,
        UnitOfVolumeFlowRate.LITERS_PER_MINUTE,
    ),
    CapabilityType.PERCENTAGE: Measure(
        None, SensorStateClass.MEASUREMENT, PERCENTAGE
    ),
    CapabilityType.POWER: Measure(
        SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT, UnitOfPower.KILO_WATT
    ),
    CapabilityType.PRESSURE: Measure(
        SensorDeviceClass.PRESSURE, SensorStateClass.MEASUREMENT, UnitOfPressure.BAR
    ),
    CapabilityType.SIGNAL: Measure(
        SensorDeviceClass.SIGNAL_STRENGTH,
        SensorStateClass.MEASUREMENT,
        UnitOfSoundPressure.DECIBEL,
    ),
    CapabilityType.TEMPERATURE: Measure(
        SensorDeviceClass.TEMPERATURE,
        SensorStateClass.MEASUREMENT,
        UnitOfTemperature.CELSIUS,
    ),
    CapabilityType.TIME: Measure(
        SensorDeviceClass.DURATION, SensorStateClass.MEASUREMENT, UnitOfTime.MINUTES
    ),
    CapabilityType.VOLUME: Measure(
        SensorDeviceClass.VOLUME_STORAGE,
        SensorStateClass.MEASUREMENT,
        UnitOfVolume.LITERS,
    ),
    CapabilityType.WATER_CONSUMPTION: Measure(
        SensorDeviceClass.WATER,
        SensorStateClass.TOTAL_INCREASING,
        UnitOfVolume.LITERS,
    ),
}

SENSOR_BUILDERS: dict[CapabilityType, Callable] = {
    CapabilityType.STRING: CozytouchSensor,
    CapabilityType.SYSTEM_SERVICE: CozytouchSensor,
    CapabilityType.INT: CozytouchSensor,
    CapabilityType.CLIMATE: CozytouchSensor,
    **{
        kind: partial(CozytouchDecodedSensor, decode=decode)
        for kind, decode in DECODERS.items()
    },
    **{
        kind: partial(CozytouchMeasureSensor, measure=measure)
        for kind, measure in MEASURES.items()
    },
    CapabilityType.AWAY_MODE_TIMESTAMPS: _absence_dates,
    CapabilityType.ERROR_CODE: CozytouchErrorCodeSensor,
}

"""The numbers of the Magellan devices : setpoints and durations."""

from __future__ import annotations

import json

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfTemperature, UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from ..account.entry import CozytouchConfigEntry
from .entity import CapabilityEntity
from .hub import Hub, add_capability_entities
from .infos import CapabilityInfos, CapabilityType
from .writes import setpoint


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a number per capability that is set within a range."""
    add_capability_entities(
        config_entry,
        async_add_entities,
        {
            CapabilityType.TEMPERATURE_ADJUSTMENT_NUMBER: TemperatureAdjustmentNumber,
            CapabilityType.MINUTES_ADJUSTMENT_NUMBER: MinutesAdjustmentNumber,
            CapabilityType.LEVEL_SETPOINT_NUMBER: LevelSetpointNumber,
        },
    )


def clamp(value: float, lowest: float, highest: float) -> float:
    """`value` held between the two bounds, the lower one winning a tie."""
    return max(lowest, min(value, highest))


class CozytouchAdjustmentNumber(CapabilityEntity, NumberEntity):
    """A capability somebody can set, in whatever unit it is set in.

    A subclass says its unit, the range and step of a row that names none,
    and how a value is written. See docs/decisions.md.
    """

    _id_kind = "number_"
    _attr_mode = NumberMode.AUTO
    _usual_step: float
    _usual_highest: float

    def __init__(
        self, coordinator: Hub, capability: CapabilityInfos, subentry_id: str
    ) -> None:
        """Take the range from the row, then from the device."""
        super().__init__(coordinator, capability, subentry_id)
        self._attr_native_step = capability.get("step", self._usual_step)
        self._attr_native_min_value = capability.get("lowest_value", 0)
        self._attr_native_max_value = capability.get(
            "highest_value", self._usual_highest
        )
        self._read_bounds()

    def _read_bounds(self) -> None:
        """Take the range from the device, for the entities that have one."""

    def _within(self, value: float) -> float:
        return clamp(value, self._attr_native_min_value, self._attr_native_max_value)

    def _to_api(self, value: float) -> str:
        """What to send for the value somebody set."""
        return str(value)

    @property
    def native_value(self) -> float | None:
        """What the device holds, inside the range it is offered in."""
        reported = self._reported()
        return None if reported is None else self._within(float(reported))

    @callback
    def _handle_coordinator_update(self) -> None:
        """Follow a range that moves with the device."""
        self._read_bounds()
        super()._handle_coordinator_update()

    async def async_set_native_value(self, value: float) -> None:
        """Write the value, as a setpoint where the room runs a programme."""
        # A room setpoint under the programme overrides it, as the thermostat
        # does. See docs/decisions.md.
        plan = setpoint(
            self._capability,
            self._capability.capabilityId,
            self._to_api(self._within(value)),
            self.coordinator.get_capability_value,
        )
        await self.coordinator.write(plan.steps, plan.rule)


class TemperatureAdjustmentNumber(CozytouchAdjustmentNumber):
    """A temperature, in the range the device states where it states one."""

    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _usual_step = 0.5
    _usual_highest = 60.0

    def _stated(self, key: str) -> float | None:
        """The bound the capability wired under `key` reads, if it reads one."""
        if key not in self._capability:
            return None
        bound = self.coordinator.get_capability_value(self._capability[key], None)
        return float(bound) if bound else None

    def _read_bounds(self) -> None:
        """The only one of these whose range moves with the hardware."""
        if (lowest := self._stated("lowestValueCapabilityId")) is not None:
            self._attr_native_min_value = lowest
        if (highest := self._stated("highestValueCapabilityId")) is not None:
            self._attr_native_max_value = highest


# The levels of a lifestyle program. See docs/decisions.md (gduteil#228).
ABSENCE_LEVEL = 100196
PRESENCE_LEVEL = 100198
HIGHEST_ABSENCE = 19.0


def read_level(value) -> tuple[float, str] | None:
    """A level's `[temperature, off]` pair, None where it does not read."""
    try:
        temperature, off = json.loads(value)
        return float(temperature), str(off)
    except (TypeError, ValueError):
        return None


class LevelSetpointNumber(TemperatureAdjustmentNumber):
    """The setpoint of one level of a lifestyle program.

    Read and written as the app does : the pair whole, the temperature a
    number and the off flag a string. See docs/decisions.md (gduteil#228).
    """

    def _level(self, capabilityId: int) -> tuple[float, str] | None:
        return read_level(self.coordinator.get_capability_value(capabilityId, None))

    def _read_bounds(self) -> None:
        super()._read_bounds()
        if self._capability.capabilityId != ABSENCE_LEVEL:
            return
        if presence := self._level(PRESENCE_LEVEL):
            self._attr_native_max_value = max(
                self._attr_native_min_value,
                min(HIGHEST_ABSENCE, presence[0] - 1),
            )

    @property
    def native_value(self) -> float | None:
        """The level's temperature, unknown where its pair does not read."""
        level = self._level(self._capability.capabilityId)
        return level[0] if level else None

    async def async_set_native_value(self, value: float) -> None:
        """Write the pair, keeping the off flag the level reports."""
        temperature = clamp(
            value, self._attr_native_min_value, self._attr_native_max_value
        )
        level = self._level(self._capability.capabilityId)
        pair = [
            int(temperature) if temperature == int(temperature) else temperature,
            level[1] if level else "0",
        ]
        await self.coordinator.write(
            [(self._capability.capabilityId, json.dumps(pair, separators=(",", ":")))]
        )


class MinutesAdjustmentNumber(CozytouchAdjustmentNumber):
    """A duration in whole minutes."""

    _attr_device_class = None
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _usual_step = 1
    _usual_highest = 60

    def _to_api(self, value: float) -> str:
        return str(int(value))

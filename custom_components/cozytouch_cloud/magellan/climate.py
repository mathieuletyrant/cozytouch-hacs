"""The thermostats of the Magellan devices : rooms, zones and boilers."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.components.climate.const import (
    PRESET_ACTIVITY,
    PRESET_AWAY,
    PRESET_BOOST,
    PRESET_ECO,
    PRESET_NONE,
    SWING_ON,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import (
    ExtraStoredData,
    RestoredExtraData,
    RestoreEntity,
)

from ..account.entry import CozytouchConfigEntry
from . import writes
from .air import narrowed_modes
from .const import PRESET_BASIC, PRESET_FROST, PRESET_OVERRIDE, PRESET_PROG, SERVICE_OFF
from .entity import CapabilityEntity
from .hub import Hub, add_capability_entities
from .infos import CapabilityInfos, CapabilityType
from .writes import Rule

FAN_QUIET = "quiet"

# `supportedSystemOperatingMode`, the bitmask of the HVAC modes the unit was
# built with. See docs/decisions.md.
SUPPORTED_HVAC_MODES_CAPABILITY_ID = 100022

# see docs/decisions.md
_NATIVE_TEMPERATURES = hasattr(ClimateEntity, "native_current_temperature")


# The effective mode capability uses the same value scale as the requested mode,
# so it is read through the model's HVACModes and then translated. HVACMode.AUTO
# has no HVACAction counterpart on purpose: a system in auto is really heating,
# cooling or idle, and guessing which would be worse than reporting nothing.
HVAC_ACTIONS = {
    HVACMode.OFF: HVACAction.OFF,
    HVACMode.COOL: HVACAction.COOLING,
    HVACMode.HEAT: HVACAction.HEATING,
    HVACMode.DRY: HVACAction.DRYING,
    HVACMode.FAN_ONLY: HVACAction.FAN,
}


# The presets that are a switch of the device's own, in the order they are
# offered ; on together, the last one is what the room does.
SWITCHED_PRESETS = (
    ("activityCapabilityId", PRESET_ACTIVITY),
    ("ecoCapabilityId", PRESET_ECO),
    ("boostCapabilityId", PRESET_BOOST),
)

COOLING = (HVACMode.COOL, HVACMode.DRY)

# A fan or swing mode's ids, and the mode an on/off switch of its own is.
FAN = ("quietModeCapabilityId", FAN_QUIET, "fanModeCapabilityId")
SWING = ("swingOnCapabilityId", SWING_ON, "swingModeCapabilityId")


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a thermostat per capability that carries a mode."""
    add_capability_entities(
        config_entry,
        async_add_entities,
        {CapabilityType.CLIMATE: CozytouchClimate},
    )


class CozytouchClimate(CapabilityEntity, ClimateEntity, RestoreEntity):
    """A mode, the setpoint it goes with, and what the device adds to them.

    Only what the capability wires up is offered : each optional feature is
    the presence of its id, which the mapping decides.
    """

    _id_kind = "climate_"

    # Until the device states its own.
    _attr_min_temp = 0
    _attr_max_temp = 30
    _attr_target_temperature_step = 0.5

    _current: float | None = None
    _target: float | None = None

    if _NATIVE_TEMPERATURES:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def native_current_temperature(self) -> float | None:
            """The temperature of the room, or of the water."""
            return self._current

        @property
        def native_target_temperature(self) -> float | None:
            """The setpoint of the mode running."""
            return self._target

    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def current_temperature(self) -> float | None:
            """The temperature of the room, or of the water."""
            return self._current

        @property
        def target_temperature(self) -> float | None:
            """The setpoint of the mode running."""
            return self._target

    def __init__(
        self, coordinator: Hub, capability: CapabilityInfos, subentry_id: str
    ) -> None:
        """Offer what the model names and the device wires up."""
        super().__init__(coordinator, capability, subentry_id)
        self._modelInfos = coordinator.get_model_infos()
        self._attr_supported_features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.TURN_OFF
            | ClimateEntityFeature.TURN_ON
        )

        if step := self._read("stepCapabilityId", float):
            self._attr_target_temperature_step = step

        self._modes = narrowed_modes(
            self._modelInfos.HVACModes,
            coordinator.get_capability_value(SUPPORTED_HVAC_MODES_CAPABILITY_ID, None),
        )
        self._attr_hvac_modes = self._offered_modes()
        self._attr_hvac_mode = HVACMode.OFF

        if fanModes := self._offered("fanModes", FAN):
            self._attr_supported_features |= ClimateEntityFeature.FAN_MODE
            self._attr_fan_modes = fanModes
            self._attr_fan_mode = fanModes[0]

        if swingModes := self._offered("swingModes", SWING):
            self._attr_supported_features |= ClimateEntityFeature.SWING_MODE
            self._attr_swing_modes = swingModes
            self._attr_swing_mode = swingModes[0]

        self._configure_presets()

    def _read(self, key: str, cast: type) -> Any:
        """What the id wired under `key` reads, None where there is nothing.

        An id the cloud sends empty is nothing, as one not wired. See
        docs/decisions.md.
        """
        capabilityId = self._capability.get(key)
        if capabilityId is None:
            return None
        value = self.coordinator.get_capability_value(capabilityId)
        return None if value is None else cast(value)

    def _offered(self, table: str, ids: tuple[str, str, str]) -> list[str]:
        """The fan or swing modes of the model, for a device that has any."""
        switchKey, switched, modeKey = ids
        if modeKey not in self._capability or table not in self._modelInfos:
            return []
        offered = list(self._modelInfos[table].values())
        return [*offered, switched] if switchKey in self._capability else offered

    def _running(self, table: str, ids: tuple[str, str, str]) -> str | None:
        """The fan or swing mode running, its switch winning over the rest."""
        switchKey, switched, modeKey = ids
        if self._read(switchKey, int):
            return switched
        if (value := self._read(modeKey, int)) is None:
            return None
        return self._modelInfos[table].get(value)

    def _house_service(self) -> str | None:
        """What 102020 says the whole system runs, None where there is none."""
        system = self._capability.get("systemServiceCapabilityId")
        if system is None:
            return None
        value = self.coordinator.get_capability_value(system, None)
        return None if value is None else str(value)

    def _offered_modes(self) -> list[HVACMode]:
        """The whole table, or for a room of a system : off, and what it runs.

        The house's mode is the system select's ; the room only goes on or
        off, so its list follows 102020. See docs/decisions.md.
        """
        if "systemServiceCapabilityId" not in self._capability:
            return list(self._modes.values())

        modes = [HVACMode.OFF]
        house = self._house_service()
        if house is not None and house != SERVICE_OFF:
            running = self._modes.get(int(house))
            if running is not None and running != HVACMode.OFF:
                modes.append(running)
        return modes

    def _configure_presets(self) -> None:
        """List the presets, the way back to manual first."""
        wired = self._capability
        presets = [preset for key, preset in SWITCHED_PRESETS if key in wired]
        if presets:
            presets.insert(0, PRESET_NONE)

        if "progCapabilityId" in wired:
            # One way back to manual. See docs/decisions.md.
            presets = presets or [PRESET_BASIC]
            presets.append(PRESET_PROG)
            if "progOverrideCapabilityId" in wired:
                presets.append(PRESET_OVERRIDE)

        if "frostTemperatureCapabilityId" in wired:
            # Without a programme, "none" is the way out of frost protection.
            presets = [*(presets or [PRESET_NONE]), PRESET_FROST]

        # Away is shown, not chosen : it is listed while an absence is under
        # way, and the switch or the service sets it. See docs/decisions.md.
        if self.coordinator.reports_absence():
            presets = presets or [PRESET_NONE]

        self._presets_at_home = presets
        self._attr_preset_modes = list(presets)
        if presets:
            self._attr_supported_features |= ClimateEntityFeature.PRESET_MODE
            self._attr_preset_mode = presets[0]

    @callback
    def _handle_coordinator_update(self) -> None:
        """Read the device back, the mode first since the rest depends on it."""
        self._read_hvac_mode()
        self._read_hvac_action()
        self._read_temperatures()

        # Kept where the device says nothing of them.
        if fan_mode := self._running("fanModes", FAN):
            self._attr_fan_mode = fan_mode
        if swing_mode := self._running("swingModes", SWING):
            self._attr_swing_mode = swing_mode

        self._read_preset()
        super()._handle_coordinator_update()

    def _read_hvac_mode(self) -> None:
        """The mode asked for ; one the model does not name changes nothing."""
        if "systemServiceCapabilityId" in self._capability:
            self._attr_hvac_modes = self._offered_modes()

        asked = self._read("capabilityId", int)
        if asked is None:
            self._attr_hvac_mode = None
        elif asked in self._modelInfos.HVACModes:
            self._attr_hvac_mode = self._modelInfos.HVACModes[asked]

    def _read_hvac_action(self) -> None:
        """What the device does, which its mode alone does not say.

        On a zoned install the master picks the mode : a slave keeps its own
        request while running what the master imposes.
        """
        effective = self._read("hvacActionCapabilityId", int)
        if effective is not None:
            self._attr_hvac_action = HVAC_ACTIONS.get(
                self._modelInfos.HVACModes.get(effective)
            )

        # A radiator at its setpoint stays on, and idles.
        if (
            self._attr_hvac_action == HVACAction.HEATING
            and self._read("heatingActiveCapabilityId", int) == 0
        ):
            self._attr_hvac_action = HVACAction.IDLE

        # Air circulation reads back as an effective mode of 0, which is off,
        # while the unit blows air.
        if self._read("airCirculationCapabilityId", int) == 1:
            self._attr_hvac_action = HVACAction.FAN

        # An absence stops an air conditioner and leaves its mode as it was,
        # so the mode alone would read as running. See docs/decisions.md.
        if (
            self._attr_hvac_action is not None
            and self.coordinator.absence_under_way()
            and self.coordinator.is_air_conditioning()
        ):
            self._attr_hvac_action = HVACAction.OFF

    def _setpoint_key(self) -> str:
        """Where the setpoint of the mode running is, the cooling one apart."""
        cooling = self._attr_hvac_mode in COOLING
        if cooling and "targetCoolCapabilityId" in self._capability:
            return "targetCoolCapabilityId"
        return "targetCapabilityId"

    def _read_temperatures(self) -> None:
        """The setpoint, the temperature, and the range of the mode running."""
        idle = self._attr_hvac_mode in (HVACMode.OFF, HVACMode.FAN_ONLY)
        self._target = None if idle else self._read(self._setpoint_key(), float)

        # 103150 is not read here. See docs/decisions.md.
        self._current = self._read("currentValueCapabilityId", float)

        # Automatic mode has the cooling range, with the heating setpoint.
        cools = self._attr_hvac_mode in (*COOLING, HVACMode.AUTO)
        for attribute, coolKey, key in (
            (
                "_attr_min_temp",
                "lowestCoolValueCapabilityId",
                "lowestValueCapabilityId",
            ),
            (
                "_attr_max_temp",
                "highestCoolValueCapabilityId",
                "highestValueCapabilityId",
            ),
        ):
            bound = self._read(
                coolKey if cools and coolKey in self._capability else key, float
            )
            if bound is not None:
                setattr(self, attribute, bound)

    def _read_preset(self) -> None:
        """The preset running : a switch, the programme over it, then frost."""
        switched = {
            preset: value
            for key, preset in SWITCHED_PRESETS
            if (value := self._read(key, int)) is not None
        }
        if switched:
            on = [preset for preset, value in switched.items() if value == 1]
            self._attr_preset_mode = on[-1] if on else PRESET_NONE

        if "progCapabilityId" in self._capability:
            programme = self._read("progCapabilityId", int)
            if programme is None:
                self._attr_preset_mode = None
            elif programme:
                overridden = self._read("progOverrideCapabilityId", int) == 1
                self._attr_preset_mode = PRESET_OVERRIDE if overridden else PRESET_PROG
            elif PRESET_NONE not in self._attr_preset_modes:
                self._attr_preset_mode = PRESET_BASIC

        if "frostTemperatureCapabilityId" in self._capability:
            self._read_frost()

        if self._presets_at_home and self.coordinator.reports_absence():
            self._read_absence()

    def _read_absence(self) -> None:
        """Away while an absence is under way, and not in the list otherwise."""
        away = self.coordinator.absence_under_way()
        if away:
            self._attr_preset_mode = PRESET_AWAY
        elif self._attr_preset_mode == PRESET_AWAY:
            self._attr_preset_mode = self._presets_at_home[0]
        self._attr_preset_modes = [
            *self._presets_at_home,
            *([PRESET_AWAY] if away else []),
        ]

    async def _write_mode(self, asked: str, table: str, ids: tuple[str, str, str]):
        """Write a fan or swing mode, and turn off the switch beside it."""
        names = self._modelInfos.get(table, {})
        await self.coordinator.write(writes.mode(self._capability, names, asked, *ids))

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Write the setpoint of the mode running."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return

        # Under the programme this starts an override, and reads back
        # once, after every write : see docs/decisions.md.
        plan = writes.setpoint(
            self._capability,
            self._capability[self._setpoint_key()],
            str(temperature),
            self.coordinator.get_capability_value,
        )
        await self.coordinator.write(
            plan.steps,
            plan.rule,
            landed=self._show_override if plan.overrides else None,
        )

    @property
    def extra_restore_state_data(self) -> ExtraStoredData:
        """The manual setpoint to leave frost protection for."""
        return RestoredExtraData(
            {"setpoint_before_frost": getattr(self, "_setpoint_before_frost", None)}
        )

    async def async_added_to_hass(self) -> None:
        """Take back the setpoint remembered before the restart."""
        await super().async_added_to_hass()
        if last := await self.async_get_last_extra_data():
            self._restore_frost(last.as_dict())

    def _restore_frost(self, saved: dict) -> None:
        if getattr(self, "_setpoint_before_frost", None) is None:
            self._setpoint_before_frost = saved.get("setpoint_before_frost")

    def _frost_temperature(self) -> float | None:
        return self._read("frostTemperatureCapabilityId", float)

    def _read_frost(self) -> None:
        """Frost protection is a manual setpoint at the device's own value."""
        frost = self._frost_temperature()
        if frost is None or self._target is None:
            return

        manual = self._attr_preset_mode not in (PRESET_PROG, PRESET_OVERRIDE)
        if manual and self._target == frost:
            self._attr_preset_mode = PRESET_FROST
            return

        # Kept to go back to when frost protection is left : a manual setpoint
        # only, not the programme's, nor one read between our own writes.
        if (
            manual
            and not getattr(self, "_entering_frost", False)
            and self._target > frost
        ):
            self._setpoint_before_frost = self._target
        if self._attr_preset_mode == PRESET_FROST:
            self._attr_preset_mode = self._attr_preset_modes[0]

    async def _set_frost(self, frost: float) -> None:
        """Programme and override off, then the frost protection setpoint."""
        steps = writes.preset(
            self._capability, PRESET_BASIC, self.coordinator.get_capability_value
        )
        if self._attr_hvac_mode == HVACMode.OFF:
            steps += [
                (self._capability.capabilityId, str(value))
                for value, mode in self._modelInfos.HVACModes.items()
                if mode == HVACMode.HEAT
            ]
        steps.append((self._capability.targetCapabilityId, str(frost)))

        def show() -> None:
            self._attr_preset_mode = PRESET_FROST

        self._entering_frost = True
        try:
            await self.coordinator.write(steps, Rule.ALL, landed=show)
        finally:
            self._entering_frost = False

    def _show_override(self) -> None:
        self._attr_preset_mode = PRESET_OVERRIDE

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set hvac mode ; for a room of a system, only switch the room.

        The system's service is the select beside it. Here off writes the
        room's 7 at 0, and on writes into 7 the service the house runs, as the
        app's toggle does. See docs/decisions.md.
        """
        room = self._capability.capabilityId

        if "systemServiceCapabilityId" in self._capability:
            if hvac_mode == HVACMode.OFF:
                value = SERVICE_OFF
            else:
                value = self._house_service()
                if value is None or value == SERVICE_OFF:
                    raise HomeAssistantError(
                        "The whole system is stopped: pick its service first"
                    )
            await self.coordinator.write([(room, value)])
            return

        for value, mode in self._modelInfos.HVACModes.items():
            if mode == hvac_mode:
                await self.coordinator.write([(room, str(value))])
                return

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        """Write a speed, or the quiet mode."""
        await self._write_mode(fan_mode, "fanModes", FAN)

    async def async_set_swing_mode(self, swing_mode: str) -> None:
        """Write a position of the vane, or its sweep."""
        await self._write_mode(swing_mode, "swingModes", SWING)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Write what the preset means to each switch the room has."""
        if preset_mode == PRESET_AWAY:
            return

        if preset_mode == PRESET_FROST:
            if (frost := self._frost_temperature()) is not None:
                await self._set_frost(frost)
            return

        def show() -> None:
            self._attr_preset_mode = preset_mode

        steps = writes.preset(
            self._capability, preset_mode, self.coordinator.get_capability_value
        )
        # Leaving frost protection by hand puts back the setpoint read before
        # it, if one was ; the programme brings its own.
        if self._attr_preset_mode == PRESET_FROST and preset_mode != PRESET_PROG:
            previous = getattr(self, "_setpoint_before_frost", None)
            if previous is not None:
                steps.append((self._capability.targetCapabilityId, str(previous)))

        # Every write is attempted even after one is refused. See
        # docs/decisions.md.
        await self.coordinator.write(steps, Rule.ALL, landed=show)

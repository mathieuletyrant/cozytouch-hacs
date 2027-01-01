"""Climate entities Atlantic Cozytouch integration."""

from __future__ import annotations

import logging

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
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import (
    ExtraStoredData,
    RestoredExtraData,
    RestoreEntity,
)

from ..account.const import UNIQUE_ID_PREFIX
from ..account.entry import CozytouchConfigEntry
from . import writes
from .air import narrowed_modes
from .const import PRESET_BASIC, PRESET_FROST, PRESET_OVERRIDE, PRESET_PROG, SERVICE_OFF
from .hub import Hub, add_capability_entities
from .infos import CapabilityType
from .sensor import CozytouchSensor
from .writes import Rule

_LOGGER = logging.getLogger(__name__)

FAN_QUIET = "quiet"

# `supportedSystemOperatingMode`, the bitmask of the HVAC modes the unit was
# built with. See docs/decisions.md.
SUPPORTED_HVAC_MODES_CAPABILITY_ID = 100022

# see docs/decisions.md
_NATIVE_TEMPERATURES = hasattr(ClimateEntity, "native_current_temperature")


def _read(entity, key, cast):
    """A capability the entity wired up, cast ; None while the cloud sends none."""
    # see docs/decisions.md
    value = entity.coordinator.get_capability_value(getattr(entity._capability, key))
    return None if value is None else cast(value)


def _bound(entity, coolKey, key) -> float | None:
    """The setpoint bound in force : the cooling one while cooling, if any."""
    if (
        entity._attr_hvac_mode in (HVACMode.COOL, HVACMode.DRY, HVACMode.AUTO)
        and coolKey in entity._capability
    ):
        key = coolKey
    elif key not in entity._capability:
        return None
    return _read(entity, key, float)


def _read_mode(entity, overrideKey, override, modeKey, tableKey) -> str | None:
    """The fan or swing mode reported, the on/off override winning."""
    capability = entity._capability
    if overrideKey in capability and _read(entity, overrideKey, int):
        return override
    if modeKey in capability:
        value = _read(entity, modeKey, int)
        return getattr(entity._modelInfos, tableKey).get(value)
    return None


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


# config flow setup
async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up entry."""
    add_capability_entities(
        config_entry,
        async_add_entities,
        {CapabilityType.CLIMATE: CozytouchClimate},
    )


class CozytouchClimate(ClimateEntity, CozytouchSensor, RestoreEntity):
    """Climate class."""

    if _NATIVE_TEMPERATURES:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def native_current_temperature(self):
            """Return current temperature."""
            return self._current_value

        @property
        def native_target_temperature(self):
            """Return target temperature."""
            return self._native_value

    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS

        @property
        def current_temperature(self):
            """Return current temperature."""
            return self._current_value

        @property
        def target_temperature(self):
            """Return target temperature."""
            return self._native_value

    def __init__(
        self,
        capability,
        config_title: str,
        config_uniq_id: str,
        coordinator: Hub,
        name: str | None = None,
    ) -> None:
        """Initialize a climate entity."""
        capabilityId = capability.capabilityId
        super().__init__(
            coordinator=coordinator,
            capability=capability,
            config_title=config_title,
            config_uniq_id=config_uniq_id,
            attr_uniq_id=f"{UNIQUE_ID_PREFIX}_{config_uniq_id}_climate_{capabilityId!s}",
            name=name,
            translation_key=name,
        )

        self._modelInfos = self.coordinator.get_model_infos()

        self._native_value = 0
        self._current_value = None
        self._attr_target_temperature_step = 0.5
        # The device states its own setpoint granularity, so prefer it over the
        # hardcoded half degree when it reports one
        stepId = self._capability.get("stepCapabilityId", None)
        if stepId:
            step = self.coordinator.get_capability_value(stepId)
            if step is not None and float(step) > 0:
                self._attr_target_temperature_step = float(step)

        self._attr_min_temp = 0
        self._attr_max_temp = 30
        self._attr_supported_features = (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.TURN_OFF
            | ClimateEntityFeature.TURN_ON
        )

        self._modes = narrowed_modes(
            self._modelInfos.HVACModes,
            self.coordinator.get_capability_value(
                SUPPORTED_HVAC_MODES_CAPABILITY_ID, None
            ),
        )
        self._attr_hvac_modes = self._offered_modes()
        self._attr_hvac_mode = HVACMode.OFF

        # Fan modes
        if "fanModes" in self._modelInfos and "fanModeCapabilityId" in self._capability:
            self._attr_fan_modes = self._configure_modes(
                ClimateEntityFeature.FAN_MODE,
                self._modelInfos.fanModes,
                "quietModeCapabilityId",
                FAN_QUIET,
            )
            if self._attr_fan_modes:
                self._attr_fan_mode = self._attr_fan_modes[0]

        # Swing modes
        if (
            "swingModes" in self._modelInfos
            and "swingModeCapabilityId" in self._capability
        ):
            self._attr_swing_modes = self._configure_modes(
                ClimateEntityFeature.SWING_MODE,
                self._modelInfos.swingModes,
                "swingOnCapabilityId",
                SWING_ON,
            )
            if self._attr_swing_modes:
                self._attr_swing_mode = self._attr_swing_modes[0]

        # Presets
        self._configure_presets()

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

    def _configure_modes(self, feature, table, extraKey, extra) -> list[str]:
        self._attr_supported_features |= feature
        modes = list(table.values())
        if extraKey in self._capability:
            modes.append(extra)
        return modes

    def _configure_presets(self):
        self._attr_preset_modes = []
        if (
            "progCapabilityId" in self._capability
            or "activityCapabilityId" in self._capability
            or "ecoCapabilityId" in self._capability
            or "boostCapabilityId" in self._capability
        ):
            self._attr_supported_features |= ClimateEntityFeature.PRESET_MODE

        if (
            "activityCapabilityId" in self._capability
            or "ecoCapabilityId" in self._capability
            or "boostCapabilityId" in self._capability
        ):
            self._attr_preset_modes.append(PRESET_NONE)
            self._attr_preset_mode = PRESET_NONE

        if "activityCapabilityId" in self._capability:
            self._attr_preset_modes.append(PRESET_ACTIVITY)

        if "ecoCapabilityId" in self._capability:
            self._attr_preset_modes.append(PRESET_ECO)

        if "boostCapabilityId" in self._capability:
            self._attr_preset_modes.append(PRESET_BOOST)

        if "progCapabilityId" in self._capability:
            # One way back to manual. See docs/decisions.md.
            if PRESET_NONE not in self._attr_preset_modes:
                self._attr_preset_modes.append(PRESET_BASIC)
            self._attr_preset_modes.append(PRESET_PROG)

            if "progOverrideCapabilityId" in self._capability:
                self._attr_preset_modes.append(PRESET_OVERRIDE)

            if PRESET_NONE not in self._attr_preset_modes :
                self._attr_preset_mode = PRESET_BASIC

        if "frostTemperatureCapabilityId" in self._capability:
            self._attr_supported_features |= ClimateEntityFeature.PRESET_MODE
            # Without a programme, "none" is the way out of frost protection.
            if not self._attr_preset_modes:
                self._attr_preset_modes.append(PRESET_NONE)
                self._attr_preset_mode = PRESET_NONE
            self._attr_preset_modes.append(PRESET_FROST)

        # Away is shown, not chosen : it is listed while an absence is under
        # way, and the switch or the service sets it. See docs/decisions.md.
        self._presets_at_home = list(self._attr_preset_modes)
        if self.coordinator.reports_absence():
            self._attr_supported_features |= ClimateEntityFeature.PRESET_MODE
            if not self._presets_at_home:
                self._presets_at_home = [PRESET_NONE]
                self._attr_preset_modes = [PRESET_NONE]
                self._attr_preset_mode = PRESET_NONE

    @callback
    def _handle_coordinator_update(self) -> None:  # noqa: C901
        """Update the values from the hub.

        Over the complexity ceiling because a climate entity is the one place
        every capability the model wired up has to be read back: each block
        here is one optional feature, guarded by whether the device reported
        the id behind it.
        """
        # HVAC Mode
        if "systemServiceCapabilityId" in self._capability:
            self._attr_hvac_modes = self._offered_modes()
        HVACModes = self._modelInfos.HVACModes
        currentMode = _read(self, "capabilityId", int)
        if currentMode is None:
            self._attr_hvac_mode = None
        elif currentMode in HVACModes:
            self._attr_hvac_mode = HVACModes[currentMode]

        # Effective mode, which can differ from the requested one: on a zoned
        # install only the master picks the mode, so a slave keeps its own
        # request here while actually running whatever the master imposes.
        actionId = self._capability.get("hvacActionCapabilityId", None)
        if actionId:
            actionRaw = self.coordinator.get_capability_value(actionId)
            if actionRaw is not None:
                actionMode = HVACModes.get(int(actionRaw), None)
                self._attr_hvac_action = HVAC_ACTIONS.get(actionMode)

        # Which mode is running is not whether the element is drawing: a
        # radiator that has reached its setpoint stays on, and idles.
        activeId = self._capability.get("heatingActiveCapabilityId", None)
        if activeId and self._attr_hvac_action == HVACAction.HEATING:
            activeRaw = self.coordinator.get_capability_value(activeId)
            if activeRaw is not None and int(activeRaw) == 0:
                self._attr_hvac_action = HVACAction.IDLE

        # Air circulation reads back as mode 0 on the effective mode capability,
        # which would otherwise be reported as "off" while the unit blows air
        if self._air_circulation_active():
            self._attr_hvac_action = HVACAction.FAN

        # An absence stops an air conditioner and leaves its mode as it was,
        # so the mode alone would read as running. See docs/decisions.md.
        if (
            self._attr_hvac_action is not None
            and self.coordinator.absence_under_way()
            and self.coordinator.is_air_conditioning()
        ):
            self._attr_hvac_action = HVACAction.OFF

        # Target value
        if self._attr_hvac_mode in (
            HVACMode.OFF,
            HVACMode.FAN_ONLY
        ):
            self._native_value = None
        elif (
            self._attr_hvac_mode in (
                HVACMode.COOL,
                HVACMode.DRY )
            and "targetCoolCapabilityId" in self._capability
        ):
            self._native_value = _read(self, "targetCoolCapabilityId", float)
        else:
            self._native_value = _read(self, "targetCapabilityId", float)

        # Current value
        currentValueId = self._capability.get("currentValueCapabilityId", None)
        if currentValueId:
            # 103150 is not read here. See docs/decisions.md.
            self._current_value = _read(self, "currentValueCapabilityId", float)

        lowest = _bound(self, "lowestCoolValueCapabilityId", "lowestValueCapabilityId")
        if lowest is not None:
            self._attr_min_temp = lowest

        highest = _bound(
            self, "highestCoolValueCapabilityId", "highestValueCapabilityId"
        )
        if highest is not None:
            self._attr_max_temp = highest

        fanMode = _read_mode(
            self, "quietModeCapabilityId", FAN_QUIET, "fanModeCapabilityId", "fanModes"
        )
        if fanMode is not None:
            self._attr_fan_mode = fanMode

        swingMode = _read_mode(
            self, "swingOnCapabilityId", SWING_ON, "swingModeCapabilityId", "swingModes"
        )
        if swingMode is not None:
            self._attr_swing_mode = swingMode

        # Presets
        activityModeValue, ecoModeValue = 0, 0
        if "activityCapabilityId" in self._capability:
            activity = _read(self, "activityCapabilityId", int)
            activityModeValue = activity or 0
            if activity == 1:
                self._attr_preset_mode = PRESET_ACTIVITY
            elif activity is not None:
                self._attr_preset_mode = PRESET_NONE

        if "ecoCapabilityId" in self._capability:
            eco = _read(self, "ecoCapabilityId", int)
            ecoModeValue = eco or 0
            if eco == 1:
                self._attr_preset_mode = PRESET_ECO
            elif eco is not None and activityModeValue == 0:
                self._attr_preset_mode = PRESET_NONE

        if "boostCapabilityId" in self._capability:
            boost = _read(self, "boostCapabilityId", int)
            if boost == 1:
                self._attr_preset_mode = PRESET_BOOST
            elif boost is not None and activityModeValue == 0 and ecoModeValue == 0:
                self._attr_preset_mode = PRESET_NONE

        if "progCapabilityId" in self._capability:
            progModeValue = _read(self, "progCapabilityId", int)
            if progModeValue is None:
                self._attr_preset_mode = None
            elif progModeValue == 0:
                if PRESET_NONE not in self._attr_preset_modes :
                    self._attr_preset_mode = PRESET_BASIC
            elif "progOverrideCapabilityId" in self._capability:
                # In prog mode we can also be in override mode
                progOverrideValue = _read(self, "progOverrideCapabilityId", int)
                if progOverrideValue == 1:
                    self._attr_preset_mode = PRESET_OVERRIDE
                else:
                    self._attr_preset_mode = PRESET_PROG
            else:
                self._attr_preset_mode = PRESET_PROG

        if "frostTemperatureCapabilityId" in self._capability:
            self._read_frost()

        if self._presets_at_home and self.coordinator.reports_absence():
            if self.coordinator.absence_under_way():
                self._attr_preset_modes = [*self._presets_at_home, PRESET_AWAY]
                self._attr_preset_mode = PRESET_AWAY
            else:
                self._attr_preset_modes = list(self._presets_at_home)
                if self._attr_preset_mode == PRESET_AWAY:
                    self._attr_preset_mode = self._presets_at_home[0]

        self.async_write_ha_state()

    async def _write_mode(self, mode, overrideKey, override, modeKey, tableKey):
        await self.coordinator.write(
            writes.mode(
                self._capability,
                getattr(self._modelInfos, tableKey, {}),
                mode,
                overrideKey,
                override,
                modeKey,
            )
        )

    def _air_circulation_active(self) -> bool:
        """Tell whether air circulation is currently running."""
        capabilityId = self._capability.get("airCirculationCapabilityId", None)
        if not capabilityId:
            return False

        value = self.coordinator.get_capability_value(capabilityId)
        return value is not None and int(value) == 1

    async def async_set_temperature(self, **kwargs):
        """Set new target temperature."""
        temperature = kwargs.get("temperature")
        if temperature is not None:
            if (
                self._attr_hvac_mode in (
                    HVACMode.COOL,
                    HVACMode.DRY )
                and "targetCoolCapabilityId" in self._capability
            ):
                target = self._capability.targetCoolCapabilityId
            else:
                target = self._capability.targetCapabilityId

            # Under the programme this starts an override, and reads back
            # once, after every write : see docs/decisions.md.
            plan = writes.setpoint(
                self._capability,
                target,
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
        if "frostTemperatureCapabilityId" not in self._capability:
            return None
        return _read(self, "frostTemperatureCapabilityId", float)

    def _read_frost(self) -> None:
        """Frost protection is a manual setpoint at the device's own value."""
        frost = self._frost_temperature()
        if frost is None or self._native_value is None:
            return

        manual = self._attr_preset_mode not in (PRESET_PROG, PRESET_OVERRIDE)
        if manual and self._native_value == frost:
            self._attr_preset_mode = PRESET_FROST
            return

        # Kept to go back to when frost protection is left : a manual setpoint
        # only, not the programme's, nor one read between our own writes.
        if (
            manual
            and not getattr(self, "_entering_frost", False)
            and self._native_value > frost
        ):
            self._setpoint_before_frost = self._native_value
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

        HVACModes = self._modelInfos.HVACModes
        for mode in HVACModes:
            if HVACModes[mode] != hvac_mode:
                continue

            await self.coordinator.write([(room, str(mode))])
            break

    async def async_set_fan_mode(self, fan_mode) -> None:
        """Set new target fan mode."""
        await self._write_mode(
            fan_mode,
            "quietModeCapabilityId",
            FAN_QUIET,
            "fanModeCapabilityId",
            "fanModes",
        )

    async def async_set_swing_mode(self, swing_mode):
        """Set new target swing operation."""
        await self._write_mode(
            swing_mode,
            "swingOnCapabilityId",
            SWING_ON,
            "swingModeCapabilityId",
            "swingModes",
        )

    async def async_set_preset_mode(self, preset_mode):
        """Set new target preset mode."""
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
        # Leaving frost protection by hand puts a comfort setpoint back ; the
        # programme brings its own.
        if self._attr_preset_mode == PRESET_FROST and preset_mode != PRESET_PROG:
            previous = getattr(self, "_setpoint_before_frost", None)
            if previous is None:
                previous = self._attr_min_temp
            steps.append((self._capability.targetCapabilityId, str(previous)))

        # Every write is attempted even after one is refused. See
        # docs/decisions.md.
        await self.coordinator.write(steps, Rule.ALL, landed=show)

"""Which commands a change is, in the order the Cozytouch app sends them.

Nothing here talks to the server : each function answers the commands for
one device, and the names of the refreshes to ask for afterwards. See
docs/decisions.md.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .commands import Command
from .devices import commands, is_hot_water, is_zone, state

Step = tuple[Command, list[Any]]

HEATING = "Heating"
COOLING = "Cooling"

OPERATING_MODE = "io:PassAPCOperatingModeState"
DEROGATION = "core:DerogationOnOffState"

PROG = "internalScheduling"
COMFORT = "comfort"
ECO = "eco"
# What a zone control calls the mode a person sets the temperature in.
MANUAL = "manu"
AUTO = "auto"
AUTO_SWITCH = "core:HeatingCoolingAutoSwitchState"
SET_AUTO_SWITCH = Command.SET_HEATING_COOLING_AUTO_SWITCH

# Seconds the app waits before asking a device to read itself again.
REFRESH_DELAY = 1
ZONE_CONTROL_REFRESH_DELAY = 30
# What the app offers on the heat pump ; drying is declared and never offered.
OFFERED_OPERATING_MODES = ("stop", "heating", "cooling")

SIDES = {"heating": HEATING, "cooling": COOLING, "drying": COOLING}


class NotPossible(Exception):
    """The device is in no state to take this change."""


def is_zone_control(main: dict | None) -> bool:
    """Whether an appliance is a zone control, which the app drives apart."""
    return bool(main) and "ZoneControl" in (
        f"{main.get('controllableName')} {main.get('widget')}"
    )


def refresh_delay(main: dict | None) -> int:
    """How long after a change the refreshes go out."""
    return ZONE_CONTROL_REFRESH_DELAY if is_zone_control(main) else REFRESH_DELAY


def manual_mode(main: dict | None) -> str:
    """The mode a zone holds one setpoint in, by what drives it."""
    return MANUAL if is_zone_control(main) else COMFORT


def side(main: dict | None) -> str | None:
    """Whether the zones are heating or cooling, None with the system stopped."""
    return SIDES.get(state(main, OPERATING_MODE)) if main else None


def zone_is_on(zone: dict, main: dict | None) -> bool:
    """Whether a zone is asking for what the system is doing."""
    current = side(main)
    return current is not None and state(zone, f"core:{current}OnOffState") == "on"


def zone_mode(zone: dict, main: dict | None) -> str | None:
    """The zone's mode on the side the system is on."""
    current = side(main)
    return state(zone, f"io:PassAPC{current}ModeState") if current else None


def prog_is_available(zone: dict, main: dict | None) -> bool:
    """Whether the zone has a program on the side the system is on."""
    current = side(main)
    if current is None:
        return False
    return state(zone, f"io:{current}InternalSchedulingAvailabilityState") != (
        "unavailable"
    )


def _side(main: dict | None) -> str:
    current = side(main)
    if current is None:
        raise NotPossible("the system is stopped")
    return current


def _switch_on(zone: dict, current: str) -> list[Step]:
    if state(zone, f"core:{current}OnOffState") == "on":
        return []
    return [(Command(f"set{current}OnOffState"), ["on"])]


def zone_switch(zone: dict, main: dict | None, on: bool) -> list[Step]:
    """Turn a zone on or off, on the side the system is on."""
    return [(Command(f"set{_side(main)}OnOffState"), ["on" if on else "off"])]


def zone_set_mode(zone: dict, main: dict | None, mode: str) -> list[Step]:
    """Put a zone in a mode, turning it on if it is off."""
    current = _side(main)
    sequence: list[Step] = []
    if state(zone, DEROGATION) == "on":
        sequence.append((Command.SET_DEROGATION_ON_OFF_STATE, ["off"]))
    sequence += _switch_on(zone, current)
    if mode == COMFORT:
        mode = manual_mode(main)
    sequence.append((Command(f"setPassAPC{current}Mode"), [mode]))
    return sequence


def zone_set_temperature(
    zone: dict, main: dict | None, temperature: float, hours: int | None = None
) -> list[Step]:
    """The setpoint the zone's mode reads, or an override on a program.

    `hours` is how long an override started here lasts ; without it the
    device keeps the duration it holds.
    """
    current = _side(main)
    if state(zone, DEROGATION) == "on":
        return [(Command.SET_DEROGATED_TARGET_TEMPERATURE, [temperature])]

    mode = zone_mode(zone, main)
    manual = Command(f"set{current}TargetTemperature")
    if mode == MANUAL and manual in commands(zone):
        return [(manual, [temperature])]
    if mode in (MANUAL, COMFORT):
        return [(Command(f"setComfort{current}TargetTemperature"), [temperature])]
    if mode == ECO:
        return [(Command(f"setEco{current}TargetTemperature"), [temperature])]
    if mode == PROG:
        duration: list[Step] = (
            [(Command.SET_DEROGATION_TIME, [hours])] if hours else []
        )
        return [
            (Command.SET_DEROGATED_TARGET_TEMPERATURE, [temperature]),
            *duration,
            (Command.SET_DEROGATION_ON_OFF_STATE, ["on"]),
        ]
    raise NotPossible(f"no setpoint to write in mode {mode}")


def _declared(device: dict, names: list[Command]) -> list[Step]:
    known = commands(device)
    return [(name, []) for name in names if name in known]


def zone_refreshes(zone: dict, main: dict | None) -> list[Step]:
    """What the app asks a zone to read again after a change."""
    current = side(main)
    names = [
        Command.REFRESH_TARGET_TEMPERATURE,
        Command.REFRESH_DEROGATION_REMAINING_TIME,
    ]
    if current:
        names = [
            Command(f"refreshPassAPC{current}Mode"),
            Command(f"refreshPassAPC{current}Profile"),
            *names,
        ]
    return _declared(zone, names)


def hot_water_refreshes(tank: dict) -> list[Step]:
    """What a tank is asked to read again after a change."""
    return _declared(
        tank,
        [
            Command.REFRESH_DHW_ON_OFF_STATE,
            Command.REFRESH_PASS_APC_DHW_MODE,
            Command.REFRESH_PASS_APC_DHW_PROFILE,
            Command.REFRESH_COMFORT_TARGET_DHW_TEMPERATURE,
            Command.REFRESH_ECO_TARGET_DHW_TEMPERATURE,
            Command.REFRESH_TARGET_DHW_TEMPERATURE,
        ],
    )


# A water heater of its own : see docs/decisions.md, *A water heater on no
# heat pump*.
HEATER_MODE = "io:DHWModeState"
HEATER_TARGET = "core:TargetTemperatureState"
HEATER_FLAGS = "core:OperatingModeState"
HEATER_BOOST_DAYS = "core:BoostModeDurationState"
HEATER_AWAY = "io:AwayModeDurationState"
HEATER_AUTO = "autoMode"
HEATER_ECO = "manualEcoActive"
HEATER_MODES = (HEATER_AUTO, "manualEcoInactive", HEATER_ECO)
# Measured on one heater, by another integration.
HEATER_LOWEST, HEATER_HIGHEST, HEATER_HIGHEST_IN_ECO = 50, 62, 55
BOOST_DAYS = (1, 7)


def is_heater(device: dict) -> bool:
    """Whether a tank is a water heater of its own, with its own modes."""
    return is_hot_water(device) and state(device, HEATER_MODE) is not None


def heater_is_away(heater: dict) -> bool:
    """Whether an absence runs : the flag, unless the duration says over."""
    flags = state(heater, HEATER_FLAGS)
    on = isinstance(flags, dict) and flags.get("absence") == "on"
    return on and str(state(heater, HEATER_AWAY)) != "0"


def heater_is_boosted(heater: dict) -> bool:
    """Whether the heater is on its boost."""
    flags = state(heater, HEATER_FLAGS)
    return isinstance(flags, dict) and flags.get("relaunch") == "on"


def heater_takes_boost(heater: dict) -> bool:
    """Whether a water heater is boosted by a flag and a number of days."""
    return (
        is_heater(heater)
        and isinstance(state(heater, HEATER_FLAGS), dict)
        and {Command.SET_CURRENT_OPERATING_MODE, Command.SET_BOOST_MODE_DURATION}
        <= commands(heater)
    )


def heater_highest(heater: dict) -> int:
    """The highest setpoint the heater takes in the mode it is in."""
    in_eco = state(heater, HEATER_MODE) == HEATER_ECO
    return HEATER_HIGHEST_IN_ECO if in_eco else HEATER_HIGHEST


def _not_away(heater: dict) -> None:
    if heater_is_away(heater):
        raise NotPossible("an absence is running, and nothing else is taken")


def heater_set_mode(heater: dict, mode: str) -> list[Step]:
    """One of the heater's three modes."""
    _not_away(heater)
    return [(Command.SET_DHW_MODE, [mode])]


def heater_set_temperature(heater: dict, temperature: float) -> list[Step]:
    """The setpoint, whole degrees, which the automatic mode picks itself."""
    _not_away(heater)
    if state(heater, HEATER_MODE) == HEATER_AUTO:
        raise NotPossible("the automatic mode picks the temperature itself")
    highest = heater_highest(heater)
    if not HEATER_LOWEST <= temperature <= highest:
        raise NotPossible(
            f"this mode takes {HEATER_LOWEST} to {highest} degrees"
        )
    return [(Command.SET_TARGET_TEMPERATURE, [int(temperature)])]


def _flags(heater: dict, boosted: bool) -> dict[str, str]:
    """Both flags, as the command wants them, the absence as it stands."""
    return {
        "relaunch": "on" if boosted else "off",
        "absence": "on" if heater_is_away(heater) else "off",
    }


def heater_boost(heater: dict, on: bool, days: int | None = None) -> list[Step]:
    """Start the boost for some days, or end it."""
    if not on:
        return [(Command.SET_CURRENT_OPERATING_MODE, [_flags(heater, False)])]
    _not_away(heater)
    low, high = BOOST_DAYS
    return [
        (Command.SET_BOOST_MODE_DURATION, [min(max(days or low, low), high)]),
        (Command.SET_CURRENT_OPERATING_MODE, [_flags(heater, True)]),
    ]


def heater_refreshes(heater: dict) -> list[Step]:
    """What a water heater of its own is asked to read again."""
    return _declared(
        heater,
        [
            Command.REFRESH_DHW_MODE,
            Command.REFRESH_TARGET_TEMPERATURE,
            Command.REFRESH_BOOST_MODE_DURATION,
            Command.REFRESH_CURRENT_OPERATING_MODE,
        ],
    )


# A towel dryer : see docs/decisions.md, *A towel dryer on central heating*.
DRYER_MODE = "core:OperatingModeState"
DRYER_TARGET = "core:TargetTemperatureState"
DRYER_LEVEL = "io:TargetHeatingLevelState"
DRYER_FROST = 7
DRYER_TEMPORARY = "io:TowelDryerTemporaryStateState"
DRYER_MANUAL, DRYER_PROG, DRYER_OFF = "external", "internal", "standby"
DRYER_NORMAL, DRYER_BOOST, DRYER_DRYING = "permanentHeating", "boost", "drying"


def is_towel_dryer(device: dict) -> bool:
    """Whether a device is a towel dryer, by the command only one takes."""
    return Command.SET_TOWEL_DRYER_OPERATING_MODE in commands(device)


def dryer_on_central_heating(dryer: dict) -> bool:
    """Whether the boiler heats it, which leaves its own box the boost alone."""
    return (
        state(dryer, "io:WinterModeSupportedState") is True
        and state(dryer, "core:WinterModeState") == "on"
    )


def dryer_set_mode(dryer: dict, mode: str) -> list[Step]:
    """Manual, its program or off."""
    if dryer_on_central_heating(dryer):
        raise NotPossible("the central heating is driving it")
    return [(Command.SET_TOWEL_DRYER_OPERATING_MODE, [mode])]


def dryer_set_temporary(dryer: dict, temporary: str) -> list[Step]:
    """Start a boost or a drying, for the time the dryer holds, or end it."""
    if temporary == DRYER_DRYING and dryer_on_central_heating(dryer):
        raise NotPossible("the central heating is driving it")
    return [(Command.SET_TOWEL_DRYER_TEMPORARY_STATE, [temporary])]


def _dryer_eco(dryer: dict) -> float | None:
    """The setpoint its program holds outside the comfort periods."""
    target = state(dryer, DRYER_TARGET)
    lowering = state(dryer, "io:SetpointLoweringTemperatureInProgModeState")
    if target is None or lowering is None:
        return None
    return min(19.0, max(10.0, target - lowering))


def _dryer_in_eco(dryer: dict) -> bool:
    """Whether its program holds the eco setpoint now."""
    return (
        state(dryer, DRYER_MODE) == DRYER_PROG
        and state(dryer, DRYER_LEVEL) == "eco"
        and _dryer_eco(dryer) is not None
    )


def dryer_setpoint(dryer: dict) -> float | None:
    """The setpoint the app shows : on the program, the override or the eco."""
    target = state(dryer, DRYER_TARGET)
    if target is None or target <= DRYER_FROST or not _dryer_in_eco(dryer):
        return target
    return state(dryer, "core:DerogatedTargetTemperatureState") or _dryer_eco(dryer)


def dryer_set_temperature(dryer: dict, temperature: float) -> list[Step]:
    """The setpoint, or an override of the eco one its program holds."""
    if dryer_on_central_heating(dryer):
        raise NotPossible("the central heating is driving it")
    target = state(dryer, DRYER_TARGET)
    write = (Command.SET_TARGET_TEMPERATURE, [temperature])
    if target is not None and target <= DRYER_FROST:
        if temperature <= DRYER_FROST:
            return [write]
        return [
            (Command.CANCEL_HEATING_LEVEL, ["frostprotection"]),
            write,
            (Command.REFRESH_HEATING_LEVEL, []),
        ]
    if _dryer_in_eco(dryer):
        # 0 ends the override.
        override = 0.0 if temperature == _dryer_eco(dryer) else temperature
        return [(Command.SET_DEROGATED_TARGET_TEMPERATURE, [override])]
    return [write]


def dryer_refreshes(dryer: dict) -> list[Step]:
    """What a towel dryer is asked to read again after a change."""
    return _declared(
        dryer,
        [
            Command.REFRESH_OPERATING_MODE,
            Command.REFRESH_TARGET_TEMPERATURE,
            Command.REFRESH_DEROGATED_TARGET_TEMPERATURE,
            Command.REFRESH_EFFECTIVE_TEMPERATURE_SETPOINT,
            Command.REFRESH_TOWEL_DRYER_TEMPORARY_STATE,
            Command.REFRESH_BOOST_MODE_DURATION,
        ],
    )


def refreshes(device: dict, main: dict | None) -> list[Step]:
    """The refreshes that follow a change to a device, by what it is."""
    if is_towel_dryer(device):
        return dryer_refreshes(device)
    if is_heater(device):
        return heater_refreshes(device)
    if is_hot_water(device):
        return hot_water_refreshes(device)
    if is_zone(device):
        return zone_refreshes(device, main)
    return []


def has_auto(main: dict) -> bool:
    """Whether a zone control picks heating or cooling by itself on demand."""
    return (
        is_zone_control(main)
        and SET_AUTO_SWITCH in commands(main)
        and state(main, AUTO_SWITCH) is not None
    )


def operating_mode(main: dict) -> str | None:
    """The mode as the app reads it : auto while the switch is on."""
    mode = state(main, OPERATING_MODE)
    if has_auto(main) and state(main, AUTO_SWITCH) == "on" and mode != "stop":
        return AUTO
    return mode


def offered_operating_modes(main: dict) -> tuple[str, ...]:
    """What the app offers : drying and auto on a zone control alone."""
    if not is_zone_control(main):
        return OFFERED_OPERATING_MODES
    return (
        *OFFERED_OPERATING_MODES,
        "drying",
        *((AUTO,) if has_auto(main) else ()),
    )


def set_operating_mode(main: dict, mode: str) -> list[Step]:
    """The mode of an appliance ; a zone control's auto switch goes first."""
    sequence: list[Step] = []
    if SET_AUTO_SWITCH in commands(main) and is_zone_control(main):
        sequence.append((SET_AUTO_SWITCH, ["on" if mode == AUTO else "off"]))
    if mode == AUTO:
        return [*sequence, *_declared(main, [Command.REFRESH_OPERATING_MODE])]
    return [*sequence, (Command.SET_PASS_APC_OPERATING_MODE, [mode])]


def zones_refreshes(main: dict, mode: str) -> list[Step]:
    """What a zone control is asked about its zones after a mode change."""
    current = SIDES.get(mode)
    if current is None:
        return []
    return _declared(
        main,
        [
            Command(f"refreshZonesPassAPC{current}Profile"),
            Command.REFRESH_ZONES_TARGET_TEMPERATURE,
        ],
    )


def cooling_is_possible(zones: list[dict]) -> bool:
    """Whether any zone is plumbed for cooling ; yes when none says."""
    configurations = [state(zone, "core:ThermalConfigurationState") for zone in zones]
    known = [value for value in configurations if value]
    return not known or any(value != "heating" for value in known)


def _date(moment: datetime) -> dict[str, int]:
    return {
        "year": moment.year,
        "month": moment.month,
        "day": moment.day,
        "hour": moment.hour,
        "minute": moment.minute,
    }


def absence(main: dict, start: datetime, end: datetime) -> list[Step]:
    """An absence between two local times, on an appliance that dates one."""
    if state(main, "io:AbsenceSchedulingAvailabilityState") != "available":
        raise NotPossible("this appliance schedules no absence")
    if state(main, "io:AbsenceSchedulingModeState") != "dateScheduling":
        raise NotPossible("this appliance does not date its absences")
    return [
        (Command.SET_ABSENCE_START_DATE_TIME, [_date(start)]),
        (Command.SET_ABSENCE_END_DATE_TIME, [_date(end)]),
    ]


def cancel_absence(main: dict) -> list[Step]:
    """End the absence, running or still to come."""
    if state(main, "io:AbsenceSchedulingAvailabilityState") != "available":
        raise NotPossible("this appliance schedules no absence")
    return [(Command.CANCEL_ABSENCE, [])]

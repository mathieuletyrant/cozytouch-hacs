"""Which commands a change is, in the order the Cozytouch app sends them.

Nothing here talks to the server : each function answers the commands for
one device, and the names of the refreshes to ask for afterwards. See
docs/decisions.md.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .devices import commands, is_zone, state

Command = tuple[str, list[Any]]

HEATING = "Heating"
COOLING = "Cooling"

OPERATING_MODE = "io:PassAPCOperatingModeState"
DEROGATION = "core:DerogationOnOffState"

PROG = "internalScheduling"
COMFORT = "comfort"
# What a zone control calls the mode a person sets the temperature in.
MANUAL = "manu"
AUTO = "auto"
AUTO_SWITCH = "core:HeatingCoolingAutoSwitchState"
SET_AUTO_SWITCH = "setHeatingCoolingAutoSwitch"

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


def _switch_on(zone: dict, current: str) -> list[Command]:
    if state(zone, f"core:{current}OnOffState") == "on":
        return []
    return [(f"set{current}OnOffState", ["on"])]


def zone_switch(zone: dict, main: dict | None, on: bool) -> list[Command]:
    """Turn a zone on or off, on the side the system is on."""
    return [(f"set{_side(main)}OnOffState", ["on" if on else "off"])]


def zone_set_mode(zone: dict, main: dict | None, mode: str) -> list[Command]:
    """Put a zone on its program or on comfort, turning it on if it is off."""
    current = _side(main)
    sequence: list[Command] = []
    if state(zone, DEROGATION) == "on":
        sequence.append(("setDerogationOnOffState", ["off"]))
    sequence += _switch_on(zone, current)
    if mode == COMFORT:
        mode = manual_mode(main)
    sequence.append((f"setPassAPC{current}Mode", [mode]))
    return sequence


def zone_set_temperature(
    zone: dict, main: dict | None, temperature: float, hours: int | None = None
) -> list[Command]:
    """The setpoint the zone's mode reads, or an override on a program.

    `hours` is how long an override started here lasts ; without it the
    device keeps the duration it holds.
    """
    current = _side(main)
    if state(zone, DEROGATION) == "on":
        return [("setDerogatedTargetTemperature", [temperature])]

    mode = zone_mode(zone, main)
    if mode == MANUAL and f"set{current}TargetTemperature" in commands(zone):
        return [(f"set{current}TargetTemperature", [temperature])]
    if mode in (MANUAL, COMFORT):
        return [(f"setComfort{current}TargetTemperature", [temperature])]
    if mode == "eco":
        return [(f"setEco{current}TargetTemperature", [temperature])]
    if mode == PROG:
        duration: list[Command] = [("setDerogationTime", [hours])] if hours else []
        return [
            ("setDerogatedTargetTemperature", [temperature]),
            *duration,
            ("setDerogationOnOffState", ["on"]),
        ]
    raise NotPossible(f"no setpoint to write in mode {mode}")


def _declared(device: dict, names: list[str]) -> list[Command]:
    known = commands(device)
    return [(name, []) for name in names if name in known]


def zone_refreshes(zone: dict, main: dict | None) -> list[Command]:
    """What the app asks a zone to read again after a change."""
    current = side(main)
    names = ["refreshTargetTemperature", "refreshDerogationRemainingTime"]
    if current:
        names = [
            f"refreshPassAPC{current}Mode",
            f"refreshPassAPC{current}Profile",
            *names,
        ]
    return _declared(zone, names)


def hot_water_refreshes(tank: dict) -> list[Command]:
    """What a tank is asked to read again after a change."""
    return _declared(
        tank,
        [
            "refreshDHWOnOffState",
            "refreshPassAPCDHWMode",
            "refreshPassAPCDHWProfile",
            "refreshComfortTargetDHWTemperature",
            "refreshEcoTargetDHWTemperature",
            "refreshTargetDHWTemperature",
        ],
    )


def refreshes(device: dict, main: dict | None) -> list[Command]:
    """The refreshes that follow a change to a device, by what it is."""
    if device.get("uiClass") == "WaterHeatingSystem":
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


def set_operating_mode(main: dict, mode: str) -> list[Command]:
    """The mode of an appliance ; a zone control's auto switch goes first."""
    sequence: list[Command] = []
    if SET_AUTO_SWITCH in commands(main) and is_zone_control(main):
        sequence.append((SET_AUTO_SWITCH, ["on" if mode == AUTO else "off"]))
    if mode == AUTO:
        return [*sequence, *_declared(main, ["refreshOperatingMode"])]
    return [*sequence, ("setPassAPCOperatingMode", [mode])]


def zones_refreshes(main: dict, mode: str) -> list[Command]:
    """What a zone control is asked about its zones after a mode change."""
    current = SIDES.get(mode)
    if current is None:
        return []
    return _declared(
        main, [f"refreshZonesPassAPC{current}Profile", "refreshZonesTargetTemperature"]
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


def absence(main: dict, start: datetime, end: datetime) -> list[Command]:
    """An absence between two local times, on an appliance that dates one."""
    if state(main, "io:AbsenceSchedulingAvailabilityState") != "available":
        raise NotPossible("this appliance schedules no absence")
    if state(main, "io:AbsenceSchedulingModeState") != "dateScheduling":
        raise NotPossible("this appliance does not date its absences")
    return [
        ("setAbsenceStartDateTime", [_date(start)]),
        ("setAbsenceEndDateTime", [_date(end)]),
    ]


def cancel_absence(main: dict) -> list[Command]:
    """End the absence, running or still to come."""
    if state(main, "io:AbsenceSchedulingAvailabilityState") != "available":
        raise NotPossible("this appliance schedules no absence")
    return [("cancelAbsence", [])]

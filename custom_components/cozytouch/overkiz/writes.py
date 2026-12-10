"""Which commands a change is, in the order the Cozytouch app sends them.

Nothing here talks to the server : each function answers the commands for
one device, and the names of the refreshes to ask for afterwards. See
docs/decisions.md.
"""

from __future__ import annotations

from typing import Any

from .devices import commands, state

Command = tuple[str, list[Any]]

HEATING = "Heating"
COOLING = "Cooling"

OPERATING_MODE = "io:PassAPCOperatingModeState"
DEROGATION = "core:DerogationOnOffState"

PROG = "internalScheduling"
COMFORT = "comfort"
# What the app offers on the heat pump ; drying is declared and never offered.
OFFERED_OPERATING_MODES = ("stop", "heating", "cooling")

SIDES = {"heating": HEATING, "cooling": COOLING, "drying": COOLING}


class NotPossible(Exception):
    """The device is in no state to take this change."""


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
    sequence.append((f"setPassAPC{current}Mode", [mode]))
    return sequence


def zone_set_temperature(
    zone: dict, main: dict | None, temperature: float
) -> list[Command]:
    """The setpoint the zone's mode reads, or an override on a program."""
    current = _side(main)
    if state(zone, DEROGATION) == "on":
        return [("setDerogatedTargetTemperature", [temperature])]

    mode = zone_mode(zone, main)
    if mode in ("manu", COMFORT):
        return [(f"setComfort{current}TargetTemperature", [temperature])]
    if mode == "eco":
        return [(f"setEco{current}TargetTemperature", [temperature])]
    if mode == PROG:
        return [
            ("setDerogatedTargetTemperature", [temperature]),
            ("setDerogationOnOffState", ["on"]),
        ]
    raise NotPossible(f"no setpoint to write in mode {mode}")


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
    known = commands(zone)
    return [(name, []) for name in names if name in known]

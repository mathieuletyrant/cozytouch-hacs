"""Every command sent to an Overkiz device, in one place.

A command's name is never written anywhere else in this package : a module
names a member of `Command`, and `COMMANDS` says which device takes it,
with which parameters, and how we know. See docs/decisions.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Target(StrEnum):
    """Which part of an appliance a command is sent to."""

    MAIN = "main"
    ZONE = "zone"
    TANK = "tank"
    TOWEL_DRYER = "towel_dryer"


class Source(StrEnum):
    """How a command and its parameters are known."""

    # The Android app sends it, with these parameters.
    APP = "app"
    # Home Assistant's own overkiz integration sends it ; the app does not.
    OFFICIAL = "official"
    # A refresh with no parameter, sent where the device declares it.
    DECLARED = "declared"
    # Another integration sends it, and reports a device carrying it out.
    FORK = "fork"
    # Declared by a device and sent by nobody we read : parameters guessed.
    GUESS = "guess"


class Command(StrEnum):
    """The name of a command, as the server takes it."""

    # the heat pump, boiler or zone control itself
    SET_PASS_APC_OPERATING_MODE = "setPassAPCOperatingMode"
    SET_HEATING_COOLING_AUTO_SWITCH = "setHeatingCoolingAutoSwitch"
    REFRESH_OPERATING_MODE = "refreshOperatingMode"
    REFRESH_ZONES_PASS_APC_HEATING_PROFILE = "refreshZonesPassAPCHeatingProfile"
    REFRESH_ZONES_PASS_APC_COOLING_PROFILE = "refreshZonesPassAPCCoolingProfile"
    REFRESH_ZONES_TARGET_TEMPERATURE = "refreshZonesTargetTemperature"
    SET_ABSENCE_HEATING_TARGET_TEMPERATURE = "setAbsenceHeatingTargetTemperature"
    SET_ABSENCE_COOLING_TARGET_TEMPERATURE = "setAbsenceCoolingTargetTemperature"
    SET_ABSENCE_START_DATE_TIME = "setAbsenceStartDateTime"
    SET_ABSENCE_END_DATE_TIME = "setAbsenceEndDateTime"
    CANCEL_ABSENCE = "cancelAbsence"
    SET_TIME_PROGRAM_BY_ID = "setTimeProgramById"
    REFRESH_TIME_PROGRAM_BY_ID = "refreshTimeProgramById"

    # a zone
    SET_HEATING_ON_OFF_STATE = "setHeatingOnOffState"
    SET_COOLING_ON_OFF_STATE = "setCoolingOnOffState"
    SET_PASS_APC_HEATING_MODE = "setPassAPCHeatingMode"
    SET_PASS_APC_COOLING_MODE = "setPassAPCCoolingMode"
    SET_COMFORT_HEATING_TARGET_TEMPERATURE = "setComfortHeatingTargetTemperature"
    SET_COMFORT_COOLING_TARGET_TEMPERATURE = "setComfortCoolingTargetTemperature"
    SET_ECO_HEATING_TARGET_TEMPERATURE = "setEcoHeatingTargetTemperature"
    SET_ECO_COOLING_TARGET_TEMPERATURE = "setEcoCoolingTargetTemperature"
    SET_HEATING_TARGET_TEMPERATURE = "setHeatingTargetTemperature"
    SET_COOLING_TARGET_TEMPERATURE = "setCoolingTargetTemperature"
    SET_DEROGATED_TARGET_TEMPERATURE = "setDerogatedTargetTemperature"
    SET_DEROGATION_TIME = "setDerogationTime"
    SET_DEROGATION_ON_OFF_STATE = "setDerogationOnOffState"
    REFRESH_PASS_APC_HEATING_MODE = "refreshPassAPCHeatingMode"
    REFRESH_PASS_APC_COOLING_MODE = "refreshPassAPCCoolingMode"
    REFRESH_PASS_APC_HEATING_PROFILE = "refreshPassAPCHeatingProfile"
    REFRESH_PASS_APC_COOLING_PROFILE = "refreshPassAPCCoolingProfile"
    REFRESH_TARGET_TEMPERATURE = "refreshTargetTemperature"
    REFRESH_DEROGATION_REMAINING_TIME = "refreshDerogationRemainingTime"

    # the hot water tank
    SET_DHW_ON_OFF_STATE = "setDHWOnOffState"
    SET_BOOST_ON_OFF_STATE = "setBoostOnOffState"
    SET_PASS_APC_DHW_MODE = "setPassAPCDHWMode"
    SET_COMFORT_TARGET_DHW_TEMPERATURE = "setComfortTargetDHWTemperature"
    SET_ECO_TARGET_DHW_TEMPERATURE = "setEcoTargetDHWTemperature"
    REFRESH_DHW_ON_OFF_STATE = "refreshDHWOnOffState"
    REFRESH_PASS_APC_DHW_MODE = "refreshPassAPCDHWMode"
    REFRESH_PASS_APC_DHW_PROFILE = "refreshPassAPCDHWProfile"
    REFRESH_COMFORT_TARGET_DHW_TEMPERATURE = "refreshComfortTargetDHWTemperature"
    REFRESH_ECO_TARGET_DHW_TEMPERATURE = "refreshEcoTargetDHWTemperature"
    REFRESH_TARGET_DHW_TEMPERATURE = "refreshTargetDHWTemperature"

    # a water heater of its own, on no heat pump
    SET_DHW_MODE = "setDHWMode"
    SET_TARGET_TEMPERATURE = "setTargetTemperature"
    SET_BOOST_MODE_DURATION = "setBoostModeDuration"
    SET_CURRENT_OPERATING_MODE = "setCurrentOperatingMode"
    REFRESH_DHW_MODE = "refreshDHWMode"
    REFRESH_BOOST_MODE_DURATION = "refreshBoostModeDuration"
    REFRESH_CURRENT_OPERATING_MODE = "refreshCurrentOperatingMode"

    # a towel dryer, which also takes setTargetTemperature and
    # setDerogatedTargetTemperature
    SET_TOWEL_DRYER_OPERATING_MODE = "setTowelDryerOperatingMode"
    SET_TOWEL_DRYER_TEMPORARY_STATE = "setTowelDryerTemporaryState"
    REFRESH_DEROGATED_TARGET_TEMPERATURE = "refreshDerogatedTargetTemperature"
    CANCEL_HEATING_LEVEL = "cancelHeatingLevel"
    REFRESH_HEATING_LEVEL = "refreshHeatingLevel"
    REFRESH_TOWEL_DRYER_TEMPORARY_STATE = "refreshTowelDryerTemporaryState"
    REFRESH_EFFECTIVE_TEMPERATURE_SETPOINT = "refreshEffectiveTemperatureSetpoint"


@dataclass(frozen=True)
class Spec:
    """What is known of a command."""

    target: Target
    # The Python type of each parameter, in order.
    parameters: tuple[type, ...]
    source: Source


def _specs(
    target: Target, known: dict[Command, tuple[tuple[type, ...], Source]]
) -> dict[Command, Spec]:
    return {
        command: Spec(target, parameters, source)
        for command, (parameters, source) in known.items()
    }


COMMANDS: dict[Command, Spec] = {
    **_specs(
        Target.MAIN,
        {
            Command.SET_PASS_APC_OPERATING_MODE: ((str,), Source.APP),
            Command.SET_HEATING_COOLING_AUTO_SWITCH: ((str,), Source.APP),
            Command.REFRESH_OPERATING_MODE: ((), Source.APP),
            Command.REFRESH_ZONES_PASS_APC_HEATING_PROFILE: ((), Source.APP),
            Command.REFRESH_ZONES_PASS_APC_COOLING_PROFILE: ((), Source.APP),
            Command.REFRESH_ZONES_TARGET_TEMPERATURE: ((), Source.APP),
            Command.SET_ABSENCE_HEATING_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_ABSENCE_COOLING_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_ABSENCE_START_DATE_TIME: ((dict,), Source.APP),
            Command.SET_ABSENCE_END_DATE_TIME: ((dict,), Source.APP),
            Command.CANCEL_ABSENCE: ((), Source.APP),
            Command.SET_TIME_PROGRAM_BY_ID: ((str, list), Source.APP),
            Command.REFRESH_TIME_PROGRAM_BY_ID: ((str,), Source.GUESS),
        },
    ),
    **_specs(
        Target.ZONE,
        {
            Command.SET_HEATING_ON_OFF_STATE: ((str,), Source.APP),
            Command.SET_COOLING_ON_OFF_STATE: ((str,), Source.APP),
            Command.SET_PASS_APC_HEATING_MODE: ((str,), Source.APP),
            Command.SET_PASS_APC_COOLING_MODE: ((str,), Source.APP),
            Command.SET_COMFORT_HEATING_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_COMFORT_COOLING_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_ECO_HEATING_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_ECO_COOLING_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_HEATING_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_COOLING_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_DEROGATED_TARGET_TEMPERATURE: ((float,), Source.APP),
            Command.SET_DEROGATION_TIME: ((int,), Source.APP),
            Command.SET_DEROGATION_ON_OFF_STATE: ((str,), Source.APP),
            Command.REFRESH_PASS_APC_HEATING_MODE: ((), Source.APP),
            Command.REFRESH_PASS_APC_COOLING_MODE: ((), Source.APP),
            Command.REFRESH_PASS_APC_HEATING_PROFILE: ((), Source.APP),
            Command.REFRESH_PASS_APC_COOLING_PROFILE: ((), Source.APP),
            Command.REFRESH_TARGET_TEMPERATURE: ((), Source.APP),
            Command.REFRESH_DEROGATION_REMAINING_TIME: ((), Source.APP),
        },
    ),
    **_specs(
        Target.TANK,
        {
            Command.SET_DHW_ON_OFF_STATE: ((str,), Source.APP),
            Command.SET_BOOST_ON_OFF_STATE: ((str,), Source.APP),
            Command.SET_PASS_APC_DHW_MODE: ((str,), Source.APP),
            Command.SET_COMFORT_TARGET_DHW_TEMPERATURE: ((int,), Source.OFFICIAL),
            Command.SET_ECO_TARGET_DHW_TEMPERATURE: ((int,), Source.OFFICIAL),
            Command.REFRESH_DHW_ON_OFF_STATE: ((), Source.DECLARED),
            Command.REFRESH_PASS_APC_DHW_MODE: ((), Source.DECLARED),
            Command.REFRESH_PASS_APC_DHW_PROFILE: ((), Source.DECLARED),
            Command.REFRESH_COMFORT_TARGET_DHW_TEMPERATURE: ((), Source.DECLARED),
            Command.REFRESH_ECO_TARGET_DHW_TEMPERATURE: ((), Source.DECLARED),
            Command.REFRESH_TARGET_DHW_TEMPERATURE: ((), Source.DECLARED),
            Command.SET_DHW_MODE: ((str,), Source.OFFICIAL),
            Command.SET_TARGET_TEMPERATURE: ((int,), Source.FORK),
            Command.SET_BOOST_MODE_DURATION: ((int,), Source.OFFICIAL),
            Command.SET_CURRENT_OPERATING_MODE: ((dict,), Source.OFFICIAL),
            Command.REFRESH_DHW_MODE: ((), Source.DECLARED),
            Command.REFRESH_BOOST_MODE_DURATION: ((), Source.DECLARED),
            Command.REFRESH_CURRENT_OPERATING_MODE: ((), Source.DECLARED),
        },
    ),
    **_specs(
        Target.TOWEL_DRYER,
        {
            Command.SET_TOWEL_DRYER_OPERATING_MODE: ((str,), Source.APP),
            Command.SET_TOWEL_DRYER_TEMPORARY_STATE: ((str,), Source.APP),
            Command.CANCEL_HEATING_LEVEL: ((str,), Source.APP),
            Command.REFRESH_HEATING_LEVEL: ((), Source.APP),
            Command.REFRESH_DEROGATED_TARGET_TEMPERATURE: ((), Source.DECLARED),
            Command.REFRESH_TOWEL_DRYER_TEMPORARY_STATE: ((), Source.DECLARED),
            Command.REFRESH_EFFECTIVE_TEMPERATURE_SETPOINT: ((), Source.DECLARED),
        },
    ),
}

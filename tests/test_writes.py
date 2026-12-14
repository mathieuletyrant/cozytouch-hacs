"""Which capabilities a change writes, in what order.

`magellan/writes.py` answers the steps of a change without talking to the
cloud, so each case here is a room and what is asked of it, and the list is
what goes out. The order is the vendor app's where it was read (#237 :
override, setpoint, duration), and a slip in it shows on every device that
has the capability. What carries the steps out, and what a refusal does to
them, is `Hub.write` : see tests/test_write_execution.py.
"""

import pytest

from custom_components.cozytouch_cloud.magellan import writes
from custom_components.cozytouch_cloud.magellan.const import (
    PRESET_BASIC,
    PRESET_OVERRIDE,
    PRESET_PROG,
)
from custom_components.cozytouch_cloud.magellan.writes import Rule
from homeassistant.components.climate.const import (
    PRESET_ACTIVITY,
    PRESET_BOOST,
    PRESET_ECO,
    PRESET_NONE,
)

PROG = {
    "progCapabilityId": 50,
    "progOverrideCapabilityId": 51,
    "progOverrideTimeCapabilityId": 52,
    "progOverrideTotalTimeCapabilityId": 53,
}
ACTIVITY_AND_PROG = PROG | {"activityCapabilityId": 60}
SWITCHES = {
    "activityCapabilityId": 60,
    "ecoCapabilityId": 61,
    "boostCapabilityId": 62,
}


def reading(values):
    """A device reporting these ; a duration reads 60, anything else absent."""
    return lambda capabilityId, default="0": values.get(
        capabilityId, "60" if capabilityId == 53 else default
    )


ON_PROGRAMME = reading({50: "1", 51: "0"})
OVERRIDING = reading({50: "1", 51: "1"})
OFF_PROGRAMME = reading({50: "0", 51: "0"})


# --- a setpoint ---


def test_a_setpoint_under_the_programme_overrides_it():
    """The vendor app's order (#237) : override, setpoint, duration."""
    plan = writes.setpoint(PROG, 41, "23.0", ON_PROGRAMME)

    assert plan.steps == [(51, "1"), (41, "23.0"), (53, "60")]
    assert plan.overrides
    # The 157 POST timed out once on the #237 Sauter room and the whole
    # override was lost ; the app writes each step a second time (3.35.0).
    assert plan.rule is Rule.TWICE


@pytest.mark.parametrize(
    ("capability", "read"),
    [
        (PROG, OVERRIDING),
        (PROG, OFF_PROGRAMME),
        (PROG, reading({})),
        ({}, ON_PROGRAMME),
        ({"progCapabilityId": 50}, ON_PROGRAMME),
    ],
    ids=["overriding", "off-programme", "unreported", "no-programme", "no-override"],
)
def test_any_other_setpoint_is_written_alone(capability, read):
    plan = writes.setpoint(capability, 40, "20.5", read)

    assert plan.steps == [(40, "20.5")]
    assert not plan.overrides
    assert plan.rule is Rule.STOP


def test_an_override_without_a_duration_writes_none():
    capability = {"progCapabilityId": 50, "progOverrideCapabilityId": 51}

    assert writes.setpoint(capability, 41, "23.0", ON_PROGRAMME).steps == [
        (51, "1"),
        (41, "23.0"),
    ]


def test_a_duration_the_device_does_not_report_is_not_written():
    def read(capabilityId, default="0"):
        return {50: "1", 51: "0"}.get(capabilityId, default)

    assert writes.setpoint(PROG, 41, "23.0", read).steps == [(51, "1"), (41, "23.0")]


# --- a fan or swing mode ---

FAN = {"quietModeCapabilityId": 30, "fanModeCapabilityId": 31}
FAN_MODES = {1: "low", 3: "high"}


def fan_mode(capability, asked):
    return writes.mode(
        capability,
        FAN_MODES,
        asked,
        "quietModeCapabilityId",
        "quiet",
        "fanModeCapabilityId",
    )


@pytest.mark.parametrize(
    ("capability", "asked", "steps"),
    [
        # A speed switches quiet off, then is written.
        (FAN, "high", [(30, "0"), (31, "3")]),
        # Quiet is its own capability, and nothing else moves.
        (FAN, "quiet", [(30, "1")]),
        ({"fanModeCapabilityId": 31}, "low", [(31, "1")]),
        # A speed the table does not name still leaves quiet.
        (FAN, "turbo", [(30, "0")]),
        ({"quietModeCapabilityId": 30}, "low", []),
        ({}, "low", []),
    ],
    ids=["speed", "quiet", "no-quiet", "unnamed", "quiet-alone", "neither"],
)
def test_a_mode_beside_its_switch(capability, asked, steps):
    assert fan_mode(capability, asked) == steps


# --- a preset ---


@pytest.mark.parametrize(
    ("capability", "asked", "read", "steps"),
    [
        (PROG, PRESET_OVERRIDE, ON_PROGRAMME, [(51, "1"), (53, "60")]),
        (PROG, PRESET_PROG, OVERRIDING, [(50, "1"), (51, "0")]),
        (PROG, PRESET_BASIC, ON_PROGRAMME, [(50, "0"), (51, "0")]),
        # #237 : "none" left the programme running on a Sauter heater.
        (
            ACTIVITY_AND_PROG,
            PRESET_NONE,
            ON_PROGRAMME,
            [(60, "0"), (50, "0"), (51, "0")],
        ),
        # #237, on the beta : a programme at 1 reads back as prog whatever
        # activity says, so activity leaves it too.
        (
            ACTIVITY_AND_PROG,
            PRESET_ACTIVITY,
            ON_PROGRAMME,
            [(60, "1"), (50, "0"), (51, "0")],
        ),
        (SWITCHES, PRESET_ECO, reading({}), [(61, "1")]),
        (SWITCHES, PRESET_BOOST, reading({}), [(62, "1")]),
        (SWITCHES, PRESET_NONE, reading({}), [(60, "0"), (61, "0"), (62, "0")]),
        (SWITCHES, PRESET_ACTIVITY, reading({}), [(60, "1"), (61, "0"), (62, "0")]),
        ({}, PRESET_ECO, reading({}), []),
    ],
    ids=[
        "override",
        "back-to-prog",
        "basic",
        "none",
        "activity",
        "eco",
        "boost",
        "none-switches",
        "activity-switches",
        "nothing",
    ],
)
def test_a_preset_sets_each_switch_the_room_has(capability, asked, read, steps):
    assert writes.preset(capability, asked, read) == steps


@pytest.mark.parametrize(
    "asked",
    [PRESET_PROG, PRESET_BASIC, PRESET_NONE, PRESET_ACTIVITY, PRESET_OVERRIDE],
)
def test_no_preset_writes_the_override_s_remaining_time(asked):
    """159 is read-only : the Sauter rooms of #237 answer 403 to it, every
    time, and the catalogue gives it accessType 3.
    """
    steps = writes.preset(ACTIVITY_AND_PROG, asked, OVERRIDING)

    assert all(capabilityId != 52 for capabilityId, _ in steps)


def test_an_override_without_both_durations_writes_no_duration():
    capability = PROG | {"progOverrideTimeCapabilityId": None}

    assert writes.preset(capability, PRESET_OVERRIDE, ON_PROGRAMME) == [(51, "1")]


# --- a fan's speed ---


@pytest.mark.parametrize(
    ("speed", "running", "steps"),
    [
        ((102004, "3"), True, [(102004, "3")]),
        # The speed first : a fan started first would run at its old one.
        ((102004, "3"), False, [(102004, "3"), (102024, "1")]),
        (None, False, [(102024, "1")]),
        (None, True, []),
    ],
    ids=["running", "stopped", "no-speeds", "no-speeds-running"],
)
def test_a_speed_starts_a_fan_that_is_stopped(speed, running, steps):
    assert writes.fan_speed(speed, (102024, "1"), running) == steps

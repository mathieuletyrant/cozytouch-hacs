"""Frost protection as a preset, on a heater that states its temperature.

103199 sits under the adjustment range (160), so the stepper cannot reach it.
The values are those of a radiator behind a CozyBox : 7 under a 12-28 range.
"""

import asyncio

from test_hvac_action import entity

from custom_components.cozytouch_cloud.magellan.climate import CozytouchClimate
from homeassistant.components.climate import HVACMode

ROOM = {7: "4", 40: "19.0", 184: "0", 157: "0", 103199: "7.0"}


def room(values, mode="basic"):
    fake = entity(
        values,
        frostTemperatureCapabilityId=103199,
        progCapabilityId=184,
        progOverrideCapabilityId=157,
    )
    fake._attr_preset_modes = ["basic", "prog", "override", "frost_protection"]
    fake._attr_preset_mode = mode
    for name in ("_frost_temperature", "_read_frost", "_set_frost", "_restore_frost"):
        setattr(fake, name, getattr(CozytouchClimate, name).__get__(fake))
    written = []

    async def write(steps, rule=None, landed=None):
        written.extend(steps)

    fake.coordinator.write = write
    fake._attr_min_temp = 12.0
    return fake, written


def test_a_manual_setpoint_at_the_frost_temperature_reads_as_the_preset():
    fake, _ = room(ROOM | {40: "7"})
    CozytouchClimate._handle_coordinator_update(fake)
    assert fake._attr_preset_mode == "frost_protection"


def test_another_setpoint_does_not():
    fake, _ = room(ROOM)
    CozytouchClimate._handle_coordinator_update(fake)
    assert fake._attr_preset_mode == "basic"


def test_choosing_it_writes_the_programme_off_then_the_setpoint():
    fake, written = room(ROOM)
    CozytouchClimate._handle_coordinator_update(fake)
    asyncio.run(CozytouchClimate.async_set_preset_mode(fake, "frost_protection"))
    assert written == [(184, "0"), (157, "0"), (40, "7.0")]


def test_a_room_switched_off_is_switched_on_too():
    fake, written = room(ROOM | {7: "0"})
    fake._attr_hvac_mode = HVACMode.OFF
    asyncio.run(CozytouchClimate.async_set_preset_mode(fake, "frost_protection"))
    assert written == [(184, "0"), (157, "0"), (7, "4"), (40, "7.0")]


def test_leaving_it_puts_the_previous_setpoint_back():
    values = dict(ROOM)
    fake, written = room(values)
    CozytouchClimate._handle_coordinator_update(fake)
    values[40] = "7"
    CozytouchClimate._handle_coordinator_update(fake)
    asyncio.run(CozytouchClimate.async_set_preset_mode(fake, "basic"))
    assert written[-1] == (40, "19.0")


def test_with_nothing_remembered_it_leaves_for_the_lowest_setpoint():
    fake, written = room(ROOM | {40: "7"})
    CozytouchClimate._handle_coordinator_update(fake)
    asyncio.run(CozytouchClimate.async_set_preset_mode(fake, "basic"))
    assert written[-1] == (40, "12.0")


def test_the_programme_brings_its_own_setpoint():
    fake, written = room(ROOM | {40: "7"})
    CozytouchClimate._handle_coordinator_update(fake)
    asyncio.run(CozytouchClimate.async_set_preset_mode(fake, "prog"))
    assert all(capabilityId != 40 for capabilityId, _ in written)


def test_the_programmes_setpoint_is_not_remembered():
    """Prog, then frost protection, then basic : the manual setpoint is back."""
    values = dict(ROOM)
    fake, written = room(values)
    CozytouchClimate._handle_coordinator_update(fake)

    values |= {184: "1", 40: "17.0"}
    CozytouchClimate._handle_coordinator_update(fake)
    assert fake._attr_preset_mode == "prog"

    values |= {184: "0", 40: "7"}
    CozytouchClimate._handle_coordinator_update(fake)
    asyncio.run(CozytouchClimate.async_set_preset_mode(fake, "basic"))

    assert written[-1] == (40, "19.0")


def test_a_reading_between_two_writes_is_not_remembered():
    """Programme off lands before the setpoint : 40 still holds the programme's."""
    values = dict(ROOM)
    fake, _ = room(values)
    CozytouchClimate._handle_coordinator_update(fake)
    values |= {184: "1", 40: "17.0"}
    CozytouchClimate._handle_coordinator_update(fake)

    async def write(steps, rule=None, landed=None):
        for capabilityId, value in steps:
            values[capabilityId] = value
            CozytouchClimate._handle_coordinator_update(fake)

    fake.coordinator.write = write
    asyncio.run(CozytouchClimate.async_set_preset_mode(fake, "frost_protection"))

    assert fake._setpoint_before_frost == 19.0


def test_the_remembered_setpoint_survives_a_restart():
    fake, _ = room(ROOM)
    CozytouchClimate._handle_coordinator_update(fake)
    saved = CozytouchClimate.extra_restore_state_data.fget(fake).as_dict()

    restarted, written = room(ROOM | {40: "7"})
    restarted._restore_frost(saved)
    CozytouchClimate._handle_coordinator_update(restarted)
    asyncio.run(CozytouchClimate.async_set_preset_mode(restarted, "basic"))

    assert written[-1] == (40, "19.0")


def test_a_reading_made_since_the_start_wins_over_the_saved_one():
    fake, _ = room(ROOM | {40: "21.0"})
    CozytouchClimate._handle_coordinator_update(fake)

    fake._restore_frost({"setpoint_before_frost": 19.0})

    assert fake._setpoint_before_frost == 21.0

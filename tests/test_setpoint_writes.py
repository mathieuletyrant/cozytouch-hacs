"""What a setpoint or preset change from Home Assistant writes, and when it reads back.

A setpoint typed while the room follows its programme has to leave the
programme first : the override, the setpoint, then the override's
duration, in the vendor app's order (#237). The read-back comes once, after
all of them. A read between them lands while the cloud
still holds the programme's setpoint, publishes it, and the debouncer holds
the second read back for its cooldown -- the dial jumps back to the old value
for about ten seconds before settling (Navizone room, 2026-10-03). The
entities are driven unbound against a stand-in, the way test_mode_writes.py
drives the fan and swing.
"""

import asyncio
from functools import partial
from types import SimpleNamespace

import pytest

from custom_components.cozytouch_cloud.magellan.climate import (
    PRESET_ACTIVITY,
    PRESET_BASIC,
    PRESET_OVERRIDE,
    PRESET_PROG,
    CozytouchClimate,
)
from custom_components.cozytouch_cloud.magellan.hub import Hub
from custom_components.cozytouch_cloud.magellan.infos import CapabilityInfos
from homeassistant.components.climate import PRESET_NONE, ClimateEntityFeature, HVACMode
from homeassistant.exceptions import HomeAssistantError

PROG = {
    "capabilityId": 7,
    "targetCapabilityId": 40,
    "targetCoolCapabilityId": 41,
    "progCapabilityId": 50,
    "progOverrideCapabilityId": 51,
    "progOverrideTimeCapabilityId": 52,
    "progOverrideTotalTimeCapabilityId": 53,
}


def climate(preset, hvac_mode=HVACMode.COOL):
    capability = CapabilityInfos()
    for key, value in PROG.items():
        capability[key] = value

    writes = []

    async def set_capability_value(capabilityId, value):
        writes.append((capabilityId, value))

    async def async_request_refresh():
        writes.append("refresh")

    # The programme (50) and its override (51) read as the preset says ;
    # every duration reads 60.
    values = {
        50: "1" if preset in (PRESET_PROG, PRESET_OVERRIDE) else "0",
        51: "1" if preset == PRESET_OVERRIDE else "0",
    }
    coordinator = SimpleNamespace(
        set_capability_value=set_capability_value,
        async_request_refresh=async_request_refresh,
        get_capability_value=lambda capabilityId, default="0": values.get(
            capabilityId, "60"
        ),
    )
    coordinator.set_setpoint = partial(Hub.set_setpoint, coordinator)
    coordinator._write_twice = partial(Hub._write_twice, coordinator)

    fake = SimpleNamespace(
        _capability=capability,
        _attr_preset_mode=preset,
        _attr_hvac_mode=hvac_mode,
        coordinator=coordinator,
    )
    fake._write_preset = partial(CozytouchClimate._write_preset, fake)
    fake.async_set_preset_mode = partial(
        CozytouchClimate.async_set_preset_mode, fake
    )
    return fake, writes


def run(coroutine):
    asyncio.run(coroutine)


def test_a_setpoint_under_the_programme_overrides_it_then_reads_back_once():
    fake, writes = climate(PRESET_PROG)

    run(CozytouchClimate.async_set_temperature(fake, temperature=23.0))

    # The vendor app's order (#237) : override, setpoint, duration.
    assert writes == [(51, "1"), (41, "23.0"), (53, "60"), "refresh"]
    assert fake._attr_preset_mode == PRESET_OVERRIDE


def refusing(fake, writes, times):
    """Refuse the override (51) the first `times` times it is written."""
    record = fake.coordinator.set_capability_value
    left = [times]

    async def refuse(capabilityId, value):
        await record(capabilityId, value)
        if capabilityId == 51 and left[0]:
            left[0] -= 1
            raise HomeAssistantError("not carried out")

    fake.coordinator.set_capability_value = refuse


def test_an_override_write_that_fails_once_is_written_again():
    """The 157 POST timed out once on the #237 Sauter room and the whole
    override was lost. The app writes each step a second time (3.35.0,
    `IDerogationFeature`).
    """
    fake, writes = climate(PRESET_PROG)
    refusing(fake, writes, 1)

    run(CozytouchClimate.async_set_temperature(fake, temperature=23.0))

    assert writes == [(51, "1"), (51, "1"), (41, "23.0"), (53, "60"), "refresh"]
    assert fake._attr_preset_mode == PRESET_OVERRIDE


def test_an_override_write_that_fails_twice_stops_the_sequence():
    """As in the app : past the second try, the setpoint and duration are
    not written over a programme that never left.
    """
    fake, writes = climate(PRESET_PROG)
    refusing(fake, writes, 2)

    with pytest.raises(HomeAssistantError, match="not carried out"):
        run(CozytouchClimate.async_set_temperature(fake, temperature=23.0))

    assert writes == [(51, "1"), (51, "1")]


def test_a_setpoint_already_overriding_writes_the_setpoint_alone():
    fake, writes = climate(PRESET_OVERRIDE)

    run(CozytouchClimate.async_set_temperature(fake, temperature=23.0))

    assert writes == [(41, "23.0"), "refresh"]


def test_a_heating_setpoint_goes_to_the_shared_target():
    fake, writes = climate(PRESET_BASIC, hvac_mode=HVACMode.HEAT)

    run(CozytouchClimate.async_set_temperature(fake, temperature=20.5))

    assert writes == [(40, "20.5"), "refresh"]


def test_choosing_the_override_preset_still_reads_back_on_its_own():
    fake, writes = climate(PRESET_PROG)

    run(CozytouchClimate.async_set_preset_mode(fake, PRESET_OVERRIDE))

    assert writes == [(51, "1"), (53, "60"), "refresh"]
    assert fake._attr_preset_mode == PRESET_OVERRIDE


def test_back_to_the_programme_clears_the_override():
    fake, writes = climate(PRESET_OVERRIDE)

    run(CozytouchClimate.async_set_preset_mode(fake, PRESET_PROG))

    assert writes == [(50, "1"), (51, "0"), "refresh"]
    assert fake._attr_preset_mode == PRESET_PROG


# --- back to manual, on a heater with presence detection and a programme ---
#
# Issue #237 : a Sauter Malao or Ipala behind a CozyBox reports activity (184)
# and a programme. It was offered both "none" and "basic" ; "none" left the
# programme running, and "basic" could never be shown.

ACTIVITY_AND_PROG = PROG | {"activityCapabilityId": 60}


def configured(capabilities):
    capability = CapabilityInfos()
    for key, value in capabilities.items():
        capability[key] = value
    fake = SimpleNamespace(
        _capability=capability,
        _attr_supported_features=ClimateEntityFeature(0),
        coordinator=SimpleNamespace(reports_absence=lambda: False),
    )
    CozytouchClimate._configure_presets(fake)
    return fake


def test_a_heater_with_activity_gets_one_way_back_to_manual():
    fake = configured(ACTIVITY_AND_PROG)

    assert fake._attr_preset_modes == [
        PRESET_NONE,
        PRESET_ACTIVITY,
        PRESET_PROG,
        PRESET_OVERRIDE,
    ]


def test_a_programme_alone_still_leaves_it_through_basic():
    fake = configured(PROG)

    assert fake._attr_preset_modes == [PRESET_BASIC, PRESET_PROG, PRESET_OVERRIDE]
    assert fake._attr_preset_mode == PRESET_BASIC


def test_none_leaves_the_programme_and_its_override():
    fake, writes = climate(PRESET_PROG)
    fake._capability.activityCapabilityId = 60

    run(CozytouchClimate.async_set_preset_mode(fake, PRESET_NONE))

    assert writes == [(60, "0"), (50, "0"), (51, "0"), "refresh"]
    assert fake._attr_preset_mode == PRESET_NONE


def test_a_refused_write_does_not_cut_the_preset_short():
    """Each write is its own execution ; one the cloud is slow to confirm used
    to abort the rest, leaving the heater half way between two presets.
    """
    fake, writes = climate(PRESET_PROG)
    fake._capability.activityCapabilityId = 60
    record = fake.coordinator.set_capability_value

    async def refuse_the_first(capabilityId, value):
        await record(capabilityId, value)
        if capabilityId == 60:
            raise HomeAssistantError("not carried out")

    fake.coordinator.set_capability_value = refuse_the_first

    with pytest.raises(HomeAssistantError, match="not carried out"):
        run(CozytouchClimate.async_set_preset_mode(fake, PRESET_NONE))

    assert writes == [(60, "0"), (50, "0"), (51, "0"), "refresh"]
    assert fake._attr_preset_mode == PRESET_PROG


def test_activity_leaves_the_programme_too():
    """Issue #237, on the beta : prog -> activity changed nothing, since a
    programme at 1 reads back as prog whatever activity says.
    """
    fake, writes = climate(PRESET_PROG)
    fake._capability.activityCapabilityId = 60

    run(CozytouchClimate.async_set_preset_mode(fake, PRESET_ACTIVITY))

    assert writes == [(60, "1"), (50, "0"), (51, "0"), "refresh"]


def test_leaving_an_override_never_writes_its_remaining_time():
    """159 is read-only : the Sauter rooms of #237 answer 403 to it, every
    time, and the catalogue gives it accessType 3.
    """
    fake, writes = climate(PRESET_OVERRIDE)

    run(CozytouchClimate.async_set_preset_mode(fake, PRESET_PROG))

    assert all(write[0] != 52 for write in writes if write != "refresh")

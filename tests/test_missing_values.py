"""A capability the cloud reports with no value reads as unknown.

Issue #252, a Naema 2 Duo 35 (model 64) : the setup view lists 7, 86, 184 and
107106 with `value: null`, while the sensors beside them update. The climate
cast 7 with `int()` on every poll, so the update raised, and the entity stayed
at what it was built with -- off, basic -- while the app showed the boiler
heating on its programme. The switches read the same nulls as off.

The values below are that dump's, the mapping the integration's own : the
model and the capability ids go through `get_model_infos` and
`get_capability_infos` as they do on setup. The entity is driven unbound,
as test_hvac_action.py drives it.

The same boiler lists 17 and not 40, and neither 160 nor 161 : the card
showed 0 °C between bounds of 0. And its boost, 165, reads "false", so
writing "1" was refused. Both are pinned below.
"""

from types import SimpleNamespace

from custom_components.cozytouch.capability import get_capability_infos
from custom_components.cozytouch.climate import CozytouchClimate
from custom_components.cozytouch.model import get_model_infos
from custom_components.cozytouch.switch import CozytouchSwitch

# #252's dump, the ids the boiler's climate and switches read.
NAEMA = {
    7: None,
    17: "22.0",
    41: "18.5",
    86: None,
    117: "21.2",
    157: "0",
    159: "56",
    184: None,
    58773: "20.5",
}


def climate(values):
    """The boiler's climate over `values`, carrying only what an update reads."""
    modelInfos = get_model_infos(64)
    capability = get_capability_infos(modelInfos, 7, values[7], set(values))
    fake = SimpleNamespace(
        _capability=capability,
        _modelInfos=modelInfos,
        _attr_hvac_mode=None,
        _attr_hvac_action=None,
        coordinator=SimpleNamespace(
            get_capability_value=lambda capabilityId, default="0": values.get(
                capabilityId, default
            ),
            absence_under_way=lambda: False,
            is_air_conditioning=lambda: False,
            reports_absence=lambda: False,
        ),
        _presets_at_home=[],
        _attr_preset_modes=["basic", "prog", "override"],
        _attr_preset_mode="basic",
        async_write_ha_state=lambda: None,
    )
    fake._air_circulation_active = lambda: CozytouchClimate._air_circulation_active(
        fake
    )
    return fake


def test_a_boiler_with_no_mode_value_updates_instead_of_raising():
    fake = climate(NAEMA)

    CozytouchClimate._handle_coordinator_update(fake)

    assert fake._attr_hvac_mode is None
    assert fake._attr_preset_mode is None
    assert fake._current_value == 21.2


def test_a_value_coming_back_is_read_again():
    """Unknown is not sticky : the next poll with a value sets the mode."""
    fake = climate(NAEMA | {7: "4", 184: "1"})

    CozytouchClimate._handle_coordinator_update(fake)

    assert fake._attr_hvac_mode == "heat"
    assert fake._attr_preset_mode == "prog"


def test_a_setpoint_with_no_value_is_unknown():
    fake = climate(NAEMA | {7: "4", 184: "1", 40: None})

    CozytouchClimate._handle_coordinator_update(fake)

    assert fake._native_value is None


def test_a_setpoint_coming_back_is_read_again():
    fake = climate(NAEMA | {7: "4", 184: "1", 40: "20.5"})

    CozytouchClimate._handle_coordinator_update(fake)

    assert fake._native_value == 20.5


def switch(capabilityId, value):
    return SimpleNamespace(
        _capability=SimpleNamespace(capabilityId=capabilityId),
        _value_on="1",
        coordinator=SimpleNamespace(
            get_capability_value=lambda _capabilityId, default="0": value
        ),
    )


def test_a_switch_with_no_value_is_unknown_not_off():
    for capabilityId in (86, 184):
        assert CozytouchSwitch.is_on.fget(switch(capabilityId, None)) is None


def test_a_switch_with_a_value_still_reads_it():
    assert CozytouchSwitch.is_on.fget(switch(86, "1")) is True
    assert CozytouchSwitch.is_on.fget(switch(86, "0")) is False


def test_a_boiler_without_40_reads_its_setpoint_on_17():
    """#252's boiler lists 17 and no 40 : the card showed 0 °C."""
    fake = climate(NAEMA | {7: "4", 184: "1"})

    assert fake._capability.targetCapabilityId == 17
    CozytouchClimate._handle_coordinator_update(fake)
    assert fake._native_value == 22.0


def test_a_device_reporting_40_keeps_it():
    fake = climate(NAEMA | {40: "20.5"})

    assert fake._capability.targetCapabilityId == 40


def test_bounds_come_only_from_ids_the_device_reports():
    """No 160/161 on #252 : the bounds read 0, so HA's defaults stand."""
    fake = climate(NAEMA)

    assert "lowestValueCapabilityId" not in fake._capability
    assert "highestValueCapabilityId" not in fake._capability

    reported = climate(NAEMA | {160: "7", 161: "28"})._capability
    assert reported.lowestValueCapabilityId == 160
    assert reported.highestValueCapabilityId == 161


def test_a_switch_writes_back_the_words_the_device_reports():
    """#252's boost (165) reads "false" ; writing "1" was refused."""
    ids = set(NAEMA) | {165}
    for value in ("false", "true"):
        capability = get_capability_infos(get_model_infos(64), 165, value, ids)
        assert (capability.value_on, capability.value_off) == ("true", "false")

    numeric = get_capability_infos(get_model_infos(64), 165, "0", ids)
    assert "value_on" not in numeric

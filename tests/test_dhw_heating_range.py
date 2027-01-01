"""A tank's heating range is a choice where 105012 offers one (issue #207).

`dhw_operating_mode` (230) says when a tank may heat : permanently (0),
inside the time ranges 245-251 (1), or off-peak (2). The vendor's app
offers the first two as a choice wherever
`supported_dhw_system_operating_modes` (105012) declares both, and writes
only 0 and 1. The masks below are those the corpus of #207 reports (7, 11,
15, 1) and the Lineo 1959's 3 (2026-11-12). Nobody has written 230 from
here : the write is the app's, read in Android 3.34.0.
"""

import asyncio
from types import SimpleNamespace

import pytest

from custom_components.cozytouch_cloud.magellan.capability import get_capability_infos
from custom_components.cozytouch_cloud.magellan.infos import (
    CapabilityCategory,
    CapabilityType,
)
from custom_components.cozytouch_cloud.magellan.model import get_model_infos
from custom_components.cozytouch_cloud.magellan.select import CozytouchSelect

LINEO = 1959


def resolve(values):
    modelInfos = get_model_infos(LINEO, capabilities=values)
    return modelInfos, get_capability_infos(
        modelInfos, 230, values.get(230, "0"), set(values)
    )


@pytest.mark.parametrize("declared", ["3", "7", "11", "15"])
def test_a_tank_declaring_both_ranges_gets_a_select(declared):
    _, capability = resolve({230: "0", 105012: declared})

    assert capability.type is CapabilityType.SELECT
    assert capability.category is CapabilityCategory.SENSOR
    assert "enabled_by_default" not in capability


@pytest.mark.parametrize(
    "values",
    [
        pytest.param({230: "0", 105012: "1"}, id="permanent only, as 1376"),
        pytest.param({230: "0"}, id="no 105012"),
        pytest.param({230: "0", 105012: ""}, id="105012 empty"),
    ],
)
def test_a_tank_without_a_choice_keeps_the_reading(values):
    _, capability = resolve(values)

    assert capability.type is CapabilityType.STRING
    assert capability.category is CapabilityCategory.DIAG
    assert capability.enabled_by_default is False


def select(values, written=None):
    modelInfos, capability = resolve(values)

    async def write(steps, *args, **kwargs):
        written.extend(steps)

    coordinator = SimpleNamespace(
        get_capability_value=lambda capabilityId, default="0": values.get(
            capabilityId, default
        ),
        get_model_infos=lambda: modelInfos,
        write=write,
    )
    return CozytouchSelect(
        coordinator=coordinator,
        capability=capability,
        config_title="Ballon",
        config_uniq_id="sub-1",
    )


def test_the_select_offers_the_two_the_app_writes():
    """Off-peak is declared by 7 and 15, and still never offered."""
    assert select({230: "0", 105012: "15"}).options == ["heat", "scheduled_heat"]


@pytest.mark.parametrize(("value", "option"), [("0", "heat"), ("1", "scheduled_heat")])
def test_the_select_reads_the_range(value, option):
    entity = select({230: value, 105012: "3"})
    entity.get_value()

    assert entity.current_option == option


def test_choosing_the_time_ranges_writes_1():
    written = []
    entity = select({230: "0", 105012: "3"}, written)

    asyncio.run(entity.async_select_option("scheduled_heat"))

    assert written == [(230, "1")]


def test_choosing_permanent_heating_writes_0():
    written = []
    entity = select({230: "1", 105012: "3"}, written)

    asyncio.run(entity.async_select_option("heat"))

    assert written == [(230, "0")]


def test_off_peak_reads_as_itself_and_is_not_offered_once_left():
    """No capture reads 230 = 2 ; the select shows it while it holds."""
    entity = select({230: "2", 105012: "7"})
    entity.get_value()

    assert entity.current_option == "off_peak_heat"
    assert "off_peak_heat" not in entity._choices


def test_self_consumption_reads_as_itself_and_is_not_offered():
    """The catalogue's fourth value ; no capture holds it either."""
    entity = select({230: "3", 105012: "15"})
    entity.get_value()

    assert entity.current_option == "self_consumption_heat"
    assert "self_consumption_heat" not in entity._choices

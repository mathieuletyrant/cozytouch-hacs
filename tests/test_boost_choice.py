"""A heater with a fan chooses its boost where it declares both of them.

Issue #319 : a towel rail with a fan heater has two boosts, frame and fan or
frame alone, and `boost_mode` (104044) starts whichever was used last.
`boost_with_fan` (103114) is what chooses. It was written on a Sauter Marapi
2 1750 W (2418) with the row turned into a switch : 0 then a boost ran
silent, 1 then a boost ran the fan.

Radiator rooms behind a hub report 103114 too and have no fan, so the id
alone decides nothing. What does is `ventilation_controls_available`
(100004) : 49 on the Doris 2000 W (1577), boost with fan and boost without ;
33 on a Marapi 2 750 W (2416), without alone ; 17 on a Sauter towel rail's
room, with alone ; 1 on a radiator's. The choice is for the first only, and
the others keep the diagnostic reading they had.

It is a choice between two names and not a switch, because the app has two
functions for them, Boost and Dry mode (Android 3.35.0), and a switch beside
`boost_mode` read as a second boost to start.
"""

import pytest

from custom_components.cozytouch_cloud.magellan.air import BOOST_TYPES, has_both_boosts
from custom_components.cozytouch_cloud.magellan.capability import get_capability_infos
from custom_components.cozytouch_cloud.magellan.infos import (
    CapabilityCategory,
    CapabilityType,
)
from custom_components.cozytouch_cloud.magellan.model import get_device_model_infos


def boost_with_fan(controls):
    rail = {
        "deviceId": 1,
        "modelId": 1577,
        "productId": 53,
        "masterDeviceId": None,
        "name": "DORIS 2000W BLC BRI",
        "modelFamily": "Towel_Dryer",
        "capabilities": [
            {"capabilityId": capabilityId, "value": value}
            for capabilityId, value in {
                100004: controls,
                103114: "0",
                104044: "0",
            }.items()
            if value is not None
        ],
    }
    infos = get_device_model_infos([rail], rail)
    return get_capability_infos(infos, 103114, "0", {100004, 103114, 104044})


@pytest.mark.parametrize(
    ("controls", "both"),
    [
        ("49", True),
        ("49.0", True),
        ("33", False),
        ("17", False),
        ("1", False),
        ("", False),
        (None, False),
    ],
)
def test_both_boosts_are_read_off_the_controls(controls, both):
    assert has_both_boosts(controls) is both


def test_a_rail_declaring_both_boosts_gets_the_choice():
    capability = boost_with_fan("49")

    assert capability.type is CapabilityType.SELECT
    assert capability.category is CapabilityCategory.SENSOR
    assert capability.get("enabled_by_default", True) is True
    assert capability.modelList == "boostTypes"


def test_the_choice_is_named_as_the_app_names_it():
    """1 is the boost, with the fan ; 0 is drying, the frame alone."""
    assert BOOST_TYPES == {1: "boost", 0: "drying"}


@pytest.mark.parametrize("controls", ["33", "17", "1", None])
def test_a_rail_with_one_boost_keeps_the_reading(controls):
    capability = boost_with_fan(controls)

    assert capability.type is CapabilityType.BINARY
    assert capability.category is CapabilityCategory.DIAG
    assert capability.enabled_by_default is False

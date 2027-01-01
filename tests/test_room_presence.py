"""A room offers the options the app shows on it, presence detection first.

Issue #273 : three Takao M2 behind a CozyBox, rooms 557 to 559, with no
presence detector. Every room reports 100506, so Home Assistant showed a
presence switch and an `activity` preset ; writing either completes, the
value reads back at 1 and the unit goes on exactly as before. The app shows
no presence control on these rooms (#246's Options tab : powerful and eco).

What decides is the app's own rule, read in Android 3.35.0 for the class
behind every hub's room (gduteil#228) : presence detection shows when the
room's comfort functions (100024) carry it (bit 4) and its control modes
(217) do not carry unexpected events (bit 16), which takes its place. No
split's room in the corpus has the first (0 on #246's Takao and #224's
Murao), #237's radiators neither (9), and the Divali Neo of gduteil#228 have
both bits (47, 3103) and so show unexpected events instead. The corpus rule
this replaces gave the switch on bit 16 of 217, the reverse.

A room reporting no 217 is left as it was : it has nothing to decide on.

The same rooms report 104044, a heater's boost, and got its switch beside
the powerful mode that is the split's own. A room naming a split and no
electric heater (103026) loses it ; a room naming nothing keeps it.

And they report 100450, the schedule anticipation switch, at 0 on every
room whose 217 lacks bit 8, heating anticipation : Takao, Murao and #237's
radiators alike. Only the Navizone rooms carry the bit (3083), read 1 and
show the toggle in the app. Any room is given the switch on that bit.
"""

import pytest

from custom_components.cozytouch_cloud.magellan.capability import get_capability_infos
from custom_components.cozytouch_cloud.magellan.infos import (
    CapabilityCategory,
    CapabilityType,
)
from custom_components.cozytouch_cloud.magellan.model import get_device_model_infos

# Room 559 of #246, cut to the ids this reads.
TAKAO_ROOM = {
    7: "4",
    166: "411",
    181: "4",
    217: "3331",
    100022: "415",
    100023: "3391",
    100506: "0",
    103026: "8",
}


def room(capabilities, gateway=2449, productId=63):
    box = {
        "deviceId": 2,
        "modelId": gateway,
        "productId": productId,
        "name": "",
    }
    slot = {
        "deviceId": 1,
        "modelId": 559,
        "productId": 28,
        "masterDeviceId": 2,
        "name": "ROOM_2",
        "capabilities": [
            {"capabilityId": capabilityId, "value": value}
            for capabilityId, value in capabilities.items()
        ],
    }
    return get_device_model_infos([box, slot], slot, "Escalier")


def switch(capabilities, **kwargs):
    infos = room(capabilities, **kwargs)
    return get_capability_infos(infos, 100506, "0", set(capabilities))


def preset(capabilities, **kwargs):
    infos = room(capabilities, **kwargs)
    climate = get_capability_infos(infos, 7, "4", set(capabilities)) or {}
    return "activityCapabilityId" in climate


@pytest.mark.parametrize(
    ("controlModes", "options", "generators"),
    [
        pytest.param("3331", "0", "8", id="#246 Takao"),
        pytest.param("1283", "0", "8", id="the #246 room that was off"),
        pytest.param("3075", "0", "8", id="#224 Murao"),
        pytest.param("3127", "9", "128", id="#237 radiator"),
        pytest.param("3079", "9", "256", id="#237 towel dryer"),
        pytest.param("3103", "47", "16", id="gduteil#228 Divali Neo"),
        pytest.param("3331", None, "8", id="no comfort functions reported"),
        pytest.param("3331.00000000000000000000", "0", "8", id="padded"),
    ],
)
def test_a_room_the_app_shows_no_presence_detection_on_gets_neither(
    controlModes, options, generators
):
    capabilities = TAKAO_ROOM | {217: controlModes, 103026: generators}
    if options is not None:
        capabilities[100024] = options

    assert not switch(capabilities)
    assert not preset(capabilities)


def test_a_room_with_presence_and_no_unexpected_events_gets_both():
    capabilities = TAKAO_ROOM | {217: "3079", 100024: "13", 103026: "128"}

    assert switch(capabilities).name == "presence_mode"
    assert preset(capabilities)


@pytest.mark.parametrize("controlModes", [None, ""])
def test_a_room_with_no_readable_217_keeps_both(controlModes):
    capabilities = dict(TAKAO_ROOM)
    if controlModes is None:
        del capabilities[217]
    else:
        capabilities[217] = controlModes

    assert switch(capabilities).name == "presence_mode"
    assert preset(capabilities)


def option(capabilityId, capabilities):
    capabilities = capabilities | {capabilityId: "0"}
    infos = room(capabilities)
    return get_capability_infos(infos, capabilityId, "0", set(capabilities))


# Room 557 of gduteil#228, cut to the masks.
DIVALI_ROOM = TAKAO_ROOM | {217: "3103", 100024: "47", 103026: "16"}


@pytest.mark.parametrize(
    ("capabilityId", "name"),
    [
        (100102, "adaptive_planning"),
        (100103, "unexpected_events"),
        (104050, "open_window_detection"),
    ],
)
def test_the_divali_rooms_get_the_options_the_app_shows(capabilityId, name):
    row = option(capabilityId, DIVALI_ROOM)

    assert row.name == name
    assert row.type is CapabilityType.SWITCH
    assert row.category is CapabilityCategory.SENSOR
    assert "enabled_by_default" not in row


@pytest.mark.parametrize(
    ("capabilityId", "masks"),
    [
        pytest.param(100102, {100024: "15"}, id="adaptive planning, no bit 32"),
        pytest.param(100103, {217: "3087"}, id="unexpected events, no bit 16"),
        pytest.param(104050, {100024: "45"}, id="open window, no bit 2"),
        pytest.param(104050, {100024: "9"}, id="#237, which reads 104050 at 1"),
    ],
)
def test_an_option_the_masks_do_not_carry_stays_a_diagnostic(capabilityId, masks):
    row = option(capabilityId, DIVALI_ROOM | masks)

    assert row.type is CapabilityType.BINARY
    assert row.category is CapabilityCategory.DIAG
    assert row.enabled_by_default is False


def boost(capabilities):
    capabilities = capabilities | {104044: "0"}
    infos = room(capabilities)
    return get_capability_infos(infos, 104044, "0", set(capabilities))


def test_a_split_room_gets_no_heater_boost():
    assert not boost(TAKAO_ROOM)


@pytest.mark.parametrize(
    "generators",
    [
        pytest.param("128", id="a radiator"),
        pytest.param("136", id="a split and a radiator"),
    ],
)
def test_a_room_with_an_electric_heater_keeps_its_boost(generators):
    assert boost(TAKAO_ROOM | {103026: generators}).name == "boost_mode"


def test_a_room_that_names_no_generator_keeps_its_boost():
    capabilities = dict(TAKAO_ROOM)
    del capabilities[103026]

    assert boost(capabilities).name == "boost_mode"


def anticipation(capabilities):
    capabilities = capabilities | {100450: "0"}
    infos = room(capabilities)
    return get_capability_infos(infos, 100450, "0", set(capabilities))


@pytest.mark.parametrize(
    ("controlModes", "generators"),
    [
        pytest.param("3331", "8", id="#246 Takao"),
        pytest.param("3075", "8", id="#224 Murao"),
        pytest.param("3127", "128", id="#237 radiator"),
        pytest.param("3079", "256", id="#237 towel dryer"),
    ],
)
def test_a_room_without_heating_anticipation_gets_no_switch(controlModes, generators):
    capabilities = TAKAO_ROOM | {217: controlModes, 103026: generators}

    assert not anticipation(capabilities)


def test_the_navizone_rooms_keep_the_switch():
    capabilities = TAKAO_ROOM | {217: "3083", 100023: "3083"}

    assert anticipation(capabilities).name == "schedule_anticipation"


def test_a_room_that_reports_no_217_keeps_the_switch():
    capabilities = dict(TAKAO_ROOM)
    del capabilities[217]

    assert anticipation(capabilities).name == "schedule_anticipation"

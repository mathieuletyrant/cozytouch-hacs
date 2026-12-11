"""A split's room offers presence detection only when its control modes do.

Issue #273 : three Takao M2 behind a CozyBox, rooms 557 to 559, with no
presence detector. Every room reports 100506, so Home Assistant showed a
presence switch and an `activity` preset ; writing either completes, the
value reads back at 1 and the unit goes on exactly as before. The app shows
no presence control on these rooms (#246's Options tab : powerful and eco).

What the rooms say about it is 217, the control modes they have available :
no split's room in the corpus carries its bit 16 (3331 and 1283 on #246's
Takao, 3075 on #224's Murao), while #237's rooms heated by radiators read
3127 with it and 3079 without, under the same 100023 of 3391. So a room that
is not heated by electric heaters alone gets the switch and the preset when
217 carries 16, and neither otherwise.

A room heated by radiators alone is left as it was, bit or no bit : those
are sold on presence detection and nobody has put the app beside a dump. So
is a room reporting no 217, which has nothing to decide on.

The same rooms report 104044, a heater's boost, and got its switch beside
the powerful mode that is the split's own. A room naming a split and no
electric heater (103026) loses it ; a room naming nothing keeps it.

And they report 100450, the schedule anticipation switch, at 0 on every
room whose 217 lacks bit 8, heating anticipation : Takao, Murao and #237's
radiators alike. Only the Navizone rooms carry the bit (3083), read 1 and
show the toggle in the app. Any room is given the switch on that bit.
"""

import pytest

from custom_components.cozytouch.magellan.capability import get_capability_infos
from custom_components.cozytouch.magellan.model import get_device_model_infos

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
    "controlModes",
    [
        pytest.param("3331", id="#246 Takao"),
        pytest.param("1283", id="the #246 room that was off"),
        pytest.param("3075", id="#224 Murao"),
        pytest.param("3331.00000000000000000000", id="as the cloud pads it"),
    ],
)
def test_a_split_room_without_the_bit_gets_neither(controlModes):
    capabilities = TAKAO_ROOM | {217: controlModes}

    assert not switch(capabilities)
    assert not preset(capabilities)


def test_a_split_room_with_the_bit_gets_both():
    capabilities = TAKAO_ROOM | {217: "3347"}

    assert switch(capabilities).name == "presence_mode"
    assert preset(capabilities)


def test_a_room_that_names_no_generator_is_read_the_same_way():
    capabilities = dict(TAKAO_ROOM)
    del capabilities[103026]

    assert not switch(capabilities)
    assert switch(capabilities | {217: "3347"})


@pytest.mark.parametrize(
    "controlModes",
    [
        pytest.param("3127", id="#237, with the bit"),
        pytest.param("3079", id="#237, without it"),
    ],
)
def test_a_radiator_room_keeps_both_whatever_217_says(controlModes):
    capabilities = TAKAO_ROOM | {217: controlModes, 103026: "128"}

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

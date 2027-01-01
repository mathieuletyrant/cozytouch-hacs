"""A room offers the eco switch when its control modes say it has one.

Issue #246 : three Takao M2 behind a CozyBox, rooms 557 to 559. The app's
Options tab shows an eco switch beside the powerful one, 100507 follows it
(0 and 1 across two dumps), and Home Assistant offered nothing : every room
of an air conditioner carried `ecoModeAvailable` False, decided on the
Navizone rooms, whose app has no eco.

What tells them apart is the energy saving bit (256) of 217, the control
modes the room has available : 3331 on the Takao rooms, 3083 on the
Navizone's, 3075 on #224's Murao, whose Options tab shows the powerful mode
alone although 100023, the supported set, carries the bit. So 217 decides,
and 100023 does not.

A room that reports no 217 keeps the answer it had : no switch. So does a
room heated by radiators alone, where nothing has shown the app offering it.
"""

import pytest

from custom_components.cozytouch_cloud.magellan.capability import get_capability_infos
from custom_components.cozytouch_cloud.magellan.model import get_device_model_infos

# Room 559 of #246, cut to the ids this reads.
TAKAO_ROOM = {
    7: "4",
    166: "411",
    181: "4",
    217: "3331",
    100022: "415",
    100023: "3391",
    100505: "0",
    100507: "1",
    103026: "8",
}


def eco(capabilities, gateway=2449, productId=63):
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
    infos = get_device_model_infos([box, slot], slot, "Escalier")
    return get_capability_infos(infos, 100507, "1", set(capabilities))


def test_a_room_with_energy_saving_among_its_modes_gets_the_switch():
    capability = eco(TAKAO_ROOM)

    assert capability.name == "eco_mode"


@pytest.mark.parametrize(
    "controlModes",
    [
        pytest.param("1283", id="the #246 room that was off"),
        pytest.param("3331.00000000000000000000", id="as the cloud pads it"),
    ],
)
def test_the_bit_is_read_whatever_else_217_carries(controlModes):
    assert eco(TAKAO_ROOM | {217: controlModes})


@pytest.mark.parametrize(
    "controlModes",
    [
        pytest.param("3083", id="Navizone"),
        pytest.param("3075", id="#224 Murao, 100023 at 3391"),
        pytest.param("", id="unreadable"),
    ],
)
def test_a_room_without_the_bit_gets_no_switch(controlModes):
    assert not eco(TAKAO_ROOM | {217: controlModes})


def test_a_room_that_reports_no_217_gets_no_switch():
    capabilities = dict(TAKAO_ROOM)
    del capabilities[217]

    assert not eco(capabilities)


def test_the_navizone_rooms_are_unchanged():
    assert not eco(TAKAO_ROOM | {217: "3083", 100023: "3083"}, 1758, 96)


def test_a_radiator_room_gets_no_switch_whatever_217_says():
    assert not eco(TAKAO_ROOM | {103026: "128"})

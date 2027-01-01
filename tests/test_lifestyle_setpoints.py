"""A room on the lifestyle program sets the setpoint of each of its levels.

gduteil/cozytouch#228 : two Divali Neo radiators behind a HUB Cozytouch
(1457), rooms 557 and 558. The room keeps a week of occupancy levels
(100334-100341, `[minute, level]`) and a setpoint per level in 100196,
100197 and 100198, each a `[temperature, off]` pair : `[15.5,0]`, `[17,0]`,
`[19,0]`. They were raw strings under Diagnostic, off, and the reporter
asked where the comfort and eco setpoints were.

The Android app (3.35.0) reads and writes the three : level 1 of the week
is presence (100198), 2 absence (100196), 3 night (100197) ; a setpoint goes
out as the pair whole, the temperature a number and the off flag a string,
in half degrees between the room's heating bounds (160, 161), absence no
higher than 19 nor than presence less one. The dump agrees for presence :
`target_temperature` (40) moved to 19 at the minute a `[690, 1]` slot
starts.

So they are numbers, where both 217 and 100023 carry the lifestyle program
(bit 4), as the app asks. Written to no device yet.
"""

import asyncio

import pytest

from custom_components.cozytouch_cloud.magellan.capability import get_capability_infos
from custom_components.cozytouch_cloud.magellan.hub import Hub
from custom_components.cozytouch_cloud.magellan.infos import (
    CapabilityCategory,
    CapabilityInfos,
    CapabilityType,
)
from custom_components.cozytouch_cloud.magellan.model import get_device_model_infos
from custom_components.cozytouch_cloud.magellan.number import LevelSetpointNumber

# Room 557 of the report, cut to the ids this reads.
DIVALI_ROOM = {
    7: "4",
    160: "7.00000000000000000000",
    161: "28.00000000000000000000",
    166: "17",
    217: "3103",
    100022: "415",
    100023: "3359",
    100196: "[15.5,0]",
    100197: "[17,0]",
    100198: "[19,0]",
    103026: "16",
}

LEVELS = {
    100196: "absence_setpoint",
    100197: "night_setpoint",
    100198: "presence_setpoint",
}


def level(capabilityId, capabilities):
    box = {"deviceId": 2, "modelId": 1457, "productId": 63, "name": ""}
    slot = {
        "deviceId": 1,
        "modelId": 557,
        "productId": 26,
        "masterDeviceId": 2,
        "name": "ROOM_0",
        "capabilities": [
            {"capabilityId": key, "value": value}
            for key, value in capabilities.items()
        ],
    }
    infos = get_device_model_infos([box, slot], slot, "Cuisine")
    return get_capability_infos(
        infos, capabilityId, capabilities[capabilityId], set(capabilities)
    )


@pytest.mark.parametrize(("capabilityId", "name"), LEVELS.items())
def test_a_lifestyle_room_sets_each_level(capabilityId, name):
    row = level(capabilityId, DIVALI_ROOM)
    assert row.name == name
    assert row.type is CapabilityType.LEVEL_SETPOINT_NUMBER
    assert row.category is CapabilityCategory.SENSOR
    assert "enabled_by_default" not in row
    assert (row.lowestValueCapabilityId, row.highestValueCapabilityId) == (160, 161)


@pytest.mark.parametrize(
    "masks",
    [
        pytest.param({217: "3083"}, id="not available"),
        pytest.param({100023: "3355"}, id="not supported"),
    ],
)
@pytest.mark.parametrize("capabilityId", LEVELS)
def test_a_room_without_the_lifestyle_program_gets_none(capabilityId, masks):
    assert not level(capabilityId, DIVALI_ROOM | masks)


@pytest.mark.parametrize("capabilityId", LEVELS)
def test_a_room_reporting_no_control_modes_keeps_them(capabilityId):
    capabilities = {k: v for k, v in DIVALI_ROOM.items() if k != 217}
    assert level(capabilityId, capabilities)


class Coordinator:
    def __init__(self, values):
        self.values = dict(values)
        self.writes = []

    def get_capability_value(self, capabilityId, defaultIfNotExist="0"):
        return self.values.get(capabilityId, defaultIfNotExist)

    async def set_capability_value(self, capabilityId, value):
        self.writes.append((capabilityId, value))

    async def async_request_refresh(self):
        pass

    write = Hub.write


def number(capabilityId, values):
    stub = object.__new__(LevelSetpointNumber)
    stub.coordinator = Coordinator(values)
    stub._capability = CapabilityInfos(
        capabilityId=capabilityId,
        lowestValueCapabilityId=160,
        highestValueCapabilityId=161,
    )
    stub._attr_native_min_value, stub._attr_native_max_value = 0, 60.0
    stub.async_write_ha_state = lambda: None
    stub._handle_coordinator_update()
    return stub


@pytest.mark.parametrize(
    ("capabilityId", "expected", "highest"),
    [(100196, 15.5, 18.0), (100197, 17.0, 28.0), (100198, 19.0, 28.0)],
)
def test_a_level_reads_its_temperature_within_the_apps_bounds(
    capabilityId, expected, highest
):
    stub = number(capabilityId, DIVALI_ROOM)
    assert stub.native_value == expected
    assert (stub.native_min_value, stub.native_max_value) == (7.0, highest)


def test_absence_stops_at_nineteen_under_a_warm_presence():
    stub = number(100196, DIVALI_ROOM | {100198: "[22,0]"})
    assert stub.native_max_value == 19.0


@pytest.mark.parametrize("raw", ["[]", "[broken", None])
def test_a_level_that_does_not_read_is_unknown(raw):
    assert number(100198, DIVALI_ROOM | {100198: raw}).native_value is None


@pytest.mark.parametrize(
    ("capabilityId", "reported", "asked", "written"),
    [
        pytest.param(100198, "[19,0]", 20.5, '[20.5,"0"]', id="a half degree"),
        pytest.param(100198, "[19,0]", 21.0, '[21,"0"]', id="a whole one"),
        pytest.param(100197, '[17,"1"]', 16.0, '[16,"1"]', id="the off flag kept"),
        pytest.param(100196, "[15.5,0]", 21.0, '[18,"0"]', id="absence held down"),
    ],
)
def test_a_level_is_written_as_the_app_writes_it(
    capabilityId, reported, asked, written
):
    stub = number(capabilityId, DIVALI_ROOM | {capabilityId: reported})
    asyncio.run(stub.async_set_native_value(asked))
    assert stub.coordinator.writes == [(capabilityId, written)]

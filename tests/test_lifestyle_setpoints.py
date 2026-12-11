"""A room on the lifestyle program shows the setpoint of each of its levels.

gduteil/cozytouch#228 : two Divali Neo radiators behind a HUB Cozytouch
(1457), rooms 557 and 558. The room keeps a week of occupancy levels
(100334-100341, `[minute, level]`) and a setpoint per level in 100196,
100197 and 100198, each a `[temperature, state]` pair : `[15.5,0]`,
`[17,0]`, `[19,0]`. They were raw strings under Diagnostic, off, and the
reporter asked where the comfort and eco setpoints were.

That dump says which level is which for one of the three : on the program
(184 at 1), `target_temperature` (40) last moved to 19 on a Thursday at
11:30, the minute Thursday's `[690, 1]` starts, and 19 is 100198's. So
level 1 is the presence setpoint. Night and absence are read from the
catalogue's names alone.

They are temperature sensors, shown where `system_setpoint_mode` (217)
carries the lifestyle program (bit 4) : these rooms and #237's Sauter
radiators. Read-only : nobody has seen the app write one.
"""

import pytest
from test_sensor_values import sensor

from custom_components.cozytouch.magellan.capability import get_capability_infos
from custom_components.cozytouch.magellan.const import CozytouchCapabilityVariableType
from custom_components.cozytouch.magellan.infos import (
    CapabilityCategory,
    CapabilityType,
)
from custom_components.cozytouch.magellan.model import get_device_model_infos
from custom_components.cozytouch.magellan.sensor import CozytouchUnitSensor

# Room 557 of the report, cut to the ids this reads.
DIVALI_ROOM = {
    7: "4",
    166: "17",
    217: "3103",
    100022: "415",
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
def test_a_lifestyle_room_shows_each_level_as_a_temperature(capabilityId, name):
    row = level(capabilityId, DIVALI_ROOM)
    assert row.name == name
    assert row.type is CapabilityType.TEMPERATURE
    assert row.category is CapabilityCategory.SENSOR
    assert "enabled_by_default" not in row


@pytest.mark.parametrize("capabilityId", LEVELS)
def test_a_room_without_the_lifestyle_program_shows_none(capabilityId):
    assert not level(capabilityId, DIVALI_ROOM | {217: "3083"})


@pytest.mark.parametrize("capabilityId", LEVELS)
def test_a_room_reporting_no_control_modes_keeps_them(capabilityId):
    capabilities = {k: v for k, v in DIVALI_ROOM.items() if k != 217}
    assert level(capabilityId, capabilities)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("[19,0]", 19.0),
        ("[15.5,0]", 15.5),
        ("[17.5,1]", 17.5),
        ("[]", None),
        ("[broken", None),
    ],
)
def test_a_pair_reads_as_its_temperature(raw, expected):
    stub = sensor(
        CozytouchUnitSensor,
        raw,
        _value_type=CozytouchCapabilityVariableType.FLOAT,
        _display_factor=1.0,
    )
    assert CozytouchUnitSensor.get_value(stub) == expected

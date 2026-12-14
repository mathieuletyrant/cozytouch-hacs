"""Who gets a writable away window, and who only gets to read one.

The gateway reports the pair of timestamps (222/226) *and* the switch that
commits them (152/227): setting a date there writes the setup's absence and
mirrors it back onto the capability. A room slot reports its own pair, 100260,
and no switch at all -- so a datetime entity built for it would stage a window
that nothing ever sends, and read as a control that silently does nothing.

These drive the datetime platform the way `tests/test_sensor_metadata.py`
drives the sensor one : a hub stand-in, a plain list for `async_add_entities`.
A Kelud and a Riva 5 report both pairs ; the last tests hold that the hub
keeps one, whatever the order of the payload.
"""

from functools import partial
from types import SimpleNamespace

from _harness import entry_over, set_up
import pytest

from custom_components.cozytouch_cloud.magellan import datetime as datetime_platform
from custom_components.cozytouch_cloud.magellan.capability_table import CAPABILITIES
from custom_components.cozytouch_cloud.magellan.hub import Hub
from custom_components.cozytouch_cloud.magellan.infos import (
    CapabilityInfos,
    CapabilityType,
)

ROOM_TIMESTAMPS = 100260
GATEWAY_TIMESTAMPS = 222
GATEWAY_SWITCH = 152


def build(capabilityId, reported):
    """Run the datetime platform over one timestamps capability.

    `reported` is what the device answers for any other id, which is how the
    platform tells a gateway from a room.
    """
    capability = CapabilityInfos(
        capabilityId=capabilityId,
        name="away_mode",
        type=CapabilityType.AWAY_MODE_TIMESTAMPS,
        timestamps=CAPABILITIES[capabilityId].extra["timestamps"],
        timezoneCapabilityId=315,
    )
    hub = SimpleNamespace(
        get_capabilities_for_device=lambda deviceId=None: [capability],
        get_capability_value=lambda cid, default="0": reported.get(cid, default),
    )
    hub.away_mode_switches = partial(Hub.away_mode_switches, hub)
    return set_up(datetime_platform, entry_over(hub, deviceId=1))


def test_the_room_pair_builds_no_datetime():
    """100260 without a switch beside it: readable, not settable."""
    assert build(ROOM_TIMESTAMPS, {}) == []


def test_the_gateway_pair_still_builds_both_ends():
    """The switch is there, so the two ends of the window stay writable."""
    built = build(GATEWAY_TIMESTAMPS, {GATEWAY_SWITCH: "0"})
    assert [entity._timestamp_index for entity in built] == [0, 1]


def test_the_room_pair_is_mapped_as_timestamps():
    """The row exists at all -- it used to fall through as an unknown id."""
    row = CAPABILITIES[ROOM_TIMESTAMPS]
    assert row.type is CapabilityType.AWAY_MODE_TIMESTAMPS
    assert row.name == "away_mode"


def timestamps_reported(modelId, capabilityIds):
    """The timestamp pairs the hub turns into entities for one device."""
    hub = object.__new__(Hub)
    hub._client = SimpleNamespace(
        devices=[
            {
                "deviceId": 1,
                "modelId": modelId,
                "capabilities": [
                    {"capabilityId": capabilityId, "value": "[0,0]"}
                    for capabilityId in capabilityIds
                ],
            }
        ]
    )
    hub._deviceId = 1
    hub._create_unknown = False
    return [
        capability.capabilityId
        for capability in Hub.get_capabilities_for_device(hub)
        if capability.type is CapabilityType.AWAY_MODE_TIMESTAMPS
    ]


@pytest.mark.parametrize("modelId", [1381, 1385, 1560])
@pytest.mark.parametrize(
    "reported",
    [[GATEWAY_TIMESTAMPS, ROOM_TIMESTAMPS], [ROOM_TIMESTAMPS, GATEWAY_TIMESTAMPS]],
)
def test_a_heater_reporting_both_pairs_keeps_one(modelId, reported):
    """A Kelud or a Riva 5 : two pairs built the same `_0` and `_1` unique ids,
    four errors at every start, whichever id the payload lists first.
    """
    assert timestamps_reported(modelId, reported) == [GATEWAY_TIMESTAMPS]


def test_a_room_reporting_its_pair_alone_keeps_it():
    """100260 yields to 222 only where 222 is there to yield to."""
    assert timestamps_reported(557, [ROOM_TIMESTAMPS]) == [ROOM_TIMESTAMPS]


@pytest.mark.parametrize(
    "reported", [[GATEWAY_TIMESTAMPS, 226], [226, GATEWAY_TIMESTAMPS]]
)
def test_a_pair_that_names_each_other_keeps_the_first(reported):
    """222 and 226 still keep whichever the payload lists first."""
    assert timestamps_reported(1381, reported) == reported[:1]

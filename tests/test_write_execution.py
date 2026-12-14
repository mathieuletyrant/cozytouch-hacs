"""How a change's steps are carried out, and what a refusal does to them.

`Hub.write` is the one place a Magellan entity writes through : the steps
in order, one execution each, then one read of the device. A read between
two steps lands while the cloud still holds the old value, publishes it,
and the debouncer holds the next read back for its cooldown -- the dial
jumped back for ten seconds that way (Navizone room, 2026-10-03). The three
rules are the three that existed apart before : a sequence stops, a preset
tries everything, an override writes each step twice, as the app does.

`Hub.write` is called unbound against a stand-in, the way
tests/test_write_failures.py calls `set_capability_value`.
"""

import asyncio
from types import SimpleNamespace

import pytest

from custom_components.cozytouch_cloud.magellan.hub import Hub
from custom_components.cozytouch_cloud.magellan.writes import Rule
from homeassistant.exceptions import HomeAssistantError

STEPS = [(51, "1"), (41, "23.0"), (53, "60")]


def make_hub(refused=None):
    """A stand-in refusing each id in `refused` that many times."""
    left = dict(refused or {})
    log = []

    async def set_capability_value(capabilityId, value):
        log.append((capabilityId, value))
        if left.get(capabilityId):
            left[capabilityId] -= 1
            raise HomeAssistantError(f"{capabilityId} not carried out")

    async def async_request_refresh():
        log.append("read")

    return (
        SimpleNamespace(
            set_capability_value=set_capability_value,
            async_request_refresh=async_request_refresh,
        ),
        log,
    )


def write(hub, steps=STEPS, rule=Rule.STOP, landed=None):
    asyncio.run(Hub.write(hub, steps, rule, landed))


def test_the_steps_go_out_in_order_then_the_device_is_read_once():
    hub, log = make_hub()

    write(hub)

    assert log == [*STEPS, "read"]


def test_no_step_still_reads_the_device():
    """A mode the device has no capability for leaves the card as it reads."""
    hub, log = make_hub()

    write(hub, [])

    assert log == ["read"]


def test_what_the_entity_assumes_is_set_before_the_read():
    """The read publishes the entity, so a preset set after it would wait
    for the next poll to show.
    """
    hub, log = make_hub()

    write(hub, landed=lambda: log.append("landed"))

    assert log == [*STEPS, "landed", "read"]


def test_a_refusal_stops_the_sequence_and_the_device_is_still_read():
    """The override is written and the setpoint is not : what the room now
    holds is neither what was shown nor what was asked, so it is read.
    """
    hub, log = make_hub({41: 1})

    with pytest.raises(HomeAssistantError, match="41 not carried out"):
        write(hub, landed=lambda: log.append("landed"))

    assert log == [(51, "1"), (41, "23.0"), "read"]


def test_written_twice_a_step_refused_once_goes_through():
    """The 157 POST timed out once on the #237 Sauter room and the whole
    override was lost. The app writes each step a second time (3.35.0,
    `IDerogationFeature`).
    """
    hub, log = make_hub({51: 1})

    write(hub, rule=Rule.TWICE)

    assert log == [(51, "1"), (51, "1"), (41, "23.0"), (53, "60"), "read"]


def test_written_twice_a_step_refused_twice_stops_the_sequence():
    """As in the app : past the second try, the setpoint and duration are
    not written over a programme that never left.
    """
    hub, log = make_hub({51: 2})

    with pytest.raises(HomeAssistantError, match="51 not carried out"):
        write(hub, rule=Rule.TWICE)

    assert log == [(51, "1"), (51, "1"), "read"]


def test_trying_everything_raises_the_first_refusal_after_the_read():
    """Each write is its own execution ; one the cloud is slow to confirm used
    to abort the rest, leaving the heater half way between two presets.
    """
    hub, log = make_hub({51: 1, 53: 1})

    with pytest.raises(HomeAssistantError, match="51 not carried out"):
        write(hub, rule=Rule.ALL, landed=lambda: log.append("landed"))

    assert log == [*STEPS, "read"]

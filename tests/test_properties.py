"""Properties the pure helpers hold for any input, not just the captured ones.

The rest of the suite pins answers for the payloads somebody reported. These
pin the rules those answers came from, each one the shape of a bug that
shipped : a schedule write the device refused (#234), a fault matrix shown raw
(#36), a switch snapping back after a toggle (#90), a poll faster than the
account allows. Hypothesis looks for the input nobody captured.

A property here says what must hold, not what the value is ; a characterisation
of the value belongs in the per-module test files.
"""

from datetime import time
from itertools import pairwise
import json
from types import SimpleNamespace

from hypothesis import assume, given, strategies as st

from custom_components.cozytouch_cloud.magellan import faults
from custom_components.cozytouch_cloud.magellan.account import CozytouchAccount
from custom_components.cozytouch_cloud.magellan.calendar import CozytouchProgramCalendar
from custom_components.cozytouch_cloud.magellan.capability import (
    THERMOSTAT_PROG_IDS,
    describe_capability_value,
    read_setpoint,
)
from custom_components.cozytouch_cloud.magellan.capability_table import CAPABILITIES
from custom_components.cozytouch_cloud.magellan.const import PROGRAM_DAYS
from custom_components.cozytouch_cloud.magellan.hub import (
    MAX_POLL_INTERVAL,
    MIN_POLL_INTERVAL,
    as_epoch,
    poll_interval,
)
from custom_components.cozytouch_cloud.magellan.model import (
    SPEED_SETS,
    declared_speeds,
    get_model_infos,
    read_mask,
)
from custom_components.cozytouch_cloud.magellan.program import (
    MAX_SLOTS,
    apply_period,
    build_matrix,
    in_charge_at,
    parse_periods,
    parse_slots,
)
from custom_components.cozytouch_cloud.magellan.sensor import decode_error_code
from custom_components.cozytouch_cloud.services import DAY_GROUPS, expand_days

# What a capability value can be on the wire : a string, and sometimes one
# Python's float() reads as infinity.
wire_values = st.one_of(
    st.text(max_size=12),
    st.integers().map(str),
    st.floats().map(str),
    st.sampled_from(["inf", "-inf", "nan", "1e999", " 7 ", ""]),
)

times = st.builds(time, st.integers(0, 23), st.integers(0, 59))
# Room setpoints in half degrees, never 0 : a [0, 0] pair ends the day.
setpoints = st.integers(10, 60).map(lambda halves: halves / 2)
days = st.lists(
    st.fixed_dictionaries({"time": times, "temperature": setpoints}),
    min_size=1,
    max_size=MAX_SLOTS,
    unique_by=lambda slot: slot["time"],
)


# --- Schedules (#234) -------------------------------------------------------


@given(days, st.booleans())
def test_a_written_day_reads_back_as_written(slots, extended):
    matrix = json.loads(build_matrix(slots, extended))

    assert len(matrix) == MAX_SLOTS
    assert {len(entry) for entry in matrix} == {3 if extended else 2}
    assert parse_slots(build_matrix(slots, extended)) == [
        {"time": f"{slot['time']:%H:%M}", "temperature": slot["temperature"]}
        for slot in sorted(slots, key=lambda slot: slot["time"])
    ]


def test_a_period_with_nothing_carried_runs_on_to_the_first_slot():
    """A known gap, pinned : with no previous day to read, nothing is put back.

    Only reachable when the day before is unreadable, since a stored day keeps
    at least one slot. Found by the property below.
    """
    changed = apply_period(
        [{"time": time(1, 0), "temperature": 20}], time(0, 0), time(0, 1), 5
    )

    assert in_charge_at(changed, time(0, 30)) == 5


@given(days, times, times, setpoints, setpoints, times)
def test_a_period_changes_its_stretch_and_nothing_else(
    slots, start, end, temperature, carried, moment
):
    assume(end == time(0, 0) or end > start)
    changed = apply_period(slots, start, end, temperature, carried)

    inside = moment >= start and (end == time(0, 0) or moment < end)
    if inside:
        assert in_charge_at(changed, moment, carried) == temperature
    else:
        assert in_charge_at(changed, moment, carried) == in_charge_at(
            slots, moment, carried
        )


@given(days, times, times, setpoints, setpoints)
def test_a_period_leaves_no_slot_that_changes_nothing(
    slots, start, end, temperature, carried
):
    assume(end == time(0, 0) or end > start)
    changed = apply_period(slots, start, end, temperature, carried)

    held = [slot["time"] for slot in changed]
    assert held == sorted(set(held))
    assert all(
        before["temperature"] != after["temperature"]
        for before, after in pairwise(changed)
    )


@given(st.lists(st.sampled_from([*PROGRAM_DAYS, *DAY_GROUPS])))
def test_day_shortcuts_expand_to_each_day_once_in_week_order(asked):
    expanded = expand_days(asked)

    assert expanded == [day for day in PROGRAM_DAYS if day in expanded]
    assert expand_days(expanded) == expanded
    assert expand_days(list(reversed(asked))) == expanded


@given(st.one_of(st.text(), st.none()))
def test_a_period_week_never_fails_to_read(value):
    week = parse_periods(value)

    assert set(week) <= set(PROGRAM_DAYS)
    for periods in week.values():
        assert periods == sorted(periods, key=lambda period: period["start"])
        assert all(period["start"] != period["end"] for period in periods)


@given(st.text(min_size=1), st.integers(0, 6), times)
def test_a_calendar_event_uid_reads_back_as_its_slot(program, weekday, start):
    calendar = SimpleNamespace(_program=program)
    uid = CozytouchProgramCalendar._uid(calendar, weekday, start)

    assert CozytouchProgramCalendar._slot_of(calendar, uid) == (weekday, start)


@given(st.sampled_from(sorted(THERMOSTAT_PROG_IDS)), st.integers(0, 4000))
def test_reading_a_setpoint_twice_is_reading_it_once(capabilityId, raw):
    once = read_setpoint(capabilityId, raw)

    assert once <= 40
    assert read_setpoint(capabilityId, once) == once


# --- Faults (#36) -----------------------------------------------------------

rows = st.lists(st.integers(0, 255), min_size=4, max_size=5)


@given(rows)
def test_a_fault_code_packs_one_field_per_byte(row):
    assert faults.packed(row).to_bytes(4, "big") == bytes(row[:4])


@given(st.lists(rows, max_size=6))
def test_only_real_faults_are_active_and_each_once(matrix):
    active = faults.active_rows(json.dumps(matrix))

    assert len(active) == len({tuple(row) for row in active})
    assert all(any(row) and faults.EMPTY_SLOT not in row for row in active)


@given(st.one_of(st.text(), st.sampled_from(["[[1e999]]", "[[NaN]]", '"12"'])))
def test_a_fault_matrix_never_breaks_its_sensor(raw):
    assert isinstance(decode_error_code(raw), str)


# --- Capability values (#72, #126) ------------------------------------------

BIT_ROWS = sorted(
    capabilityId for capabilityId, row in CAPABILITIES.items() if row.bits
)


@given(st.sampled_from(BIT_ROWS), st.integers(min_value=1, max_value=2**31))
def test_every_set_bit_is_named_or_counted(capabilityId, mask):
    described = describe_capability_value(capabilityId, mask)
    bits = CAPABILITIES[capabilityId].bits

    assert described is not None
    for bit, label in bits:
        assert (label in described.split(", ")) == bool(mask & bit)


@given(wire_values)
def test_a_bitmask_never_fails_to_read(value):
    assert read_mask(value) is None or isinstance(read_mask(value), int)


@given(wire_values)
def test_a_speed_set_only_ever_narrows_the_table(value):
    table = dict(enumerate(SPEED_SETS[2]))

    assert declared_speeds(table, value).items() <= table.items()


# --- Polling ----------------------------------------------------------------


@given(wire_values)
def test_a_modification_date_is_a_date_or_nothing(value):
    epoch = as_epoch(value)

    assert epoch is None or (isinstance(epoch, int) and epoch > 0)


@given(
    st.one_of(st.integers(-10**6, 10**6), st.text(max_size=5), st.none()),
    st.one_of(st.none(), st.integers(-5, 1000)),
)
def test_the_poll_stays_in_bounds_and_inside_the_rate_limit(option, rate_limit):
    options = {} if option is None else {"poll_interval": option}
    entry = SimpleNamespace(options=options, data={})
    seconds = poll_interval(entry, rate_limit).total_seconds()

    assert MIN_POLL_INTERVAL <= seconds <= MAX_POLL_INTERVAL
    if rate_limit and rate_limit > 0:
        assert seconds * rate_limit >= 60


# --- Pending writes (#90) ---------------------------------------------------


@given(st.text(max_size=3), st.lists(st.text(max_size=3), max_size=5))
def test_a_confirmed_write_holds_until_the_cloud_agrees(written, polls):
    account = SimpleNamespace(
        _dump_json=False,
        zones=[],
        devices=[],
        _pending_writes={(1, 40): (written, float("inf"))},
    )
    account._apply_pending_writes = lambda: CozytouchAccount._apply_pending_writes(
        account
    )

    agreed = False
    for value in polls:
        payload = [
            {
                "devices": [
                    {
                        "deviceId": 1,
                        "name": "d",
                        "gatewaySerialNumber": "g",
                        "modelId": 1,
                        "productId": 1,
                        "zoneId": 1,
                        "capabilities": [{"capabilityId": 40, "value": value}],
                    }
                ]
            }
        ]
        sent = json.dumps(payload)
        CozytouchAccount.update_devices_from_json_data(account, payload)
        agreed = agreed or value == written

        assert json.dumps(payload) == sent
        shown = account.devices[0]["capabilities"][0]["value"]
        assert shown == (value if agreed else written)
        assert ((1, 40) in account._pending_writes) == (not agreed)


# --- Models -----------------------------------------------------------------


@given(
    st.integers(-10, 3000),
    st.one_of(st.none(), st.integers(-10, 300)),
    st.one_of(st.none(), st.integers(-10, 3000)),
)
def test_any_device_gets_a_type_and_a_name(modelId, productId, masterModelId):
    infos = get_model_infos(
        modelId, masterModelId=masterModelId, productId=productId
    )

    assert infos.type is not None
    assert infos.name

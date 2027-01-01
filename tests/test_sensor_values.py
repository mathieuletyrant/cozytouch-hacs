"""What the sensor value builders return, character for character.

`sensor.py` is where a capability value becomes the string somebody reads on a
dashboard, and it had no tests at all. These pin the formatting as it stands,
so that changing one has to be a decision rather than a side effect.

They exist because a lint pass rewrote six `%`-format expressions in this file
into f-strings. That is exactly the kind of edit that looks free and silently
turns 21 into 21.0 on somebody's dashboard, and nothing here would have caught
it.

Most are plain functions of the string, in `readings.py` ; the sensors built
over them are checked through a hub stand-in that answers one id.
"""

import datetime
import json
from types import SimpleNamespace
import zoneinfo

from _harness import TRANSLATIONS
import pytest

from custom_components.cozytouch_cloud.magellan import readings
from custom_components.cozytouch_cloud.magellan.capability_table import CAPABILITIES
from custom_components.cozytouch_cloud.magellan.infos import (
    CapabilityInfos,
    CapabilityType,
    TimestampInfos,
)
from custom_components.cozytouch_cloud.magellan.sensor import SENSOR_BUILDERS
from homeassistant.util import dt as dt_util

CAPABILITY_ID = 42


def sensor(kind, value, **capability):
    """The sensor the platform builds for a capability reading `value`."""
    hub = SimpleNamespace(
        get_capability_value=lambda capabilityId, default="0": value,
        get_faults=dict,
    )
    infos = CapabilityInfos(capabilityId=CAPABILITY_ID, name="x", **capability)
    return SENSOR_BUILDERS[kind](hub, infos, "sub-1")


# ----------------------------------------------------------------- timezone


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        ("0", "GMT"),
        ("3600", "GMT+1"),
        ("7200", "GMT+2"),
        ("-3600", "GMT-1"),
        ("-18000", "GMT-5"),
        # A half-hour zone truncates towards zero rather than rounding, on
        # both signs. India reports GMT+5, not GMT+5:30 and not GMT+6.
        ("19800", "GMT+5"),
        ("-19800", "GMT-5"),
        # Under an hour there is no hour to show.
        ("1800", "GMT+0"),
        ("-1800", "GMT-0"),
    ],
)
def test_an_offset_reads_as_whole_hours_truncated(seconds, expected):
    """`%d` over a true division truncated; the f-string uses floor division,
    which is the same thing only because both branches are positive. These pin
    that it stayed the same thing.
    """
    got = readings.utc_offset(seconds)
    assert got == expected


# ------------------------------------------------------- heating programmes


@pytest.mark.parametrize(
    ("program", "expected"),
    [
        ("[[420,21]]", "07:00  21°C"),
        ("[[420,21],[1290,17]]", "07:00  21°C / 21:30  17°C"),
        # A [0,0] slot is an unused one and is left out entirely.
        ("[[420,21],[0,0]]", "07:00  21°C"),
        ("[[0,0]]", ""),
        # Midnight is a real slot: only [0, 0] means "unused".
        ("[[0,19]]", "00:00  19°C"),
    ],
)
def test_a_programme_reads_as_slots_joined_by_a_slash(program, expected):
    """The double space before the temperature is not a typo, it is what the
    two concatenations have always produced. Somebody's dashboard has it.
    """
    got = readings.setpoint_slots(CAPABILITY_ID, program)
    assert got == expected


@pytest.mark.parametrize(
    ("program", "expected"),
    [
        ("[[420,21.0]]", "07:00  21°C"),
        ("[[420,21.5]]", "07:00  21°C"),
        ("[[420,21.9]]", "07:00  21°C"),
        ("[[420,-3.7]]", "07:00  -3°C"),
    ],
)
def test_a_setpoint_that_arrives_as_a_float_is_still_shown_whole(program, expected):
    """This is the case the format rewrite could have broken and no other test
    would have noticed: the value comes out of json.loads, so it can be a
    float, and `%d` truncated it. 21.5 has to keep reading as 21°C, not 21.5.
    """
    got = readings.setpoint_slots(CAPABILITY_ID, program)
    assert got == expected


@pytest.mark.parametrize(
    ("program", "expected"),
    [
        ("[[420,1290]]", "07:00-21:30"),
        ("[[420,1290],[60,120]]", "07:00-21:30 / 01:00-02:00"),
        ("[[0,0]]", ""),
    ],
)
def test_a_time_programme_reads_as_from_dash_to(program, expected):
    got = readings.time_ranges(program)
    assert got == expected


# ------------------------------------------------------------ away mode text


# As the rows declare them, on 152 and 227.
AWAY_VALUES = {"value_off": "0", "value_on": "1", "value_pending": "2"}


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0", "off"),
        ("1", "on"),
        ("2", "pending"),
        # A value none of the three claim is unknown rather than a word of
        # our own, like every other state Home Assistant cannot name.
        ("9", None),
    ],
)
def test_away_mode_reads_as_a_translatable_state(value, expected):
    """Keys, not words : the translations name them, "pending" as scheduled."""
    stub = sensor(CapabilityType.AWAY_MODE_SWITCH, value, **AWAY_VALUES)
    assert stub.native_value == expected


def test_every_away_state_is_translated():
    """The gateway's sensor and a room's 100261 share the key "away_mode"."""
    states = {"off", "on", "pending"}
    assert set(CAPABILITIES[100261].reads_as.values()) == states
    for path in TRANSLATIONS:
        with open(path, encoding="utf-8") as handle:
            content = json.load(handle)
        assert set(content["entity"]["sensor"]["away_mode"]["state"]) == states, path


def test_away_mode_not_reported_is_none_rather_than_unknown():
    """The `return None` this now says out loud used to be an implicit fall off
    the end of the function. Same value, and now it is on purpose.
    """
    stub = sensor(CapabilityType.AWAY_MODE_SWITCH, None, **AWAY_VALUES)
    assert stub.native_value is None


# ------------------------------------------------------------- unit scaling


def test_an_energy_shown_in_kwh_is_scaled_from_wh():
    stub = sensor(
        CapabilityType.ENERGY, "1500", displayed_unit_of_measurement="kWh"
    )
    assert stub.native_value == 1.5
    assert stub.native_unit_of_measurement == "kWh"


def test_an_energy_in_its_usual_unit_is_handed_back_untouched():
    stub = sensor(CapabilityType.ENERGY, "1500")
    assert stub.native_value == 1500.0
    assert stub.native_unit_of_measurement == "Wh"


@pytest.mark.parametrize("raw", [None, ""])
def test_a_unit_sensor_with_nothing_behind_it_has_no_native_value(raw):
    assert sensor(CapabilityType.TEMPERATURE, raw).native_value is None


@pytest.mark.parametrize("raw", [0, 0.0, "0", "0.00000000000000000000"])
def test_a_reading_of_zero_is_a_reading(raw):
    """It used to read as unknown: the test was on falsiness, and every way a
    device says zero is falsy. An outside temperature at 0 C, an idle power
    at 0 W and a thermostat with no probe all came out the same.
    """
    assert sensor(CapabilityType.TEMPERATURE, raw).native_value == 0.0


def test_a_scaled_sensor_that_reports_nothing_does_not_raise():
    """float(None) is a TypeError, and the scaling ran before anything looked
    at whether there was a value to scale.
    """
    assert readings.quantity(None, 0.001) is None


def test_a_unit_sensor_that_cannot_parse_its_value_reads_as_zero():
    """Not None: an unparseable value is reported as 0.0, which is inherited
    behaviour and load-bearing for the statistics HA derives from it.
    """
    assert sensor(CapabilityType.TEMPERATURE, "not a number").native_value == 0.0


@pytest.mark.parametrize("raw", ["", "no", None, "{"])
def test_an_encoding_that_does_not_read_is_unknown_rather_than_an_error(raw):
    """A reading is taken at every state Home Assistant writes, so one that
    raised would take the entity's other updates with it.
    """
    assert readings.utc_offset(raw) is None
    assert readings.setpoint_slots(CAPABILITY_ID, raw) is None
    assert readings.time_ranges(raw) is None
    assert readings.absence_bound(raw, 0) is None


def test_a_week_of_periods_is_not_a_state():
    """JSON longer than a state may be : the sensor says what it is."""
    assert sensor(CapabilityType.STRING, "[[1]]", value_type=4).native_value == "array"


def test_a_switch_is_shown_as_on_or_off():
    assert sensor(CapabilityType.SWITCH, "1").native_value == "on"
    assert sensor(CapabilityType.BINARY, "true", value_on="true").native_value == "on"
    assert sensor(CapabilityType.BINARY, None).native_value == "off"


# --------------------------------------------------- away mode timestamps


@pytest.fixture
def in_timezone():
    """Run a test under a fixed Home Assistant zone, since the sensor reads it.

    A test that renders a timestamp is otherwise a test of whatever zone the
    last one left behind, so it goes back to UTC afterwards.
    """

    def switch(name):
        dt_util.set_default_time_zone(zoneinfo.ZoneInfo(name))

    yield switch
    dt_util.set_default_time_zone(datetime.UTC)


def test_an_unset_window_reads_as_unknown(in_timezone):
    """None, so Home Assistant says it in the reader's language."""
    in_timezone("UTC")
    assert readings.absence_bound("[0,0]", 0) is None


def test_a_window_that_is_not_reported_is_none(in_timezone):
    in_timezone("UTC")
    assert readings.absence_bound(None, 0) is None


@pytest.mark.parametrize(
    ("index", "expected"), [(0, "22:13 14/11/2023"), (1, "23:13 14/11/2023")]
)
def test_each_end_of_the_window_reads_from_its_own_index(in_timezone, index, expected):
    in_timezone("UTC")
    assert readings.absence_bound("[1700000000,1700003600]", index) == expected


def test_the_window_reads_as_the_vendor_app_set_it(in_timezone):
    """Measured on a HUB Navizone (1758), 2026-09-24.

    An absence was set that morning. The setup's own
    `absence.startDate` and the gateway's 222 both hold 1790238529 --
    10:28:49 in Paris -- and the gateway reports 315 at 7200. The sensor
    used to add that offset to the timestamp and read the sum in the local
    zone, so the gateway showed 12:28 while the room beside it, which reports
    no 315, showed 10:28.
    """
    in_timezone("Europe/Paris")
    assert readings.absence_bound("[1790238529,1790584129]", 0) == "10:28 24/09/2026"


def test_the_offset_the_device_reports_moves_nothing(in_timezone):
    """The timestamp is an instant already ; the offset is not added to it."""
    in_timezone("Europe/Paris")
    shown = {
        SENSOR_BUILDERS[CapabilityType.AWAY_MODE_TIMESTAMPS](
            SimpleNamespace(
                get_capability_value=lambda capabilityId, default="0", offset=offset: (
                    "[1790238529,1790584129]" if capabilityId == 222 else offset
                )
            ),
            CapabilityInfos(
                capabilityId=222,
                name="away_mode",
                timezoneCapabilityId=315,
                timestamps=(TimestampInfos("start", "a"), TimestampInfos("end", "b")),
            ),
            "sub-1",
        )[0].native_value
        for offset in ("0", "3600", "7200", "-18000")
    }

    assert shown == {"10:28 24/09/2026"}


# ---------------------------------------------------------------- error codes


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # Healthy: every row all-zero, in both the four- and five-column
        # shapes different firmwares report. This is what all but one capture
        # shows, and it stops reading as a ten-row matrix.
        ("[[0,0,0,0],[0,0,0,0],[0,0,0,0]]", "OK"),
        ("[[0,0,0,0,0],[0,0,0,0,0]]", "OK"),
        # The empty-slot sentinel: 0xFF fills a field of a slot holding no
        # fault. Whole accounts report the same row ten times over, which is
        # an empty list, not ten identical faults.
        ("[[0,255,0,4],[0,255,0,4],[0,255,0,4]]", "OK"),
        ("[[255,255,0,255,0],[255,255,0,255,130]]", "OK"),
        # An active row -- none has ever been captured, so this pins the
        # format the join is derived from, not a decoded example.
        ("[[50,10,0,1],[0,0,0,0]]", "50_10_0_1"),
        ("[[50,10,0,1],[74,50,1,1]]", "50_10_0_1, 74_50_1_1"),
        # The same fault repeated across slots is reported once.
        ("[[50,10,0,1],[50,10,0,1]]", "50_10_0_1"),
        # A fifth field, when present, rides along in the code.
        ("[[50,10,0,1,3]]", "50_10_0_1_3"),
        # Empty matrix is healthy, not an error state.
        ("[]", "OK"),
    ],
)
def test_the_fault_matrix_decodes_to_the_codes_that_are_active(raw, expected):
    assert readings.decode_error_code(raw) == expected


def test_an_unparseable_value_is_surfaced_rather_than_swallowed():
    """An encoding this does not expect is worth seeing raw, not hiding as
    "OK": the point of the sensor is to show a fault, never to mask one.
    """
    assert readings.decode_error_code("not json") == "not json"


def test_a_missing_value_stays_missing():
    assert readings.decode_error_code(None) is None


def test_the_sensor_reads_the_capability_through_the_decoder():
    """The class is a thin wrapper: it fetches the id and decodes it, so one
    case end to end guards the wiring the parametrized tests do not touch.
    """
    stub = sensor(CapabilityType.ERROR_CODE, "[[0,0,0,0],[0,0,0,0]]")
    assert stub.native_value == "OK"

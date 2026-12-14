"""The week of occupancy states a thermostat keeps in place of setpoints.

Issue #278's Atlantic connected thermostat (model 1505 behind a CozyBox)
reports no setpoint run at 196 or 100320 : its heating program is the
"lifestyle" one, a state per slot at 100334-100339 and 100341, and a setpoint
per state at 100196-100198. The Monday and the three setpoints below are the
reporter's own, from the dump taken on 2000.1.1b278 ; what each state stands
for was read in the Android app (3.35.0).

Pinned here : which state reads as which setpoint, that 100340 is not a day,
that what is read back can be written again unchanged, and that the app's
limits are refused before anything is sent. The reporter's room took two
days written this way (100334 and 100339, execution Done) and the app showed
them.
"""

import asyncio
import datetime

import pytest
from test_calendar import SUBENTRY_ID, at, build, events, make_hub
from test_services import FakeHub, call_with, make_hass, registered

from custom_components.cozytouch_cloud.magellan import program
from custom_components.cozytouch_cloud.magellan.calendar import (
    CozytouchOccupancyCalendar,
    CozytouchProgramCalendar,
)
from custom_components.cozytouch_cloud.magellan.const import PROGRAM_DAYS
from homeassistant.exceptions import ServiceValidationError

REPORTED_MONDAY = (
    "[[240,1],[480,2],[1080,1],[1320,3],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]"
)

SETPOINTS = {100198: "[20,0]", 100197: "[18,0]", 100196: "[18,0]"}


def thermostat(monday=REPORTED_MONDAY):
    return {
        **dict.fromkeys(program.OCCUPANCY_DAYS, monday),
        **SETPOINTS,
    }


def read(monkeypatch, values):
    hass = make_hass(monkeypatch, FakeHub(values))
    handler = registered(hass, "get_schedule")
    response = asyncio.run(
        handler(call_with(entity_id=["climate.salon"], program="heating"))
    )
    return response["climate.salon"]


def write(monkeypatch, hub, slots, days=("monday",)):
    hass = make_hass(monkeypatch, hub)
    handler = registered(hass, "set_schedule")
    asyncio.run(
        handler(
            call_with(
                entity_id=["climate.salon"],
                program="heating",
                days=list(days),
                slots=slots,
            )
        )
    )


def test_the_reported_monday_reads_as_states_and_their_setpoints(monkeypatch):
    answer = read(monkeypatch, thermostat())

    assert answer["kind"] == "occupancy"
    assert answer["writable"] is True
    assert answer["limit"] == 8
    assert answer["levels"] == [
        {"state": "presence", "temperature": 20.0, "off": False},
        {"state": "night", "temperature": 18.0, "off": False},
        {"state": "absence", "temperature": 18.0, "off": False},
    ]
    assert list(answer["days"]) == list(PROGRAM_DAYS)
    assert answer["days"]["monday"] == [
        {"time": "04:00", "state": "presence", "temperature": 20.0},
        {"time": "08:00", "state": "absence", "temperature": 18.0},
        {"time": "18:00", "state": "presence", "temperature": 20.0},
        {"time": "22:00", "state": "night", "temperature": 18.0},
    ]


def test_sunday_is_100341_and_100340_is_no_day():
    week = program.OccupancyWeek()

    assert week.capability("saturday") == 100339
    assert week.capability("sunday") == 100341
    assert 100340 not in program.OCCUPANCY_DAYS


def test_a_week_missing_a_day_is_no_program(monkeypatch):
    values = thermostat()
    del values[100341]

    with pytest.raises(ServiceValidationError, match="reports no heating program"):
        read(monkeypatch, values)


def test_a_setpoint_run_wins_over_the_occupancy_week():
    values = thermostat() | {196 + day: "[[0,17]]" for day in range(7)}

    assert program.held_program(FakeHub(values), "heating") == program.SetpointWeek(196)


def test_cooling_has_no_occupancy_week():
    assert program.held_program(FakeHub(thermostat()), "cooling") is None


def test_a_setpoint_that_cannot_be_read_keeps_its_state(monkeypatch):
    values = thermostat() | {100197: "0"}
    del values[100196]

    answer = read(monkeypatch, values)

    assert answer["levels"][1:] == [
        {"state": "night", "temperature": None, "off": False},
        {"state": "absence", "temperature": None, "off": False},
    ]
    assert answer["days"]["monday"][3] == {
        "time": "22:00",
        "state": "night",
        "temperature": None,
    }


def test_an_off_state_is_told_apart():
    hub = FakeHub({100198: '[19,"1"]'})

    assert program.occupancy_levels(hub)[0] == {
        "state": "presence",
        "temperature": 19.0,
        "off": True,
    }


def test_the_fourth_state_is_kept_and_has_no_setpoint():
    slots = program.parse_occupancy("[[0,4],[600,9],[720,1]]", [])

    assert slots == [
        {"time": "00:00", "state": "forced_absence", "temperature": None},
        {"time": "12:00", "state": "presence", "temperature": None},
    ]


def test_what_is_read_back_is_written_unchanged(monkeypatch):
    """get_schedule's answer is set_schedule's input, temperatures included."""
    hub = FakeHub(thermostat())
    monday = read(monkeypatch, hub.values)["days"]["monday"]

    write(monkeypatch, hub, monday, days=("weekend",))

    assert hub.written == [(100339, REPORTED_MONDAY), (100341, REPORTED_MONDAY)]
    assert hub.refreshed == 1


def test_a_temperature_alone_is_refused_on_an_occupancy_week(monkeypatch):
    hub = FakeHub(thermostat())

    with pytest.raises(ServiceValidationError, match="occupancy states"):
        write(monkeypatch, hub, [{"time": "06:00", "temperature": 19}])

    assert hub.written == []


def test_a_state_alone_is_refused_on_a_setpoint_run(monkeypatch):
    hub = FakeHub({196 + day: "[[0,17]]" for day in range(7)})

    with pytest.raises(ServiceValidationError, match="temperature"):
        write(monkeypatch, hub, [{"time": "06:00", "state": "presence"}])

    assert hub.written == []


@pytest.mark.parametrize(
    ("times", "said"),
    [
        (["06:00", "06:45"], "60 minutes apart"),
        (["06:10"], "15 minute step"),
        (["06:00", "06:00"], "60 minutes apart"),
        ([f"{hour:02d}:00" for hour in range(9)], "8 slots a day at most"),
    ],
)
def test_the_apps_limits_are_refused_before_anything_is_sent(
    monkeypatch, times, said
):
    hub = FakeHub(thermostat())
    slots = [{"time": moment, "state": "presence"} for moment in times]

    with pytest.raises(ServiceValidationError, match=said):
        write(monkeypatch, hub, slots)

    assert hub.written == []


def test_the_limits_are_the_ones_the_room_declares(monkeypatch):
    """#278's room reads 306 at 8, 295 at 15 and 296 at 60 ; another may not."""
    hub = FakeHub(thermostat() | {306: "4", 295: "30", 296: "120"})

    assert read(monkeypatch, hub.values)["limit"] == 4
    with pytest.raises(ServiceValidationError, match="30 minute step"):
        write(monkeypatch, hub, [{"time": "06:15", "state": "presence"}])
    with pytest.raises(ServiceValidationError, match="120 minutes apart"):
        write(
            monkeypatch,
            hub,
            [
                {"time": "06:00", "state": "presence"},
                {"time": "07:00", "state": "night"},
            ],
        )

    assert hub.written == []


@pytest.mark.parametrize("declared", [None, "", "0", "many"])
def test_a_limit_the_room_does_not_declare_is_the_apps(declared):
    hub = FakeHub({} if declared is None else {306: declared, 295: declared})

    assert program.occupancy_limit(hub, "slots") == 8
    assert program.occupancy_limit(hub, "step") == 15
    assert program.occupancy_limit(hub, "gap") == 60


def test_the_thermostat_gets_one_read_only_heating_calendar():
    built = build(thermostat())

    assert [type(entity) for entity in built] == [CozytouchOccupancyCalendar]
    assert [entity.translation_key for entity in built] == ["heating_program"]
    assert not built[0].supported_features


def test_a_setpoint_run_keeps_its_own_calendar():
    built = build(thermostat() | {196 + day: "[[0,17]]" for day in range(7)})

    assert [type(entity) for entity in built] == [CozytouchProgramCalendar]


def test_an_event_names_the_state_and_what_it_asks_for():
    calendar = CozytouchOccupancyCalendar(
        coordinator=make_hub(thermostat()), config_uniq_id=SUBENTRY_ID
    )
    monday = datetime.date(2026, 12, 7)

    found = events(calendar, at(monday, 0), at(monday, 23, 59))

    assert [(event.start.hour, event.summary) for event in found] == [
        (22, "Night · 18 °C"),
        (4, "Presence · 20 °C"),
        (8, "Absence · 18 °C"),
        (18, "Presence · 20 °C"),
        (22, "Night · 18 °C"),
    ]

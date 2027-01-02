"""The time ranges a tank may heat in, 245 to 251, read and written.

The week and the limits below are a Calypso Split 270 L's (1369), from two
dumps its owner took on 2027-01-02, before and after moving Saturday's second
range from 16:00 to 16:30 in the Cozytouch app : 250 alone moved, from
`[[0,390],[840,960],[0,0]]` to `[[0,390],[840,990],[0,0]]`. A range ending at
midnight is stored 1440, as a Duralis reports it.

Pinned here : that our write of that edit is the app's, string for string,
and that what the tank declares it refuses is refused before anything is
sent. The Calypso's owner reports that the writes work on their tank.
"""

import asyncio
import datetime

import pytest
from test_period_calendar import at, events, make_hub
from test_services import FakeHub, make_hass, registered

from custom_components.cozytouch_cloud import services
from custom_components.cozytouch_cloud.magellan import program
from custom_components.cozytouch_cloud.magellan.calendar import CozytouchRangeCalendar
from homeassistant.exceptions import ServiceValidationError

WEEKDAY = "[[0,360],[840,960],[0,0]]"
SATURDAY_BEFORE = "[[0,390],[840,960],[0,0]]"
SATURDAY_AFTER = "[[0,390],[840,990],[0,0]]"

CALYPSO = {
    **dict.fromkeys(range(245, 250), WEEKDAY),
    250: SATURDAY_BEFORE,
    251: SATURDAY_BEFORE,
    230: "1",
    244: "3",
    307: "480",
    329: "1",
    330: "15",
    331: "1440",
    332: "15",
}

EDITED = [{"start": "00:00", "end": "06:30"}, {"start": "14:00", "end": "16:30"}]


def read(monkeypatch, values):
    hass = make_hass(monkeypatch, FakeHub(values))
    data = {"entity_id": ["water_heater.tank"], "program": "hot_water_ranges"}
    call = type("Call", (), {"data": services.GET_SCHEDULE_SCHEMA(data)})
    answer = asyncio.run(registered(hass, "get_schedule")(call))
    return answer["water_heater.tank"]


def write(monkeypatch, hub, days=("saturday",), **day):
    hass = make_hass(monkeypatch, hub)
    data = {
        "entity_id": ["water_heater.tank"],
        "program": "hot_water_ranges",
        "days": list(days),
        **day,
    }
    call = type("Call", (), {"data": services.SET_SCHEDULE_SCHEMA(data)})
    asyncio.run(registered(hass, "set_schedule")(call))


def test_the_edit_is_written_as_the_app_wrote_it(monkeypatch):
    hub = FakeHub(CALYPSO)
    write(monkeypatch, hub, periods=EDITED)

    assert hub.written == [(250, SATURDAY_AFTER)]


def test_the_week_reads_back_as_periods(monkeypatch):
    answer = read(monkeypatch, CALYPSO | {250: SATURDAY_AFTER})

    assert answer["kind"] == "periods"
    assert answer["writable"] is True
    assert answer["followed"] is True
    assert (answer["limit"], answer["step"], answer["day_minimum"]) == (3, 15, 480)
    assert answer["periods"]["saturday"] == EDITED
    assert answer["periods"]["monday"] == [
        {"start": "00:00", "end": "06:00"},
        {"start": "14:00", "end": "16:00"},
    ]


def test_ranges_wait_while_the_tank_may_always_heat(monkeypatch):
    assert read(monkeypatch, CALYPSO | {230: "0"})["followed"] is False


@pytest.mark.parametrize(
    "stored", [WEEKDAY, SATURDAY_AFTER, "[[0,360],[1320,1440],[0,0]]"]
)
def test_what_is_read_can_be_written_again_unchanged(stored):
    hub = FakeHub(CALYPSO)

    assert program.build_ranges(program.parse_ranges(stored), hub) == stored


@pytest.mark.parametrize("stored", [None, "", "0", "[1,2]", '[["a",3]]', "[[960,840]]"])
def test_a_day_that_cannot_be_read_holds_nothing(stored):
    assert program.parse_ranges(stored) == []


@pytest.mark.parametrize(
    ("periods", "refusal"),
    [
        ([], "1 to 3 time ranges"),
        ([{"start": "00:00", "end": "07:45"}], "480 minutes"),
        ([{"start": "00:00", "end": "08:10"}], "15 minute step"),
        ([{"start": "10:00", "end": "09:00"}], "end after it starts"),
        (
            [{"start": "00:00", "end": "06:00"}, {"start": "05:00", "end": "12:00"}],
            "overlap",
        ),
        ([{"start": "00:00", "end": "02:00"}] * 4, "3 periods a day at most"),
    ],
)
def test_what_the_tank_would_not_hold_is_refused(monkeypatch, periods, refusal):
    hub = FakeHub(CALYPSO)
    with pytest.raises(ServiceValidationError, match=refusal):
        write(monkeypatch, hub, periods=periods)

    assert hub.written == []


def test_a_tank_declaring_no_minimum_has_none():
    values = {key: value for key, value in CALYPSO.items() if key != 307}
    short = [{"start": "01:00", "end": "02:00"}]

    assert program.build_ranges(short, FakeHub(values)) == "[[60,120],[0,0],[0,0]]"


def test_slots_are_refused_for_a_tank(monkeypatch):
    with pytest.raises(ServiceValidationError, match="give `periods`"):
        write(
            monkeypatch,
            FakeHub(CALYPSO),
            slots=[{"time": "00:00", "temperature": 50}],
        )


def test_a_device_without_all_seven_days_has_no_ranges(monkeypatch):
    values = {key: value for key, value in CALYPSO.items() if key != 251}

    with pytest.raises(ServiceValidationError, match="reports no time ranges"):
        read(monkeypatch, values)


def test_the_calendar_shows_when_the_tank_may_heat():
    calendar = CozytouchRangeCalendar(make_hub(CALYPSO), "sub-1")
    monday = datetime.date(2027, 1, 4)

    found = events(calendar, at(monday, 0), at(monday, 23))

    assert [(event.start, event.end, event.summary) for event in found] == [
        (at(monday, 0), at(monday, 6), "Heating allowed"),
        (at(monday, 14), at(monday, 16), "Heating allowed"),
    ]
    assert not calendar.supported_features

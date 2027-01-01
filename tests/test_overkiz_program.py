"""The weekly program of an Overkiz zone : read as a calendar, written whole.

Pins the shape the heat pump reports a program in and the one command the
Android app writes one with, read in 3.35.0 : `setTimeProgramById` on the
main component, the program's number as a string and the whole week as an
array. Sent to no real device yet -- these tests say the command is built as
the app builds it, not that a heat pump takes it. See docs/decisions.md.
"""

import asyncio
from datetime import datetime, time
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from test_overkiz_entities import BASE, setup_devices
from test_overkiz_writes import set_state

from custom_components.cozytouch_cloud.overkiz import program, schedule
from custom_components.cozytouch_cloud.overkiz.calendar import build_calendars
from custom_components.cozytouch_cloud.overkiz.writes import NotPossible
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

MAIN = f"{BASE}#1"
ZONE = f"{BASE}#8"
UNUSED = {"start": "00:00", "end": "00:00"}
PARIS = ZoneInfo("Europe/Paris")


def week(*periods):
    held = [{"start": start, "end": end} for start, end in periods]
    held += [dict(UNUSED)] * (3 - len(held))
    return [{day: [dict(period) for period in held]} for day in program.DAYS]


def devices(mode="heatingAndCoolingSeparatedScheduling", cooling="available"):
    listed = setup_devices()
    main, zone = listed[1], listed[6]
    main["definition"]["commands"] = [
        {"commandName": "setTimeProgramById"},
        {"commandName": "refreshTimeProgramById"},
    ]
    set_state(main, "io:ThermalSchedulingModeState", mode)
    set_state(main, "core:TimeProgram1State", week(("06:00", "22:00")))
    set_state(
        main, "core:TimeProgram3State", week(("07:00", "12:00"), ("14:00", "00:00"))
    )
    set_state(zone, "io:HeatingInternalSchedulingAvailabilityState", "available")
    set_state(zone, "io:CoolingInternalSchedulingAvailabilityState", cooling)
    set_state(zone, "core:ActiveHeatingTimeProgramState", "1")
    set_state(zone, "core:ActiveCoolingTimeProgramState", "3")
    return listed


class Recorder(SimpleNamespace):
    def __init__(self, listed):
        super().__init__(
            data={device["deviceURL"]: device for device in listed},
            domain="cozytouch",
            hass=None,
            config_entry=SimpleNamespace(entry_id="entry123"),
            last_update_success=True,
            sent=[],
        )

    async def async_execute(self, commands, refreshes=None):
        self.sent.append((commands, refreshes))


@pytest.fixture
def hass_zone(monkeypatch):
    monkeypatch.setattr(dt_util, "DEFAULT_TIME_ZONE", PARIS)


# --- reading ---------------------------------------------------------------


def test_a_zone_follows_the_program_its_side_names():
    listed = devices()
    main, zone = listed[1], listed[6]

    assert program.number_of(zone, main, "heating") == "1"
    assert program.number_of(zone, main, "cooling") == "3"


def test_one_program_serves_both_sides_under_common_scheduling():
    listed = devices(mode="heatingAndCoolingCommonScheduling")
    main, zone = listed[1], listed[6]

    assert program.number_of(zone, main, "cooling") == "1"


def test_a_program_the_heat_pump_does_not_hold_is_no_program():
    listed = devices()
    main, zone = listed[1], listed[6]
    set_state(zone, "core:ActiveHeatingTimeProgramState", "4")

    assert program.number_of(zone, main, "heating") is None


def test_a_week_is_read_without_its_unused_periods():
    main = devices()[1]

    read = program.week_of(main, "3")

    assert set(read) == set(program.DAYS)
    assert read["monday"] == [
        {"start": "07:00", "end": "12:00"},
        {"start": "14:00", "end": "00:00"},
    ]


def test_a_week_sent_as_text_reads_the_same():
    main = devices()[1]
    set_state(
        main,
        "core:TimeProgram1State",
        '[{"monday": [{"start": "06:00", "end": "22:00"}]}]',
    )

    assert program.week_of(main, "1") == {
        "monday": [{"start": "06:00", "end": "22:00"}]
    }


@pytest.mark.parametrize("stored", [None, "nonsense", 4, [4], [{"monday": 4}]])
def test_a_week_that_cannot_be_read_is_empty_days_and_no_error(stored):
    main = devices()[1]
    set_state(main, "core:TimeProgram1State", stored)

    assert not any(program.week_of(main, "1").values())


# --- the calendar ----------------------------------------------------------


def test_a_zone_has_a_calendar_for_each_side_it_follows_a_program_on():
    made = Recorder(devices())

    calendars = build_calendars(made)

    assert [calendar.translation_key for calendar in calendars] == [
        "heating_program",
        "cooling_program",
    ]
    assert calendars[0].unique_id == f"overkiz_{ZONE}_heating_program"


def test_a_side_with_no_program_has_no_calendar():
    made = Recorder(devices(cooling="unavailable"))

    assert [c.translation_key for c in build_calendars(made)] == ["heating_program"]


def test_a_calendar_lists_the_comfort_periods_one_to_midnight_included(hass_zone):
    made = Recorder(devices())
    cooling = build_calendars(made)[1]

    # A Monday.
    events = cooling._between(
        datetime(2026, 12, 7, 0, 0, tzinfo=PARIS),
        datetime(2026, 12, 8, 0, 0, tzinfo=PARIS),
    )

    assert [(event.start, event.end) for event in events] == [
        (
            datetime(2026, 12, 7, 7, 0, tzinfo=PARIS),
            datetime(2026, 12, 7, 12, 0, tzinfo=PARIS),
        ),
        (
            datetime(2026, 12, 7, 14, 0, tzinfo=PARIS),
            datetime(2026, 12, 8, 0, 0, tzinfo=PARIS),
        ),
    ]


# --- writing ---------------------------------------------------------------


def test_some_days_are_rewritten_and_the_whole_week_goes_out():
    main = devices()[1]

    ((name, parameters),) = program.set_days(
        main,
        "1",
        ["saturday", "sunday"],
        [
            {"start": time(17, 0), "end": time(0, 0)},
            {"start": time(8, 0), "end": time(12, 0)},
        ],
    )

    number, sent = parameters
    assert name == "setTimeProgramById"
    assert number == "1"
    assert [next(iter(day)) for day in sent] == list(program.DAYS)
    assert sent[0] == {"monday": [{"start": "06:00", "end": "22:00"}, UNUSED, UNUSED]}
    assert sent[5] == {
        "saturday": [
            {"start": "08:00", "end": "12:00"},
            {"start": "17:00", "end": "00:00"},
            UNUSED,
        ]
    }
    assert sent[6]["sunday"] == sent[5]["saturday"]


def test_a_day_can_be_given_no_period():
    main = devices()[1]

    ((_, (_, sent)),) = program.set_days(main, "1", ["monday"], [])

    assert sent[0] == {"monday": [UNUSED, UNUSED, UNUSED]}


@pytest.mark.parametrize(
    ("periods", "said"),
    [
        ([(time(h, 0), time(h + 1, 0)) for h in (1, 3, 5, 7)], "3 periods at most"),
        ([(time(8, 0), time(8, 0))], "end after it starts"),
        ([(time(0, 0), time(0, 0))], "end after it starts"),
        ([(time(8, 0), time(7, 0))], "end after it starts"),
        ([(time(8, 0), time(12, 0)), (time(11, 0), time(13, 0))], "overlaps"),
        ([(time(8, 0), time(0, 0)), (time(23, 0), time(23, 30))], "overlaps"),
    ],
)
def test_a_day_the_device_could_not_hold_is_refused(periods, said):
    main = devices()[1]
    given = [{"start": start, "end": end} for start, end in periods]

    with pytest.raises(NotPossible, match=said):
        program.set_days(main, "1", ["monday"], given)


def test_a_week_that_was_not_read_whole_is_not_rewritten():
    main = devices()[1]
    set_state(main, "core:TimeProgram1State", week(("06:00", "22:00"))[:6])

    with pytest.raises(NotPossible, match="could not be read"):
        program.set_days(main, "1", ["monday"], [])


def test_a_heat_pump_that_takes_no_program_refuses_one():
    main = devices()[1]
    main["definition"]["commands"] = []

    with pytest.raises(NotPossible, match="takes no program"):
        program.set_days(main, "1", ["monday"], [])


# --- from a service call ---------------------------------------------------


def test_any_entity_of_a_zone_names_its_program():
    made = Recorder(devices())

    read = schedule.periods_of(made, f"overkiz_{ZONE}_heating_program", "cooling")

    assert read["sunday"][0] == {"start": "07:00", "end": "12:00"}


def test_a_program_is_written_to_the_heat_pump_and_read_again():
    made = Recorder(devices())

    asyncio.run(
        schedule.async_set_periods(
            made,
            f"overkiz_{ZONE}_climate",
            "heating",
            ["monday"],
            [{"start": time(6, 0), "end": time(9, 0)}],
        )
    )

    ((commands, refreshes),) = made.sent
    assert list(commands) == [MAIN]
    assert commands[MAIN][0][1][0] == "1"
    assert refreshes == {MAIN: [("refreshTimeProgramById", ["1"])]}


@pytest.mark.parametrize(
    "unique_id",
    [f"overkiz_{MAIN}_core:ErrorCodeState", "overkiz_nothing", f"overkiz_{BASE}#77_x"],
)
def test_an_entity_that_is_not_a_zones_has_no_program(unique_id):
    made = Recorder(devices())

    with pytest.raises(ServiceValidationError, match="belongs to a zone"):
        schedule.periods_of(made, unique_id, "heating")


def test_a_refused_day_is_an_error_the_caller_reads():
    made = Recorder(devices())

    with pytest.raises(ServiceValidationError, match="overlaps"):
        asyncio.run(
            schedule.async_set_periods(
                made,
                f"overkiz_{ZONE}_climate",
                "heating",
                ["monday"],
                [
                    {"start": time(8, 0), "end": time(12, 0)},
                    {"start": time(11, 0), "end": time(13, 0)},
                ],
            )
        )
    assert made.sent == []

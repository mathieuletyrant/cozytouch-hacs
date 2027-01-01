"""The tools Assist is handed : what they ask for, and what they write.

A voice assistant is the one caller that cannot be corrected halfway. It gets
one shot at a tool call, so what matters here is that the shape it is offered
cannot be filled in wrongly (the day names are an enum, the times are parsed
rather than trusted) and that a period reaches the device as a *merge* : the
model never hands back a day, so it cannot drop a slot it forgot to repeat.

Skipped whole on an install too old for the platform, which is also the
install `hacs.json` declares -- the floor cannot run this file and does not
have to, since nothing imports the module there either.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from functools import partial
import json
from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant.components.llm")

from test_overkiz_program import devices as programmed_zone
from test_overkiz_writes import MAIN, ZONE, Recorder, dated, set_state
from test_services import FakeHub, FakeServices, make_hass
import voluptuous as vol

from custom_components.cozytouch_cloud import llm, services
from custom_components.cozytouch_cloud.magellan.hub import Hub
from custom_components.cozytouch_cloud.overkiz import absence
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.llm import LLM_API_ASSIST, ToolInput
from homeassistant.util import dt as dt_util

# Cooling, whose seven days start here.
FIRST = 203
WEEK = json.dumps([[0, 26], [420, 24], [1320, 26]] + [[0, 0]] * 7)

CONTEXT = SimpleNamespace(context=None, assistant="conversation")


def bus(hass):
    """Give the fake hass a service bus that actually runs the handlers."""
    services.async_register_services(hass)

    async def async_call(domain, service, data, blocking=False,
                         return_response=False, context=None):
        handler, schema, _ = hass.services.registered[(domain, service)]
        return await handler(SimpleNamespace(data=schema(data)))

    hass.services.async_call = async_call
    hass.config_entries.async_entries = lambda domain: ["an entry"]
    return hass


def call(tool, hass, **args):
    """What the tool answers, unwrapped from the result where there is one."""
    answer = asyncio.run(
        tool.async_call(hass, ToolInput(tool.name, args), CONTEXT)
    )
    if llm._TOOL_RESULT is None:
        return answer
    assert isinstance(answer, llm._TOOL_RESULT)
    return answer.data


class WritingHub(FakeHub):
    """A hub that reads back what was written to it.

    `FakeHub` only records the write, which is all test_services asks of it;
    here a tool reads the program after writing it, so the two have to agree.
    """

    async def set_capability_value(self, capabilityId, value):
        await super().set_capability_value(capabilityId, value)
        self.values[capabilityId] = value


def registries(
    monkeypatch,
    entity_id="climate.salon",
    platform="cozytouch_cloud",
    extra=(),
    unique_ids=None,
):
    """The registries the tools walk to list what Assist may reach."""
    entries = {
        eid: SimpleNamespace(
            entity_id=eid,
            domain=eid.split(".")[0],
            platform=platform,
            name=None,
            original_name="Climatisation",
            area_id="salon",
            device_id=None,
            translation_key=key,
            unique_id=(unique_ids or {}).get(eid, f"01ABC_{eid}"),
        )
        for eid, key in ((entity_id, None), *extra)
    }
    monkeypatch.setattr(
        llm,
        "er",
        SimpleNamespace(async_get=lambda hass: SimpleNamespace(entities=entries)),
    )
    monkeypatch.setattr(
        llm,
        "ar",
        SimpleNamespace(
            async_get=lambda hass: SimpleNamespace(
                async_get_area=lambda area_id: SimpleNamespace(name="Salon")
            )
        ),
    )
    monkeypatch.setattr(
        llm, "dr", SimpleNamespace(async_get=lambda hass: SimpleNamespace())
    )
    monkeypatch.setattr(llm, "async_should_expose", lambda hass, assistant, eid: True)


@pytest.fixture
def hass(monkeypatch):
    hub = WritingHub({FIRST + index: WEEK for index in range(7)})
    registries(monkeypatch)
    return bus(make_hass(monkeypatch, hub)), hub


def test_assist_is_offered_the_two_tools(hass):
    tools = llm.async_get_tools(hass[0], CONTEXT, LLM_API_ASSIST)
    assert [tool.name for tool in tools.tools] == [
        "cozytouch_cloud__get_schedule",
        "cozytouch_cloud__set_schedule_period",
    ]


def test_every_tool_says_it_is_ours_the_way_home_assistant_checks_it(away):
    """Home Assistant 2026.11 wants the integration on the tool and its domain,
    then two underscores, in front of the name: it logs both now and stops
    accepting them in 2027.3 and 2027.10. See docs/decisions.md.
    """
    tools = llm.async_get_tools(away[0], CONTEXT, LLM_API_ASSIST)

    assert tools.tools
    for tool in tools.tools:
        assert tool.integration == "cozytouch_cloud"
        assert tool.name.startswith("cozytouch_cloud__")


def test_another_api_is_offered_nothing(hass):
    assert llm.async_get_tools(hass[0], CONTEXT, "some-other-api") is None


def test_an_install_with_no_reachable_device_is_offered_nothing(monkeypatch, hass):
    registries(monkeypatch, platform="somebody_else")
    assert llm.async_get_tools(hass[0], CONTEXT, LLM_API_ASSIST) is None


def test_the_prompt_names_the_devices_and_where_they_are(hass):
    """A model told no entity id writes the one it would have chosen."""
    tools = llm.async_get_tools(hass[0], CONTEXT, LLM_API_ASSIST)
    assert "- climate.salon: Climatisation, Salon" in tools.prompt


def test_an_id_that_does_not_exist_is_refused_with_the_ones_that_do(hass):
    """The first real call invented an id; the error has to make a retry work."""
    with pytest.raises(ServiceValidationError, match=r"climate\.salon"):
        call(llm.ReadSchedule(), hass[0],
             entity_id="climate.clim_chambre_parents", program="cooling")


def test_an_entity_kept_from_assist_is_not_named_either(monkeypatch, hass):
    monkeypatch.setattr(llm, "async_should_expose", lambda hass, a, eid: False)
    assert llm.async_get_tools(hass[0], CONTEXT, LLM_API_ASSIST) is None


def test_reading_answers_with_the_week(hass):
    answer = call(llm.ReadSchedule(), hass[0],
                  entity_id="climate.salon", program="cooling")
    assert answer["days"]["monday"] == [
        {"time": "00:00", "temperature": 26},
        {"time": "07:00", "temperature": 24},
        {"time": "22:00", "temperature": 26},
    ]


def test_a_period_is_merged_into_the_day_rather_than_replacing_it(hass):
    """The slots the assistant never mentioned have to survive it."""
    hub = hass[1]
    call(llm.SetPeriod(), hass[0], entity_id="climate.salon", program="cooling",
         days=["monday"], start="09:00", end="17:00", temperature=21)

    capabilityId, value = hub.written[0]
    assert capabilityId == FIRST
    assert json.loads(value)[:5] == [
        [0, 26], [420, 24], [540, 21], [1020, 24], [1320, 26]
    ]


def test_a_period_before_a_late_first_slot_puts_back_the_night(monkeypatch):
    """Before 05:00 Sunday's last setpoint holds (#210), so that is what the
    end of a night-time period restores.
    """
    late = json.dumps([[300, 20.5], [1260, 17]] + [[0, 0]] * 8)
    hub = WritingHub({FIRST + index: late for index in range(7)})
    registries(monkeypatch)
    home = bus(make_hass(monkeypatch, hub))

    call(llm.SetPeriod(), home, entity_id="climate.salon", program="cooling",
         days=["monday"], start="01:00", end="03:00", temperature=22)

    capabilityId, value = hub.written[0]
    assert capabilityId == FIRST
    assert json.loads(value)[:5] == [
        [60, 22], [180, 17], [300, 20.5], [1260, 17], [0, 0]
    ]


def test_a_shortcut_writes_every_day_it_stands_for(hass):
    hub = hass[1]
    call(llm.SetPeriod(), hass[0], entity_id="climate.salon", program="cooling",
         days=["weekdays"], start="09:00", end="17:00", temperature=21)

    assert sorted(written[0] for written in hub.written) == list(
        range(FIRST, FIRST + 5)
    )


def test_identical_days_are_written_in_one_call(hass):
    """Seven writes for one sentence is seven refreshes of the device."""
    hub = hass[1]
    call(llm.SetPeriod(), hass[0], entity_id="climate.salon", program="cooling",
         days=["all"], start="09:00", end="17:00", temperature=21)

    assert hub.refreshed == 1


def test_a_period_answers_with_the_program_as_it_now_stands(hass):
    answer = call(llm.SetPeriod(), hass[0], entity_id="climate.salon",
                  program="cooling", days=["monday"], start="09:00",
                  end="17:00", temperature=21)
    assert {"time": "09:00", "temperature": 21} in answer["days"]["monday"]


@pytest.mark.parametrize(
    "args",
    [
        {"days": ["someday"]},
        {"days": []},
        {"program": "ventilation"},
        {"start": "nine"},
        {"entity_id": "not an entity"},
    ],
)
def test_a_tool_call_that_cannot_be_filled_in_is_refused(hass, args):
    """The model gets one shot, so a wrong field stops before the device."""
    with pytest.raises(vol.Invalid):
        call(llm.SetPeriod(), hass[0],
             **{"entity_id": "climate.salon", "program": "cooling",
                "days": ["monday"], "start": "09:00", "end": "17:00",
                "temperature": 21, **args})


# --- the absence -------------------------------------------------------------


AWAY_SWITCH = "switch.hub_absence"
START = int(datetime(2099, 10, 1, 8, 0, tzinfo=UTC).timestamp())
END = int(datetime(2099, 10, 8, 18, 0, tzinfo=UTC).timestamp())


class AwayHub(FakeHub):
    """A gateway with an away switch, whose absence the services set."""

    def __init__(self):
        super().__init__({152: "0", 222: "[0,0]"})
        self.account = object()
        self.absences = []
        self.away_mode_switches = partial(Hub.away_mode_switches, self)
        self.reported_away_window = partial(Hub.reported_away_window, self)

    async def set_away_mode(self, start, end):
        self.absences.append((start, end))
        away = start is not None
        self.values[222] = f"[{start},{end}]" if away else "[0,0]"
        self.values[152] = "2" if away else "0"
        return True


@pytest.fixture
def away(monkeypatch):
    hub = AwayHub()
    registries(monkeypatch, extra=((AWAY_SWITCH, "away_mode"),))
    return bus(make_hass(monkeypatch, hub)), hub


def test_assist_is_offered_the_absence_tools_where_there_is_a_switch(away):
    tools = llm.async_get_tools(away[0], CONTEXT, LLM_API_ASSIST)
    assert [tool.name for tool in tools.tools] == [
        "cozytouch_cloud__get_schedule",
        "cozytouch_cloud__set_schedule_period",
        "cozytouch_cloud__get_away_mode",
        "cozytouch_cloud__set_away_mode",
        "cozytouch_cloud__clear_away_mode",
    ]
    assert "whole home" in tools.prompt


def test_a_home_without_an_away_switch_is_offered_no_absence_tool(hass):
    tools = llm.async_get_tools(hass[0], CONTEXT, LLM_API_ASSIST)
    assert "cozytouch_cloud__set_away_mode" not in [tool.name for tool in tools.tools]


def test_setting_an_absence_goes_through_the_service_and_reads_it_back(away):
    """The model hands two local dates ; the service does the rest."""
    hass, hub = away

    status = call(
        llm.SetAway(),
        hass,
        start="2099-10-01 08:00+00:00",
        end="2099-10-08 18:00+00:00",
    )

    assert hub.absences == [(START, END)]
    assert status[AWAY_SWITCH]["absence"] == "programmed"
    assert status[AWAY_SWITCH]["start"].startswith("2099-10-01")
    assert status[AWAY_SWITCH]["end"].startswith("2099-10-08")


def test_an_end_before_the_start_is_refused_before_anything_is_written(away):
    hass, hub = away

    with pytest.raises(ServiceValidationError):
        call(llm.SetAway(), hass, start="2099-10-08 18:00", end="2099-10-01 08:00")

    assert hub.absences == []


def test_clearing_ends_it_and_says_so(away):
    hass, hub = away
    call(llm.SetAway(), hass, end="2099-10-08 18:00")

    status = call(llm.ClearAway(), hass)

    assert hub.absences[-1] == (None, None)
    assert status == {AWAY_SWITCH: {"absence": "off", "start": None, "end": None}}


def test_reading_says_off_when_there_is_none(away):
    assert call(llm.ReadAway(), away[0]) == {
        AWAY_SWITCH: {"absence": "off", "start": None, "end": None}
    }


def test_a_switch_kept_from_assist_is_not_offered(monkeypatch, away):
    monkeypatch.setattr(
        llm, "async_should_expose", lambda hass, a, eid: eid != AWAY_SWITCH
    )
    tools = llm.async_get_tools(away[0], CONTEXT, LLM_API_ASSIST)
    assert "cozytouch_cloud__set_away_mode" not in [tool.name for tool in tools.tools]


# --- the Overkiz half --------------------------------------------------------

ZONE_CLIMATE = "climate.zone_1"
ABSENCE_SWITCH = "switch.heat_pump_absence"
OVERKIZ_IDS = {
    ZONE_CLIMATE: f"overkiz_{ZONE}_climate",
    ABSENCE_SWITCH: f"overkiz_{MAIN}_absence",
}


def overkiz_hass(monkeypatch, coordinator, extra=()):
    """A home whose only device is a heat pump the Overkiz half shows."""
    registries(
        monkeypatch, entity_id=ZONE_CLIMATE, extra=extra, unique_ids=OVERKIZ_IDS
    )
    monkeypatch.setattr(
        services,
        "er",
        SimpleNamespace(
            async_get=lambda hass: SimpleNamespace(
                async_get=lambda entity_id: SimpleNamespace(
                    config_entry_id="entry",
                    config_subentry_id=None,
                    platform="cozytouch_cloud",
                    unique_id=OVERKIZ_IDS[entity_id],
                )
            )
        ),
    )
    entry = SimpleNamespace(
        domain="cozytouch_cloud",
        state=ConfigEntryState.LOADED,
        runtime_data=SimpleNamespace(hubs={}, overkiz=coordinator),
    )
    return bus(
        SimpleNamespace(
            services=FakeServices(),
            config_entries=SimpleNamespace(async_get_entry=lambda entry_id: entry),
            data={},
        )
    )


@pytest.fixture
def zone(monkeypatch):
    coordinator = Recorder(programmed_zone())
    return overkiz_hass(monkeypatch, coordinator), coordinator


def test_a_zone_is_offered_the_reading_and_the_comfort_periods(zone):
    tools = llm.async_get_tools(zone[0], CONTEXT, LLM_API_ASSIST)

    assert [tool.name for tool in tools.tools] == [
        "cozytouch_cloud__get_schedule",
        "cozytouch_cloud__set_schedule_comfort_periods",
    ]
    assert f"- {ZONE_CLIMATE}: Climatisation, Salon" in tools.prompt
    assert "comfort periods" in tools.prompt


def test_reading_a_zone_answers_with_its_comfort_periods(zone):
    answer = call(
        llm.ReadSchedule(), zone[0], entity_id=ZONE_CLIMATE, program="heating"
    )

    assert answer["periods"]["monday"] == [{"start": "06:00", "end": "22:00"}]


def test_a_days_comfort_periods_go_out_as_the_whole_week(zone):
    hass, coordinator = zone

    call(
        llm.SetPeriods(),
        hass,
        entity_id=ZONE_CLIMATE,
        program="heating",
        days=["weekend"],
        periods=[{"start": "08:00", "end": "23:00"}],
    )

    ((commands, _),) = coordinator.sent
    ((name, (number, week)),) = commands[MAIN]
    assert (name, number) == ("setTimeProgramById", "1")
    by_day = {day: periods for entry in week for day, periods in entry.items()}
    assert by_day["saturday"][0] == {"start": "08:00", "end": "23:00"}
    assert by_day["monday"][0] == {"start": "06:00", "end": "22:00"}


def test_a_fourth_comfort_period_is_refused_before_anything_is_sent(zone):
    hass, coordinator = zone
    periods = [{"start": f"0{n}:00", "end": f"0{n}:30"} for n in range(4)]

    with pytest.raises(vol.Invalid):
        call(llm.SetPeriods(), hass, entity_id=ZONE_CLIMATE, program="heating",
             days=["monday"], periods=periods)

    assert coordinator.sent == []


def test_a_temperature_period_on_a_zone_names_the_tool_that_takes_it(zone):
    with pytest.raises(ServiceValidationError, match="comfort_periods"):
        call(llm.SetPeriod(), zone[0], entity_id=ZONE_CLIMATE, program="heating",
             days=["monday"], start="08:00", end="10:00", temperature=20)


def test_comfort_periods_on_a_device_holding_slots_name_the_other_tool(hass):
    with pytest.raises(ServiceValidationError, match="set_schedule_period"):
        call(llm.SetPeriods(), hass[0], entity_id="climate.salon",
             program="cooling", days=["monday"], periods=[])


@pytest.fixture
def heat_pump_away(monkeypatch):
    coordinator = dated(dt_util.now() + timedelta(days=9))
    start = dt_util.now() + timedelta(days=2)
    set_state(
        coordinator.data[MAIN],
        absence.STATES["start"],
        {"year": start.year, "month": start.month, "day": start.day, "hour": 8},
    )
    hass = overkiz_hass(
        monkeypatch, coordinator, extra=((ABSENCE_SWITCH, "overkiz_absence"),)
    )
    return hass, coordinator


def test_a_heat_pumps_absence_switch_brings_the_absence_tools(heat_pump_away):
    tools = llm.async_get_tools(heat_pump_away[0], CONTEXT, LLM_API_ASSIST)

    assert "cozytouch_cloud__set_away_mode" in [tool.name for tool in tools.tools]


def test_a_heat_pumps_absence_reads_as_programmed_with_its_dates(heat_pump_away):
    answer = call(llm.ReadAway(), heat_pump_away[0])[ABSENCE_SWITCH]

    assert answer["absence"] == "programmed"
    assert answer["start"] < answer["end"]


def test_an_absence_reaches_the_heat_pump_as_its_two_dates(heat_pump_away):
    hass, coordinator = heat_pump_away

    call(llm.SetAway(), hass, start="2030-02-06 08:30", end="2030-02-13 18:00")

    ((commands, _),) = coordinator.sent
    assert [name for name, _ in commands[MAIN]] == [
        "setAbsenceStartDateTime",
        "setAbsenceEndDateTime",
    ]


def test_ending_an_absence_cancels_it_on_the_heat_pump(heat_pump_away):
    hass, coordinator = heat_pump_away

    call(llm.ClearAway(), hass)

    ((commands, _),) = coordinator.sent
    assert commands[MAIN] == [("cancelAbsence", [])]

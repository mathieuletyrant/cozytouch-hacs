"""Past days of consumption, put on their own date in the statistics.

The days come from the families' dumps, so the two heating circuits that read
alike are a real account's (`extensa_s_duo`). The recorder is a stand-in
that keeps the rows it is sent : what the real one and the Energy dashboard
make of them was seen on the test Home Assistant, see docs/decisions.md.
"""

import asyncio
import copy
import datetime
import json
import pathlib
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from custom_components.cozytouch_cloud.account import consumption, history
from homeassistant.util import dt as dt_util

PARIS = ZoneInfo("Europe/Paris")
FAMILIES = pathlib.Path("scripts/test_ha/families")
TODAY = datetime.date(2026, 12, 12)


def day(number, month=12):
    return datetime.date(2026, month, number)


def series(*periods, **fields):
    """One series in the API's shape ; a period is (date, quantity, mode)."""
    return {
        "type": consumption.ELECTRICITY,
        "unit": consumption.KWH,
        "currency": 101,
        "category": consumption.HEATING,
        "zoneId": None,
        "zoneLabel": None,
        "consumptionPeriods": [
            {
                "date": int(
                    datetime.datetime.combine(
                        date, datetime.time(), datetime.UTC
                    ).timestamp()
                ),
                "consumedQuantity": quantity,
                "cost": None if quantity is None else quantity / 5,
                "mode": mode,
            }
            for date, quantity, mode in periods
        ],
        **fields,
    }


def of(payload, today=TODAY, kind=1, category=1, zoneId=None):
    return consumption.finished_days(payload, today)[(kind, category, zoneId)].quantity


# ------------------------------------------------------------------ the parse


def test_two_circuits_that_read_alike_are_added_up():
    dump = json.loads((FAMILIES / "extensa_s_duo.json").read_text(encoding="utf-8"))
    answer = dump["data"]["consumptions"]["answer"]
    alone = [
        of([one]) for one in answer if one["category"] == consumption.HEATING
    ]
    assert len(alone) == 2

    together = of(answer)

    assert together[day(11, 11)] == pytest.approx(7.79 + 2.39)
    for date, value in together.items():
        assert value == pytest.approx(sum(one.get(date, 0) for one in alone))


def test_heating_hot_water_and_rooms_are_apart():
    answer = [
        series((day(1), 3, 0)),
        series((day(1), 2, 0), category=consumption.HOT_WATER),
        series((day(1), 1, 0), zoneId=7, zoneLabel="Salon"),
    ]
    found = consumption.finished_days(answer, TODAY)

    assert set(found) == {(1, 1, None), (1, 2, None), (1, 1, 7)}
    assert found[(1, 1, 7)].label == "Salon"


def test_peak_and_offpeak_rows_make_one_day_whatever_the_order():
    assert of([series((day(3), 1, 2), (day(1), 4, 0), (day(3), 2, 1))]) == {
        day(1): 4,
        day(3): 3,
    }


def test_the_current_day_waits_and_an_empty_one_is_missing():
    answer = [series((day(10), None, 0), (day(11), 0, 0), (day(12), 5, 0))]

    assert of(answer) == {day(11): 0}
    assert of(answer, today=day(13)) == {day(11): 0, day(12): 5}


@pytest.mark.parametrize("stamp", [10**20, -(10**12), "1796601600", None])
def test_a_date_that_is_none_costs_its_period_alone(stamp):
    """The poll of every device runs through here : it must not raise."""
    answer = [series((day(1), 3, 0), (day(2), 4, 0))]
    answer[0]["consumptionPeriods"][1]["date"] = stamp

    assert of(answer) == {day(1): 3}


# ------------------------------------------------------------- the day's hour


@pytest.mark.parametrize(
    "date", [datetime.date(2026, 3, 29), datetime.date(2026, 10, 25), day(1)]
)
@pytest.mark.parametrize(
    "zone", ["Europe/Paris", "America/New_York", "Asia/Kolkata", "Pacific/Auckland"]
)
def test_a_day_lands_inside_itself_on_a_whole_hour(date, zone):
    """Clock changes included : 23 hours on one Sunday, 25 on the other."""
    start = history.hour_of(date, ZoneInfo(zone))

    assert start.astimezone(ZoneInfo(zone)).date() == date
    assert (start.minute, start.second) == (0, 0)


# --------------------------------------------------------------- the rows sent


class Store(dict):
    """The rows a statistic holds, by start, as the recorder answers them."""

    def send(self, days, tz=PARIS):
        rows = history.rows_to_write(
            [self[start] for start in sorted(self)], days, tz
        )
        for row in rows:
            start = row["start"].timestamp()
            self[start] = {"start": start, "state": row["state"], "sum": row["sum"]}
        return len(rows)

    def read(self, tz=PARIS):
        return {
            dt_util.utc_from_timestamp(start).astimezone(tz).date().day: (
                row["state"],
                row["sum"],
            )
            for start, row in sorted(self.items())
        }


def test_the_same_answer_after_a_restart_writes_nothing():
    store = Store()
    days = {day(1): 1.1, day(2): 2.2, day(3): 0.1}

    assert store.send(days) == 3
    assert store.send(days) == 0
    assert store.read() == {1: (1.1, 1.1), 2: (2.2, 3.3), 3: (0.1, 3.4)}


def test_a_corrected_day_moves_the_totals_after_it_and_no_other():
    store = Store()
    store.send({day(1): 1, day(2): 2, day(3): 3})

    assert store.send({day(1): 1, day(2): 5, day(3): 3}) == 2
    assert store.read() == {1: (1, 1), 2: (5, 6), 3: (3, 9)}


def test_a_late_day_takes_its_place():
    store = Store()
    store.send({day(1): 1, day(3): 3})
    assert store.read() == {1: (1, 1), 3: (3, 4)}

    store.send({day(1): 1, day(2): 2, day(3): 3})
    assert store.read() == {1: (1, 1), 2: (2, 3), 3: (3, 6)}


def test_a_day_the_cloud_forgot_keeps_its_place_in_the_total():
    store = Store()
    store.send({day(1): 1, day(2): 2})
    store.send({day(2): 2, day(3): 3})

    assert store.read() == {1: (1, 1), 2: (2, 3), 3: (3, 6)}


def test_a_home_that_changes_time_zone_does_not_count_a_day_twice():
    store = Store()
    store.send({day(1): 1}, ZoneInfo("Europe/London"))
    store.send({day(1): 4, day(2): 2}, PARIS)

    assert store.read() == {1: (4, 4), 2: (2, 6)}


# ------------------------------------------------------------- the whole import


@pytest.fixture
def recorder(monkeypatch):
    """A recorder that keeps what it is sent : metadata, and rows by start."""
    stores: dict[str, Store] = {}
    described: dict[str, dict] = {}

    def read(hass, start, end, ids, period, units, types):
        return {
            one: [stores[one][start] for start in sorted(stores[one])]
            for one in ids
            if one in stores
        }

    def add(hass, metadata, rows):
        described[metadata["statistic_id"]] = metadata
        store = stores.setdefault(metadata["statistic_id"], Store())
        for row in rows:
            start = row["start"].timestamp()
            store[start] = {"start": start, "state": row["state"], "sum": row["sum"]}

    async def run(job, *args):
        return job(*args)

    french = json.loads(
        pathlib.Path(
            "custom_components/cozytouch_cloud/translations/fr.json"
        ).read_text(encoding="utf-8")
    )

    async def names(hass, language, category, integrations):
        assert language == "fr"
        return {
            f"component.cozytouch_cloud.{category}.{key}": value
            for key, value in french[category].items()
        }

    monkeypatch.setattr(history, "statistics_during_period", read)
    monkeypatch.setattr(history, "async_add_external_statistics", add)
    monkeypatch.setattr(history, "async_get_translations", names)
    monkeypatch.setattr(
        history,
        "get_instance",
        lambda hass: SimpleNamespace(async_add_executor_job=run),
    )
    monkeypatch.setattr(dt_util, "get_default_time_zone", lambda: PARIS)
    monkeypatch.setattr(
        dt_util,
        "now",
        lambda: datetime.datetime(2026, 12, 12, 9, tzinfo=PARIS),
    )
    return SimpleNamespace(stores=stores, described=described)


def polled(answer, *, components=("recorder",), history_of=None):
    """One poll's worth of history ; the same object again with `history_of`."""

    async def scenario():
        one = history_of
        if one is None:
            entry = SimpleNamespace(
                runtime_data=SimpleNamespace(account=SimpleNamespace()),
                async_create_background_task=lambda hass, work, name: (
                    asyncio.ensure_future(work)
                ),
            )
            hass = SimpleNamespace(
                config=SimpleNamespace(components=set(components), language="fr")
            )
            one = history.ConsumptionHistory(hass, entry)
        one._entry.runtime_data.account.consumptions = answer
        one._entry.runtime_data.account.setup = {"id": 42, "name": "Maison"}
        one._task = None
        one.async_account_read()
        if one._task is not None:
            await one._task
        return one

    return asyncio.run(scenario())


ANSWER = [
    series((day(10), 3, 0), (day(11), 4, 0)),
    series((day(10), 2, 0), category=consumption.HOT_WATER),
    series((day(10), 1, 0), zoneId=7, zoneLabel="Salon"),
    series(
        (day(10), 90, 0),
        type=consumption.WATER,
        unit=consumption.LITRES,
        category=consumption.HOT_WATER,
    ),
]


def test_each_use_and_room_has_a_history_named_in_the_home_s_language(recorder):
    polled(ANSWER)

    assert {
        one: (meta["name"], meta["unit_of_measurement"], meta["unit_class"])
        for one, meta in recorder.described.items()
    } == {
        "cozytouch_cloud:42_home_heating": ("Maison chauffage", "kWh", "energy"),
        "cozytouch_cloud:42_home_heating_cost": ("Maison coût chauffage", "EUR", None),
        "cozytouch_cloud:42_home_hot_water": ("Maison eau chaude", "kWh", "energy"),
        "cozytouch_cloud:42_home_hot_water_cost": (
            "Maison coût eau chaude",
            "EUR",
            None,
        ),
        "cozytouch_cloud:42_zone_7_heating": ("Salon chauffage", "kWh", "energy"),
        "cozytouch_cloud:42_zone_7_heating_cost": (
            "Salon coût chauffage",
            "EUR",
            None,
        ),
        "cozytouch_cloud:42_home_water_hot_water": ("Maison eau", "L", "volume"),
    }


def test_a_restart_finds_the_same_histories_and_adds_nothing(recorder):
    polled(ANSWER)
    before = copy.deepcopy(recorder.stores)
    recorder.described.clear()

    polled(ANSWER)

    assert recorder.stores == before
    assert not recorder.described


def test_an_unchanged_answer_does_not_read_the_database_again(recorder, monkeypatch):
    one = polled(ANSWER)
    monkeypatch.setattr(history, "get_instance", None)

    polled(copy.deepcopy(ANSWER), history_of=one)


@pytest.mark.parametrize("answer", [None, [], ANSWER])
def test_nothing_is_imported_without_a_recorder_or_a_day(recorder, answer):
    polled(answer, components=() if answer else ("recorder",))

    assert not recorder.stores

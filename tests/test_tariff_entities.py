"""The tariff entities : what a number and the select send, and when they exist.

The account is a stand-in recording the two writes ; what they post over
HTTP is pinned in `tests/test_polling.py`, and what a plan is made of in
`tests/test_tariff.py`. See docs/decisions.md.
"""

import asyncio
from types import SimpleNamespace

import pytest
from test_tariff import SETUP

from custom_components.cozytouch.magellan import tariff
from custom_components.cozytouch.magellan.entities import tariff as tariff_entities
from custom_components.cozytouch.magellan.entities.tariff import (
    TariffPlan,
    TariffPrice,
    tariff_plans,
    tariff_prices,
)
from homeassistant.exceptions import HomeAssistantError

METERED = [
    {
        "type": 1,
        "unit": 1,
        "currency": 101,
        "consumptionPeriods": [{"date": 1796860800, "mode": 1, "cost": 1}],
    }
]


def make_entry(tariffs=SETUP, consumptions=METERED):
    sent = []

    async def create_tariffs(inputs):
        sent.append(("create", inputs))

    async def enable_tariffs(ids):
        sent.append(("enable", ids))

    account = SimpleNamespace(
        setup={"id": 5, "name": "Home"},
        tariffs=tariffs,
        consumptions=consumptions,
        create_tariffs=create_tariffs,
        enable_tariffs=enable_tariffs,
    )
    coordinator = SimpleNamespace(
        last_update_success=True, async_update_listeners=lambda: sent.append("told")
    )
    entry = SimpleNamespace(
        entry_id="entry",
        runtime_data=SimpleNamespace(account=account, coordinator=coordinator),
    )
    return entry, sent


def test_a_metered_setup_gets_its_prices_and_its_plan():
    entry, _ = make_entry()

    prices = tariff_prices(entry)

    assert [price.translation_key for price in prices] == [
        "tariff_base_price",
        "tariff_peak_price",
        "tariff_offpeak_price",
    ]
    assert {price.native_unit_of_measurement for price in prices} == {"EUR/kWh"}
    assert [price.native_value for price in prices] == [0.2016, 0.267, 0.204]
    assert len(tariff_plans(entry)) == 1


def test_a_setup_that_never_had_peak_hours_gets_the_base_price_alone():
    entry, _ = make_entry(tariffs=[SETUP[0]])

    assert [price.translation_key for price in tariff_prices(entry)] == [
        "tariff_base_price"
    ]


@pytest.mark.parametrize(
    "missing", [{"tariffs": None}, {"consumptions": None}, {"consumptions": []}]
)
def test_nothing_is_shown_without_tariffs_or_a_currency(missing):
    entry, _ = make_entry(**missing)

    assert tariff_prices(entry) == []
    assert tariff_plans(entry) == []


def test_only_the_plan_in_force_has_its_prices_open():
    entry, _ = make_entry()
    base, peak, offpeak = tariff_prices(entry)

    assert (base.available, peak.available, offpeak.available) == (
        False,
        True,
        True,
    )


def test_a_price_posts_its_plan_then_tells_the_entities():
    entry, sent = make_entry()
    peak = tariff_prices(entry)[1]

    asyncio.run(peak.async_set_native_value(0.28004))

    assert sent == [
        ("create", tariff.with_price(5, SETUP, tariff.PEAK, 0.28)),
        "told",
    ]


def test_the_plan_select_enables_the_other_plans_tariffs():
    entry, sent = make_entry()
    plan = TariffPlan(entry)

    assert plan.current_option == "peak_offpeak"
    assert plan.options == ["base", "peak_offpeak"]

    asyncio.run(plan.async_select_option("base"))

    assert sent == [("enable", [10]), "told"]


def test_a_refusal_is_a_message_and_nothing_is_sent():
    entry, sent = make_entry()
    base = TariffPrice(entry, tariff.BASE, "EUR")

    with pytest.raises(HomeAssistantError) as refused:
        asyncio.run(base.async_set_native_value(0.21))

    assert refused.value.translation_key == "tariff_other_plan"
    assert refused.value.translation_domain == tariff_entities.DOMAIN
    assert sent == []

"""The setup's energy tariffs : what is in force, and what a change posts.

Pinned on the one real answer there is, a heat pump's account on peak and
off-peak hours that had been on a base price before (2026-12-10), with the
ids changed. See docs/decisions.md.
"""

import pytest

from custom_components.cozytouch_cloud.magellan import tariff


def one(tariffId, mode, active, price, starts):
    return {
        "id": tariffId,
        "mode": mode,
        "consumptionType": 1,
        "active": active,
        "energyTariffLines": [
            {
                "energyPrice": price,
                "name": "",
                "energyTariffSchedules": [
                    {
                        "day": 7,
                        "energyTariffTimeSlots": [
                            {"startTime": start} for start in starts
                        ],
                    }
                ],
            }
        ],
    }


OFFPEAK_STARTS = ["3840", "45240"]
PEAK_STARTS = ["0", "27240", "50640"]
SETUP = [
    one(10, tariff.BASE, False, 0.2016, ["0"]),
    one(20, tariff.OFFPEAK, True, 0.204, OFFPEAK_STARTS),
    one(21, tariff.PEAK, True, 0.267, PEAK_STARTS),
]


def test_the_plan_is_the_one_whose_tariffs_are_active():
    assert tariff.plan(SETUP) == tariff.PLAN_PEAK_OFFPEAK
    assert tariff.plan([one(10, tariff.BASE, True, 0.2, ["0"])]) == tariff.PLAN_BASE
    assert tariff.plan([]) is None
    assert tariff.plan(None) is None


def test_a_price_is_read_off_the_current_tariff_of_its_mode():
    assert tariff.price(SETUP, tariff.PEAK) == 0.267
    assert tariff.price(SETUP, tariff.OFFPEAK) == 0.204
    # Not in force, but the last base price the setup had.
    assert tariff.price(SETUP, tariff.BASE) == 0.2016


def test_an_active_tariff_wins_over_a_newer_one_that_is_not():
    tariffs = [*SETUP, one(30, tariff.PEAK, False, 0.3, PEAK_STARTS)]

    assert tariff.current(tariffs, tariff.PEAK)["id"] == 21


def test_another_energy_is_not_read_as_electricity():
    gas = one(40, tariff.BASE, True, 0.08, ["0"]) | {"consumptionType": 2}

    assert tariff.electricity([gas]) == []


def test_a_peak_price_is_posted_with_its_off_peak_half_and_both_hours():
    """Off-peak first, as the app posts them."""
    posted = tariff.with_price(5, SETUP, tariff.PEAK, 0.28)

    assert [(each["mode"], each["setupId"]) for each in posted] == [(2, 5), (1, 5)]
    assert [each["energyTariffLines"][0]["energyPrice"] for each in posted] == [
        0.204,
        0.28,
    ]
    assert [
        [
            slot["startTime"]
            for slot in each["energyTariffLines"][0]["energyTariffSchedules"][0][
                "energyTariffTimeSlots"
            ]
        ]
        for each in posted
    ] == [OFFPEAK_STARTS, PEAK_STARTS]
    assert "name" not in posted[0]["energyTariffLines"][0]


def test_a_base_price_is_posted_alone():
    assert tariff.with_price(5, [], tariff.BASE, 0.21) == [
        {
            "setupId": 5,
            "consumptionType": 1,
            "mode": 0,
            "energyTariffLines": [
                {"energyPrice": 0.21, "energyTariffSchedules": tariff.ALL_DAY}
            ],
        }
    ]


def test_a_price_of_the_plan_not_in_force_is_refused():
    """Creating a tariff enables it, so this would change the plan."""
    with pytest.raises(tariff.TariffError) as refused:
        tariff.with_price(5, SETUP, tariff.BASE, 0.21)

    assert refused.value.key == "tariff_other_plan"


def test_a_peak_price_needs_hours_the_setup_already_has():
    with pytest.raises(tariff.TariffError):
        tariff.with_price(5, [SETUP[0]], tariff.PEAK, 0.28)


def test_a_plan_is_enabled_from_its_current_tariffs():
    assert tariff.ids_of(SETUP, tariff.PLAN_BASE) == [10]
    assert tariff.ids_of(SETUP, tariff.PLAN_PEAK_OFFPEAK) == [20, 21]

    with pytest.raises(tariff.TariffError):
        tariff.ids_of([SETUP[0]], tariff.PLAN_PEAK_OFFPEAK)


def test_only_the_prices_of_the_plan_in_force_can_be_set():
    """The others show unavailable, so their input is closed."""
    assert tariff.in_force(SETUP, tariff.PEAK)
    assert tariff.in_force(SETUP, tariff.OFFPEAK)
    assert not tariff.in_force(SETUP, tariff.BASE)
    # No plan yet : a first base price can be set.
    assert tariff.in_force([], tariff.BASE)

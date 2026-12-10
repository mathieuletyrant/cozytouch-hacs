"""The energy price the setup holds, and what the app writes to change it.

`GET /magellan/tariffs/?setupId=` answers every tariff the setup ever had,
the ones in force marked `active`. Read off one account's dump and the
Android app ; see docs/decisions.md for what is known and what is not.

Plain Python with no Home Assistant import, so a test can read it alone.
"""

from __future__ import annotations

ELECTRICITY = 1

BASE = 0
PEAK = 1
OFFPEAK = 2

PLAN_BASE = "base"
PLAN_PEAK_OFFPEAK = "peak_offpeak"
# In the order the app posts them.
PLANS = {PLAN_BASE: (BASE,), PLAN_PEAK_OFFPEAK: (OFFPEAK, PEAK)}

EVERY_DAY = 7
ALL_DAY = [{"day": EVERY_DAY, "energyTariffTimeSlots": [{"startTime": "0"}]}]


class TariffError(ValueError):
    """What was asked cannot be written from what the setup holds.

    `key` names the message Home Assistant shows for it.
    """

    def __init__(self, key: str) -> None:
        """Keep the message's key."""
        super().__init__(key)
        self.key = key


def electricity(tariffs) -> list[dict]:
    """The setup's electricity tariffs, whatever else the answer carries."""
    if not isinstance(tariffs, list):
        return []

    return [
        tariff
        for tariff in tariffs
        if isinstance(tariff, dict)
        and tariff.get("consumptionType") == ELECTRICITY
        and tariff.get("mode") in (BASE, PEAK, OFFPEAK)
        and isinstance(tariff.get("id"), int)
    ]


def current(tariffs, mode: int) -> dict | None:
    """The tariff in force for a mode, or else the last one the setup had."""
    ours = [tariff for tariff in electricity(tariffs) if tariff["mode"] == mode]
    if not ours:
        return None

    return max(ours, key=lambda tariff: (bool(tariff.get("active")), tariff["id"]))


def plan(tariffs) -> str | None:
    """Which plan is in force : every one of its modes has an active tariff."""
    active = {
        tariff["mode"] for tariff in electricity(tariffs) if tariff.get("active")
    }
    for name, modes in PLANS.items():
        if active == set(modes):
            return name

    return None


def in_force(tariffs, mode: int) -> bool:
    """Whether a mode belongs to the plan in force, or no plan is yet."""
    ours = PLAN_BASE if mode == BASE else PLAN_PEAK_OFFPEAK
    return plan(tariffs) in (None, ours)


def _lines(tariff: dict | None) -> list[dict]:
    lines = (tariff or {}).get("energyTariffLines")
    return [line for line in lines or [] if isinstance(line, dict)]


def price(tariffs, mode: int) -> float | None:
    """The price of a mode's current tariff, per kWh."""
    for line in _lines(current(tariffs, mode)):
        value = line.get("energyPrice")
        if isinstance(value, int | float):
            return value

    return None


def _input(setupId: int, mode: int, value: float, schedules: list) -> dict:
    return {
        "setupId": setupId,
        "consumptionType": ELECTRICITY,
        "mode": mode,
        "energyTariffLines": [
            {"energyPrice": value, "energyTariffSchedules": schedules}
        ],
    }


def _schedules(tariff: dict | None) -> list | None:
    for line in _lines(tariff):
        schedules = line.get("energyTariffSchedules")
        if isinstance(schedules, list) and schedules:
            return schedules

    return None


def with_price(setupId: int, tariffs, mode: int, value: float) -> list[dict]:
    """What to post so that `mode` costs `value`, its plan's other half kept.

    A plan is posted whole, as the app does, and only the plan in force :
    creating a tariff enables it. See docs/decisions.md.
    """
    if not in_force(tariffs, mode):
        raise TariffError("tariff_other_plan")

    if mode == BASE:
        schedules = _schedules(current(tariffs, BASE)) or ALL_DAY
        return [_input(setupId, BASE, value, schedules)]

    inputs = []
    for half in PLANS[PLAN_PEAK_OFFPEAK]:
        tariff = current(tariffs, half)
        schedules = _schedules(tariff)
        kept = price(tariffs, half)
        if schedules is None or kept is None:
            raise TariffError("tariff_no_hours")

        inputs.append(
            _input(setupId, half, value if half == mode else kept, schedules)
        )

    return inputs


def ids_of(tariffs, name: str) -> list[int]:
    """The tariffs to enable for a plan : the current one of each mode."""
    found = [current(tariffs, mode) for mode in PLANS[name]]
    if any(tariff is None for tariff in found):
        raise TariffError("tariff_never_set")

    return [tariff["id"] for tariff in found if tariff is not None]

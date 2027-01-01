"""What the consumption endpoint says about the day so far.

`GET /magellan/setups/<setupId>/consumptions?periodicity=daily` answers for
the setup, not for a device : one series per thing measured, each a list of
days. See docs/decisions.md for the accounts it was read off, what is known
and what is not.

Plain Python with no Home Assistant import, so a test can read it alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import datetime

ELECTRICITY = 1
WATER = 4

# The unit code each series has been seen with. A series arriving in another
# unit is left out rather than shown under a unit it does not have.
KWH = 1
LITRES = 2
UNIT_OF = {ELECTRICITY: KWH, WATER: LITRES}

# The tariff period of an electricity day, settled by price. Water reads 0.
PEAK = 1
OFFPEAK = 2

# What a series is for, as the accounts read so far use it. See
# docs/decisions.md.
HEATING = 1
HOT_WATER = 2

# Only 101 has been seen, on an account billed in euros.
CURRENCIES = {101: "EUR"}


@dataclass
class Day:
    """One series' latest day, per tariff period."""

    date: int
    quantity: dict[int, float] = field(default_factory=dict)
    cost: dict[int, float] = field(default_factory=dict)
    currency: str | None = None
    # Every tariff period the series has used on any day it carries, which is
    # what says whether a peak/off-peak split is worth an entity at all.
    modes: set[int] = field(default_factory=set)

    def total(self, what: str) -> float:
        """The whole day, every tariff period added up."""
        return round(sum(getattr(self, what).values()), 3)

    def of_mode(self, what: str, mode: int) -> float:
        """One tariff period ; a period the day does not report used nothing."""
        return round(getattr(self, what).get(mode, 0), 3)


def zones(payload) -> set[int]:
    """The zones a series is for ; none on a setup metered as a whole."""
    if not isinstance(payload, list):
        return set()

    return {
        series["zoneId"]
        for series in payload
        if isinstance(series, dict) and isinstance(series.get("zoneId"), int)
    }


def latest_days(payload, zoneId: int | None = None) -> dict[int, Day]:
    """The most recent day of every series this integration can read.

    Keyed by series type. Two series of one type -- two rooms, say -- are
    added together, on the latest day either reports ; `zoneId` keeps one
    zone's alone. An empty field on a day that is reported reads as zero, as
    it does in the app.
    """
    if not isinstance(payload, list):
        return {}

    periods_by_type: dict[int, list[tuple[dict, dict]]] = {}
    for series in payload:
        if not isinstance(series, dict):
            continue

        if zoneId is not None and series.get("zoneId") != zoneId:
            continue

        kind = series.get("type")
        if UNIT_OF.get(kind) is None or series.get("unit") != UNIT_OF[kind]:
            continue

        periods = series.get("consumptionPeriods")
        if not isinstance(periods, list):
            continue

        periods_by_type.setdefault(kind, []).extend(
            (series, period)
            for period in periods
            if isinstance(period, dict) and isinstance(period.get("date"), int)
        )

    days: dict[int, Day] = {}
    for kind, periods in periods_by_type.items():
        if not periods:
            continue

        day = Day(date=max(period["date"] for _, period in periods))
        for series, period in periods:
            mode = period.get("mode") or 0
            day.modes.add(mode)
            if period["date"] != day.date:
                continue

            for what, key in (("quantity", "consumedQuantity"), ("cost", "cost")):
                value = period.get(key)
                if isinstance(value, int | float):
                    bucket = getattr(day, what)
                    bucket[mode] = bucket.get(mode, 0) + value

            day.currency = day.currency or CURRENCIES.get(series.get("currency"))

        days[kind] = day

    return days


@dataclass
class Past:
    """The finished days of one thing measured, each under its own date."""

    label: str | None = None
    currency: str | None = None
    quantity: dict[datetime.date, float] = field(default_factory=dict)
    cost: dict[datetime.date, float] = field(default_factory=dict)


def _day_of(period) -> datetime.date | None:
    """The calendar day a period names, None where its date is not one."""
    stamp = period.get("date") if isinstance(period, dict) else None
    if not isinstance(stamp, int):
        return None
    try:
        # see docs/decisions.md
        return datetime.datetime.fromtimestamp(stamp, datetime.UTC).date()
    except (OverflowError, OSError, ValueError):
        return None


def finished_days(
    payload, today: datetime.date
) -> dict[tuple[int, int | None, int | None], Past]:
    """Every day before `today`, by series type, category and zone.

    Series that share all three are added up, as `latest_days` does : two
    heating circuits can read alike but for their values. A day without a
    value is left out rather than read as zero. See docs/decisions.md.
    """
    if not isinstance(payload, list):
        return {}

    found: dict[tuple[int, int | None, int | None], Past] = {}
    for series in payload:
        if not isinstance(series, dict):
            continue

        kind = series.get("type")
        if UNIT_OF.get(kind) is None or series.get("unit") != UNIT_OF[kind]:
            continue

        periods = series.get("consumptionPeriods")
        if not isinstance(periods, list):
            continue

        zoneId, category = (
            value if isinstance(value, int) else None
            for value in (series.get("zoneId"), series.get("category"))
        )
        past = found.setdefault((kind, category, zoneId), Past())
        if zoneId is not None:
            past.label = past.label or series.get("zoneLabel")
        past.currency = past.currency or CURRENCIES.get(series.get("currency"))

        for period in periods:
            date = _day_of(period)
            if date is None or date >= today:
                continue

            for what, key in (("quantity", "consumedQuantity"), ("cost", "cost")):
                value = period.get(key)
                if isinstance(value, int | float):
                    bucket = getattr(past, what)
                    bucket[date] = round(bucket.get(date, 0) + value, 6)

    return {key: past for key, past in found.items() if past.quantity}

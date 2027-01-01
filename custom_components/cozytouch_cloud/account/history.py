"""Each finished day of consumption, in Home Assistant's long-term statistics.

The sensors read the latest day when it arrives ; this puts every day the
answer carries on its own date. See docs/decisions.md, *The past days go to
the statistics*.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
import datetime
import logging
import math

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import (
    async_add_external_statistics,
    statistics_during_period,
)
from homeassistant.const import UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util, slugify

from . import consumption
from .const import DOMAIN
from .entry import CozytouchConfigEntry

_LOGGER = logging.getLogger(__name__)

EPOCH = datetime.datetime.fromtimestamp(0, datetime.UTC)

USES = {consumption.HEATING: "heating", consumption.HOT_WATER: "hot_water"}

UNITS = {
    consumption.ELECTRICITY: ("energy", UnitOfEnergy.KILO_WATT_HOUR),
    consumption.WATER: ("volume", UnitOfVolume.LITERS),
}


def hour_of(date: datetime.date, tz: datetime.tzinfo) -> datetime.datetime:
    """The hour a whole day is filed under : noon, which every day has once."""
    noon = datetime.datetime.combine(date, datetime.time(12), tzinfo=tz)
    return noon.astimezone(datetime.UTC).replace(minute=0)


def rows_to_write(
    held: Iterable[dict], days: dict[datetime.date, float], tz: datetime.tzinfo
) -> list[StatisticData]:
    """The rows to send so that `held` also says `days`.

    Nothing when it already does. Otherwise every row from the first day that
    is new or corrected, since each carries the total so far. A day held and
    no longer in `days` keeps its value : the cloud forgets, it does not undo.
    """
    rows: dict[datetime.date, tuple[datetime.datetime, float]] = {}
    sums: dict[datetime.date, float] = {}
    for row in held:
        start = dt_util.utc_from_timestamp(row["start"])
        date = start.astimezone(tz).date()
        rows[date] = (start, row.get("state") or 0)
        sums[date] = row.get("sum") or 0

    changed = [
        date
        for date, value in days.items()
        if date not in rows or not math.isclose(rows[date][1], value, abs_tol=1e-6)
    ]
    if not changed:
        return []

    for date in changed:
        start = rows[date][0] if date in rows else hour_of(date, tz)
        rows[date] = (start, days[date])

    first = min(changed)
    before = [date for date in sums if date < first]
    total = sums[max(before)] if before else 0.0

    written: list[StatisticData] = []
    for date in sorted(date for date in rows if date >= first):
        start, state = rows[date]
        total = round(total + state, 6)
        written.append(StatisticData(start=start, state=state, sum=total))
    return written


class ConsumptionHistory:
    """Keeps the statistics in step with what the endpoint last answered."""

    def __init__(self, hass: HomeAssistant, entry: CozytouchConfigEntry) -> None:
        """Init with nothing imported : the first poll compares everything."""
        self._hass = hass
        self._entry = entry
        self._seen: dict | None = None
        self._task: asyncio.Task | None = None

    def async_account_read(self) -> None:
        """After a poll : import in the background what it brought, if anything."""
        if "recorder" not in self._hass.config.components or (
            self._task is not None and not self._task.done()
        ):
            return

        account = self._entry.runtime_data.account
        past = consumption.finished_days(account.consumptions, dt_util.now().date())
        if not past or past == self._seen:
            return

        # Before the import : one that fails is made up for by the next day's,
        # which carries the month again, rather than retried every minute.
        self._seen = past
        self._task = self._entry.async_create_background_task(
            self._hass, self.async_import(past), f"{DOMAIN}_consumption_history"
        )

    async def async_import(self, past: dict) -> None:
        """Write what the statistics do not hold yet."""
        setup = self._entry.runtime_data.account.setup
        names = await async_get_translations(
            self._hass, self._hass.config.language, "common", {DOMAIN}
        )

        for (kind, category, zoneId), series in past.items():
            unit_class, unit = UNITS[kind]
            use = USES.get(category, f"use_{category}" if category else "all")
            if kind == consumption.WATER:
                use = f"water_{use}"
            where = "home" if zoneId is None else f"zone_{zoneId}"
            place = series.label or setup.get("name") or "Cozytouch"
            statistic = f"{setup.get('id')}_{where}_{use}"

            # The name of a use nobody has identified is the neutral one.
            label = USES.get(category, "energy")
            if kind == consumption.WATER:
                label = "water"
            await self._write(
                statistic,
                names.get(f"component.{DOMAIN}.common.history_{label}", "{place}"),
                place,
                series.quantity,
                unit_class,
                unit,
            )
            # Water is billed at 0 on every day seen : no cost is known for it.
            if kind == consumption.ELECTRICITY and series.currency and series.cost:
                await self._write(
                    f"{statistic}_cost",
                    names.get(
                        f"component.{DOMAIN}.common.history_{label}_cost", "{place}"
                    ),
                    place,
                    series.cost,
                    None,
                    series.currency,
                )

    async def _write(
        self,
        statistic: str,
        name: str,
        place: str,
        days: dict[datetime.date, float],
        unit_class: str | None,
        unit: str,
    ) -> None:
        """Bring one statistic up to date, leaving it alone when it is."""
        statistic_id = f"{DOMAIN}:{slugify(statistic)}"
        held = await get_instance(self._hass).async_add_executor_job(
            statistics_during_period,
            self._hass,
            EPOCH,
            None,
            {statistic_id},
            "hour",
            None,
            {"state", "sum"},
        )
        rows = rows_to_write(
            held.get(statistic_id, []), days, dt_util.get_default_time_zone()
        )
        if not rows:
            return

        _LOGGER.debug("%s : %d day(s) written", statistic_id, len(rows))
        async_add_external_statistics(
            self._hass,
            StatisticMetaData(
                mean_type=StatisticMeanType.NONE,
                has_sum=True,
                name=name.format(place=place),
                source=DOMAIN,
                statistic_id=statistic_id,
                unit_class=unit_class,
                unit_of_measurement=unit,
            ),
            rows,
        )

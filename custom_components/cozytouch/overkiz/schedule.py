"""A zone's weekly program, from the entity a service call names."""

from __future__ import annotations

import re

from homeassistant.exceptions import ServiceValidationError

from . import program
from .coordinator import OverkizCoordinator
from .devices import MAIN_PART, address, is_zone
from .writes import NotPossible

ENTITY = re.compile(r"^overkiz_(.+#\d+)_")


def _zone(coordinator: OverkizCoordinator, unique_id: str, side: str):
    """The zone an entity belongs to, its heat pump and its program's number."""
    found = ENTITY.match(unique_id)
    url = found.group(1) if found else ""
    zone = coordinator.data.get(url)
    main_url = f"{address(url)}#{MAIN_PART}"
    main = coordinator.data.get(main_url)
    if zone is None or main is None or not is_zone(zone):
        raise ServiceValidationError("A program belongs to a zone : name one")

    number = program.number_of(zone, main, side)
    if number is None:
        raise ServiceValidationError(f"That zone follows no {side} program")
    return main_url, main, number


def periods_of(coordinator: OverkizCoordinator, unique_id: str, side: str) -> dict:
    """The week a zone follows on a side, day by day."""
    _, main, number = _zone(coordinator, unique_id, side)
    return program.week_of(main, number)


async def async_set_periods(
    coordinator: OverkizCoordinator,
    unique_id: str,
    side: str,
    days: list[str],
    periods: list[dict],
) -> None:
    """Give some days of a zone's program the same comfort periods."""
    main_url, main, number = _zone(coordinator, unique_id, side)
    try:
        commands = program.set_days(main, number, days, periods)
    except NotPossible as err:
        raise ServiceValidationError(f"Not possible: {err}") from err

    await coordinator.async_execute(
        {main_url: commands}, {main_url: program.refresh(main, number)}
    )

"""An absence on an Overkiz appliance, from the entity a service call names."""

from __future__ import annotations

from datetime import datetime

from homeassistant.exceptions import ServiceValidationError

from . import writes
from .coordinator import OverkizCoordinator
from .devices import MAIN_PART, address

PREFIX = "overkiz_"


def is_ours(unique_id: str | None) -> bool:
    """Whether a unique id is one this half made."""
    return bool(unique_id) and unique_id.startswith(PREFIX)


def _main_url(unique_id: str) -> str:
    url = unique_id.removeprefix(PREFIX).rpartition("_")[0]
    return f"{address(url)}#{MAIN_PART}"


async def async_set_absence(
    coordinator: OverkizCoordinator,
    unique_ids: list[str],
    start: datetime | None,
    end: datetime | None,
) -> None:
    """Date an absence on each appliance named, or end it with no dates.

    The dates are local, as the app's are.
    """
    commands = {}
    for url in dict.fromkeys(_main_url(unique_id) for unique_id in unique_ids):
        main = coordinator.data.get(url)
        if main is None:
            raise ServiceValidationError("That appliance is no longer listed")
        try:
            if start is None or end is None:
                commands[url] = writes.cancel_absence(main)
            else:
                commands[url] = writes.absence(main, start, end)
        except writes.NotPossible as err:
            raise ServiceValidationError(f"Not possible: {err}") from err

    await coordinator.async_execute(commands)

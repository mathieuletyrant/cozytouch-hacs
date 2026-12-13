"""The two dates of an absence : picked here, sent by the absence switch."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.datetime import DateTimeEntity
from homeassistant.util import dt as dt_util

from .. import absence
from ..coordinator import OverkizCoordinator
from ..devices import declared
from .entity import OverkizEntity


class OverkizAbsenceDate(OverkizEntity, DateTimeEntity):
    """One end of an appliance's absence."""

    def __init__(self, coordinator: OverkizCoordinator, url: str, bound: str) -> None:
        """Under the appliance's own tile."""
        super().__init__(coordinator, url, url, absence.STATES[bound])
        self._bound = bound
        self._attr_translation_key = f"overkiz_absence_{bound}"

    @property
    def native_value(self) -> datetime | None:
        """The date picked and not sent yet, else the appliance's."""
        return absence.chosen(self.coordinator, self._url, self._bound)

    async def async_set_value(self, value: datetime) -> None:
        """Keep the date ; an absence already set is sent again with it."""
        held = self.coordinator.absence_dates.setdefault(self._url, {})
        held[self._bound] = dt_util.as_local(value)
        device = self.device
        if device is not None and absence.is_away(device):
            await absence.async_start(self.coordinator, self._url)
        self.async_write_ha_state()


def build_datetimes(coordinator: OverkizCoordinator) -> list[OverkizAbsenceDate]:
    """A start and an end per appliance that dates its absences."""
    return [
        OverkizAbsenceDate(coordinator, url, bound)
        for url, device in coordinator.data.items()
        if absence.is_dated_here(device)
        for bound, name in absence.STATES.items()
        if declared(device, name)
    ]

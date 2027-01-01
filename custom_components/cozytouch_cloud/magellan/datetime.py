"""The two dates of an absence, to pick before switching it on."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.datetime import DateTimeEntity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from ..account.entry import CozytouchConfigEntry
from .entity import CapabilityEntity
from .hub import Hub, add_capability_entities
from .infos import CapabilityInfos, CapabilityType


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a start and an end to every device that switches the absence."""
    add_capability_entities(
        config_entry,
        async_add_entities,
        {CapabilityType.AWAY_MODE_TIMESTAMPS: _absence_dates},
    )


def _absence_dates(
    coordinator: Hub, capability: CapabilityInfos, subentry_id: str
) -> list[CozytouchAwayModeDateTime]:
    """The two ends of the away window, which are one capability."""
    # The switch is what sends a window : a device reporting the pair without
    # one can be read, not set. See docs/decisions.md.
    if not coordinator.away_mode_switches():
        return []

    return [
        CozytouchAwayModeDateTime(coordinator, capability, subentry_id, index)
        for index in range(len(capability.timestamps))
    ]


class CozytouchAwayModeDateTime(CapabilityEntity, DateTimeEntity):
    """One end of the absence window : 0 is its start, 1 its end."""

    def __init__(
        self,
        coordinator: Hub,
        capability: CapabilityInfos,
        subentry_id: str,
        bound: int,
    ) -> None:
        """Name the entity after its end, since both share one capability."""
        super().__init__(coordinator, capability, subentry_id)
        self._bound = bound
        self._attr_unique_id = f"{subentry_id}_{bound}"
        self._attr_translation_key = capability.timestamps[bound].name
        self._attr_icon = capability.timestamps[bound].icon

    @property
    def native_value(self) -> datetime | None:
        """The date held, unknown once past while no absence is on.

        See docs/decisions.md.
        """
        held = self.coordinator.away_window[self._bound]
        if not held or held < 0:
            return None

        minute = dt_util.now().replace(second=0, microsecond=0).timestamp()
        if held <= minute and not self.coordinator.is_away():
            return None
        return datetime.fromtimestamp(held, tz=dt_util.DEFAULT_TIME_ZONE)

    async def async_set_value(self, value: datetime) -> None:
        """Keep the date, or send the window while the absence is on."""
        await self.coordinator.set_away_mode_bound(self._bound, int(value.timestamp()))
        self.async_write_ha_state()

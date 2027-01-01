"""The entity that stands for one capability of one device.

Every platform builds its own on top of it, so what a row declares of itself
-- its name, its place on the device page, whether it starts enabled -- is
read here once. See docs/decisions.md, *The inherited lines were rewritten*.
"""

from __future__ import annotations

from typing import Any

from homeassistant.const import EntityCategory

from ..account.const import UNIQUE_ID_PREFIX
from .hub import CozytouchDeviceEntity, Hub
from .infos import CapabilityCategory, CapabilityInfos

ENTITY_CATEGORIES = {
    CapabilityCategory.DIAG: EntityCategory.DIAGNOSTIC,
    CapabilityCategory.CONFIG: EntityCategory.CONFIG,
}


class CapabilityEntity(CozytouchDeviceEntity):
    """One capability, as the row mapping it describes it."""

    # What keeps two entities over one capability apart in the registry. A
    # unique id is a promise : none of these may change.
    _id_kind = ""

    def __init__(
        self, coordinator: Hub, capability: CapabilityInfos, subentry_id: str
    ) -> None:
        """Take from the row what Home Assistant registers the entity with."""
        super().__init__(coordinator, subentry_id)
        self._capability = capability

        self._attr_unique_id = (
            f"{UNIQUE_ID_PREFIX}_{subentry_id}_{self._id_kind}{capability.capabilityId}"
        )
        self._attr_translation_key = capability.name
        self._attr_entity_category = ENTITY_CATEGORIES.get(capability.get("category"))
        # Off for what a device says about itself : named and searchable, but
        # holding no state until somebody wants it.
        self._attr_entity_registry_enabled_default = capability.get(
            "enabled_by_default", True
        )
        if icon := capability.get("icon"):
            self._attr_icon = icon

    def _reported(self) -> Any:
        """What the device last said for this capability."""
        return self.coordinator.get_capability_value(self._capability.capabilityId)

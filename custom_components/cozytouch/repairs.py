"""The repair somebody walks through : the move to cozytouch_cloud.

The issues the devices raise are `magellan/issues.py`'s. See
docs/decisions.md.
"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import issue_registry as ir

from .magellan.const import DOMAIN
from .move import async_prepare_move


class MoveFlow(RepairsFlow):
    """Hand the account to cozytouch_cloud, then say how to reinstall."""

    def __init__(self, entry_id: str | None, version: str) -> None:
        """Remember which entry moves."""
        self._entry_id = entry_id
        self._version = version

    async def async_step_init(self, user_input=None) -> FlowResult:
        """Say what is about to happen, and that it cannot wait."""
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None) -> FlowResult:
        """Move on confirmation."""
        if user_input is None:
            return self.async_show_form(
                step_id="confirm",
                data_schema=vol.Schema({}),
                description_placeholders={"version": self._version},
            )

        entry = (
            self.hass.config_entries.async_get_entry(self._entry_id)
            if self._entry_id
            else None
        )
        if entry is None or entry.domain != DOMAIN:
            return self.async_abort(reason="entry_gone")

        await async_prepare_move(self.hass, entry)
        return await self.async_step_reinstall()

    async def async_step_reinstall(self, user_input=None) -> FlowResult:
        """The part only the user can do : uninstall, install, restart."""
        if user_input is None:
            return self.async_show_form(
                step_id="reinstall",
                data_schema=vol.Schema({}),
                description_placeholders={"version": self._version},
            )
        return self.async_create_entry(data={})


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict | None
) -> RepairsFlow:
    """The only fixable issue is the move."""
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    placeholders = (issue.translation_placeholders if issue else None) or {}
    return MoveFlow(
        (data or {}).get("entry_id"), str(placeholders.get("version", ""))
    )

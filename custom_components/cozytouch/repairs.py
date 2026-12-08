"""Repair issues the integration raises about itself.

A model the table does not know is asked about at the one moment it is obvious
the mapping is missing, with the report already written. See docs/decisions.md.
"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components.repairs import RepairsFlow
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import issue_registry as ir

from .account import device_urls
from .const import DOMAIN
from .move import async_prepare_move

ISSUE_TRACKER = "https://github.com/mathieuletyrant/cozytouch-hacs/issues"

# The device report form, opened rather than the bare issue list. Somebody
# arriving from a notice has not decided to write a report yet -- they were
# told by Home Assistant -- and the form is what says which three things the
# answer needs. See docs/decisions.md.
DEVICE_REPORT = ISSUE_TRACKER + "/new?template=device_report.yml"


# One issue per device and code, so two faults on one boiler read as two and
# a cleared one goes away on its own. See docs/decisions.md.
FAULT_ISSUE = "fault_{subentry_id}_{code}"

# One issue for the whole account, not one per device and not one per id: the
# answer to all of them is the same single file. See docs/decisions.md.
UNNAMED_ISSUE = "unnamed_capabilities"

# One per device the app drives over Overkiz, pointing at the official
# integration. See docs/decisions.md.
OVERKIZ_ISSUE = "overkiz_{subentry_id}"
OVERKIZ_INTEGRATION = "https://www.home-assistant.io/integrations/overkiz/"



def async_check_faults(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Raise, or clear, an issue per fault the account's devices report.

    Not fixable : nothing Home Assistant does settles a hydraulic pressure
    fault. The issue is there to say, in the vendor's words, what the device
    is complaining about. See docs/decisions.md.
    """
    raised: set[str] = set()

    unnamed: set[int] = set()
    devices = 0
    for hub in entry.runtime_data.hubs.values():
        # The suppressed ones are somebody's decision, not a gap, so they are
        # not what this asks about. See docs/decisions.md.
        _, _, ids = hub.get_capability_names()
        if ids:
            devices += 1
            unnamed.update(ids)

    if unnamed:
        raised.add(UNNAMED_ISSUE)
        ir.async_create_issue(
            hass,
            DOMAIN,
            UNNAMED_ISSUE,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            learn_more_url=DEVICE_REPORT,
            translation_key="unnamed_capabilities",
            translation_placeholders={
                "count": str(len(unnamed)),
                "devices": str(devices),
                "ids": ", ".join(str(capabilityId) for capabilityId in sorted(unnamed)),
            },
        )

    for subentry_id, hub in entry.runtime_data.hubs.items():
        subentry = entry.subentries.get(subentry_id)
        for described in hub.get_faults().values():
            for fault in described:
                issue_id = FAULT_ISSUE.format(
                    subentry_id=subentry_id, code=fault["code"]
                )
                raised.add(issue_id)
                ir.async_create_issue(
                    hass,
                    DOMAIN,
                    issue_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key="device_fault",
                    translation_placeholders={
                        "device_name": subentry.title if subentry else "",
                        "code": fault["code"],
                        "label": fault["label"],
                        # Kept on one line: a repair card renders markdown, and
                        # the vendor's newlines turn into one run-on paragraph
                        # either way.
                        "repair": fault["repair"] or "-",
                    },
                )

    account = entry.runtime_data.account
    overkiz = device_urls(account.consumptions)
    already_open = _open_issues(hass)
    for subentry_id, subentry in entry.subentries.items():
        deviceId = subentry.data.get("deviceId")
        if deviceId not in overkiz:
            continue
        issue_id = OVERKIZ_ISSUE.format(subentry_id=subentry_id)
        # The mark alone is no reason : writes have to have failed, and none
        # landed. Kept while nothing new is known. See docs/decisions.md.
        writes = [w for w in account.writes if w.get("deviceId") == deviceId]
        if any(w.get("landed") for w in writes):
            continue
        if not writes and issue_id not in already_open:
            continue
        raised.add(issue_id)
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            learn_more_url=OVERKIZ_INTEGRATION,
            translation_key="overkiz_device",
            translation_placeholders={"device_name": subentry.title},
        )

    # A fault that cleared, or a device that left, takes its issue with it.
    # The sweep covers every issue this integration has open, not only the
    # faults, so the unknown-model repairs an older version raised go with
    # them rather than sitting there forever.
    for issue_id in _open_issues(hass) - raised:
        ir.async_delete_issue(hass, DOMAIN, issue_id)


def _open_issues(hass: HomeAssistant) -> set[str]:
    """The issues this sweep is allowed to clear.

    `unnamed_capabilities` clears itself the moment the mapping names the last
    of them, which is the whole point of raising it.

    `unknown_model_` is there for the repairs an older version raised, which
    nothing creates any more : a device is typed from what it reports now, so
    the dialog that asked someone to find a model id has no question left to
    ask. Without this they would sit in Repairs forever. Anything else this
    integration opens is left alone. See docs/decisions.md.
    """
    registry = ir.async_get(hass)
    return {
        issue_id
        for (domain, issue_id) in registry.issues
        if domain == DOMAIN
        and issue_id.startswith(
            ("fault_", "overkiz_", "unknown_model_", UNNAMED_ISSUE)
        )
    }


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

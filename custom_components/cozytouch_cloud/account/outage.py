"""Whether Atlantic's cloud is down for everybody, and the notice that says so.

Asked only while the account's polls fail. See docs/decisions.md, *An
unanswered request keeps the session*.
"""

from __future__ import annotations

import logging

from aiohttp import ClientError, ClientTimeout

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

# One for every account : the cloud that went down is the same one. Raised
# only when the status page agrees, never on a failed poll alone. See
# docs/decisions.md.
OUTAGE_ISSUE = "atlantic_outage"
STATUS_PAGE = "https://status.cozytouch.workers.dev"
STATUS_TIMEOUT = ClientTimeout(total=10)


async def async_cloud_status(hass: HomeAssistant) -> str | None:
    """What the unofficial status page says of Atlantic's cloud, or None.

    Asked only while a poll is failing, and never trusted for anything but the
    notice : the page going down must not cost the integration anything.
    """
    try:
        async with async_get_clientsession(hass).get(
            STATUS_PAGE + "/api/status", timeout=STATUS_TIMEOUT
        ) as response:
            if response.status != 200:
                return None
            body = await response.json()
    except (TimeoutError, ClientError, ValueError) as err:
        _LOGGER.debug("The status page did not answer: %s", err)
        return None

    status = body.get("status") if isinstance(body, dict) else None
    return status if isinstance(status, str) else None


def async_raise_outage(hass: HomeAssistant) -> None:
    """Say the cloud is down for everybody, not for this installation."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        OUTAGE_ISSUE,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        learn_more_url=STATUS_PAGE,
        translation_key="atlantic_outage",
        translation_placeholders={"status_page": STATUS_PAGE},
    )


def async_clear_outage(hass: HomeAssistant) -> None:
    """Atlantic answered : the notice goes, whoever raised it."""
    ir.async_delete_issue(hass, DOMAIN, OUTAGE_ISSUE)

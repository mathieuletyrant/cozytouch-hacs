"""The account's beat : the one thing on a clock.

See docs/decisions.md.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .account import (
    CozytouchAccount,
    CozytouchApiError,
    CozytouchRateLimited,
    CozytouchUnavailable,
)
from .outage import async_clear_outage, async_cloud_status, async_raise_outage

_LOGGER = logging.getLogger(__name__)

# How often the account asks Atlantic for the setup view, in seconds. See
# docs/decisions.md.
POLL_INTERVAL = 60

# How long after a write the account is read a second time, in seconds. The
# first read is immediate : both planes carry the new value the moment the
# execution completes, measured. See docs/decisions.md.
WRITE_SETTLE_DELAY = 15

# How often a failing account asks the status page whether the outage is
# Atlantic's, in seconds. See docs/decisions.md.
STATUS_INTERVAL = 300


def poll_interval(rate_limit: int | None) -> timedelta:
    """How often to poll : a minute, or longer where the account allows less.

    The ceiling is `rateLimit` read as requests per minute. See
    docs/decisions.md.
    """
    seconds = POLL_INTERVAL

    if rate_limit and rate_limit > 0:
        # One request per interval is the whole steady-state cost, so the
        # budget is spent when the interval drops below 60 / rateLimit.
        allowed = 60 / rate_limit
        if seconds < allowed:
            seconds = int(allowed) + 1

    return timedelta(seconds=seconds)


class AccountCoordinator(DataUpdateCoordinator):
    """The one thing on a beat : re-read the setup view, tell every hub.

    The hubs stay coordinators with no schedule of their own, and are pushed to
    from here. A hub is whatever follows the poll : `async_account_updated`
    and `async_set_update_error` are all that is asked of one, with
    `async_update_listeners` while an outage is held. See docs/decisions.md.
    """

    # When the status page may be asked again, on the monotonic clock.
    _status_due: float = 0.0

    def __init__(
        self,
        hass: HomeAssistant,
        account: CozytouchAccount,
        config_entry: ConfigEntry,
        hubs: dict[str, Any],
        published: Callable[[], None] | None = None,
    ) -> None:
        """Init the account coordinator.

        `published` is called after every poll the hubs were told of.
        """
        super().__init__(
            hass,
            _LOGGER,
            # Not the username : this name reaches every debug line written.
            config_entry=config_entry,
            name="Cozytouch_" + config_entry.entry_id,
            update_interval=poll_interval(account.rate_limit),
        )
        self._account = account
        self._hubs = hubs
        self._published = published
        self._entry = config_entry
        self._settle_unsubs: list[Callable[[], None]] = []
        config_entry.async_on_unload(self.async_cancel_settle)

        # Without a listener of its own, this coordinator never reschedules
        # and no poll follows setup's first one. See docs/decisions.md.
        self.async_add_listener(lambda: None)

    async def async_after_write(self) -> None:
        """Re-read the account after somebody wrote something.

        The device written to refreshes itself; this is what its siblings get,
        since a capability can be the whole home's. Immediately, because the
        cloud already holds the value, and once more later for what the device
        derives from it afterwards. See docs/decisions.md.
        """
        self.async_cancel_settle()
        self._settle_unsubs = [
            async_call_later(self.hass, WRITE_SETTLE_DELAY, self._settle_tick)
        ]
        await self.async_request_refresh()

    def async_cancel_settle(self) -> None:
        """Drop whatever a previous write scheduled."""
        for unsub in self._settle_unsubs:
            unsub()
        self._settle_unsubs = []

    async def _settle_tick(self, _now) -> None:
        """The settling read, for the values a write leads to rather than sets."""
        await self.async_refresh()

    async def _async_update_data(self) -> None:
        """Read the setup view once, and hand it to every device."""
        self._account.check_token()

        if not self._account.online:
            if not await self._account.connect_or_auth_failed():
                await self._unanswered(
                    UpdateFailed("Cannot connect to Atlantic Cozytouch API")
                )
                return

            # connect() reads the setup view itself, so this round is done.
            await self._account.refresh_consumptions()
            await self._account.refresh_tariffs()
            await self._publish()
            return

        try:
            await self._account.refresh_setup()
        except CozytouchRateLimited as err:
            # Not an UpdateFailed : see docs/decisions.md.
            _LOGGER.debug("Poll skipped, backing off : %s", err)
            return
        except CozytouchUnavailable as err:
            await self._unanswered(UpdateFailed(str(err)))
            return
        except CozytouchApiError as err:
            self._publish_error(UpdateFailed(str(err)))
            raise UpdateFailed(str(err)) from err

        # On its own, slower clock ; a no-op on most polls. See
        # docs/decisions.md.
        await self._account.refresh_consumptions()
        await self._account.refresh_tariffs()
        await self._publish()

    async def _unanswered(self, err: UpdateFailed) -> None:
        """A poll that got no answer : hold the last values, or give up.

        Within `OUTAGE_GRACE` of the last read the entities keep their values
        and only the connectivity sensors move ; past it, or with nothing ever
        read, every device goes unavailable as before. See docs/decisions.md.
        """
        await self._check_status_page()

        if self._account.holding():
            _LOGGER.debug("Holding the last values : %s", err)
            for hub in self._hubs.values():
                hub.async_update_listeners()
            return

        self._publish_error(err)
        raise err

    async def _check_status_page(self) -> None:
        """Raise the outage notice when the status page says it is Atlantic's.

        Only while polls fail, at most every `STATUS_INTERVAL`, and only when
        something did fail to answer. See docs/decisions.md.
        """
        if self.hass is None or not self._account.failures:
            return

        now = time.monotonic()
        if now < self._status_due:
            return
        self._status_due = now + STATUS_INTERVAL

        if await async_cloud_status(self.hass) == "outage":
            async_raise_outage(self.hass)

    async def _publish(self) -> None:
        """Tell every hub its device has a fresh capability list."""
        if self.hass is not None:
            async_clear_outage(self.hass)
        self._status_due = 0.0

        for hub in self._hubs.values():
            await hub.async_account_updated()

        # Once the hubs have read the poll, not once per hub: the check looks
        # at the whole account, and only once it has one to look at.
        if (
            self._published is not None
            and getattr(self._entry, "runtime_data", None) is not None
        ):
            self._published()

    def _publish_error(self, err: Exception) -> None:
        """Mark every device unavailable, since the account they share failed."""
        for hub in self._hubs.values():
            hub.async_set_update_error(err)

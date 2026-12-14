"""Services for the Atlantic Cozytouch integration."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import (
    config_validation as cv,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.service import async_set_service_schema
from homeassistant.util import dt as dt_util

from .account.const import DOMAIN, LEGACY_DOMAIN
from .magellan.const import PROGRAM_BLOCKS, PROGRAM_DAYS, WRITABLE_PROGRAM_BLOCKS
from .magellan.program import (
    MAX_SLOTS,
    build_matrix,
    parse_periods,
    parse_slots,
    period_week_of,
    slot_limit,
    stores_extended,
    where_stored,
)
from .overkiz import absence as overkiz_absence, schedule as overkiz_schedule

_LOGGER = logging.getLogger(__name__)

SERVICE_SET_SCHEDULE = "set_schedule"
SERVICE_GET_SCHEDULE = "get_schedule"
SERVICE_SET_AWAY_MODE = "set_away_mode"
SERVICE_CLEAR_AWAY_MODE = "clear_away_mode"

# Shortcuts the day picker offers next to the seven days. Expanded here rather
# than in the frontend, so a YAML automation gets them too.
DAY_GROUPS = {
    "all": PROGRAM_DAYS,
    "weekdays": PROGRAM_DAYS[:5],
    "weekend": PROGRAM_DAYS[5:],
}



def expand_days(days: list[str]) -> list[str]:
    """Turn the group shortcuts into the days they stand for.

    Public because llm.py merges a period into one day at a time, so it needs
    the days a shortcut stands for before it can read them.

    Runs as the last step of the validator so that everything downstream only
    ever sees a day name, and so "weekend" plus "sunday" -- or "monday" twice
    -- still writes each capability once.
    """
    named = {day for item in days for day in DAY_GROUPS.get(item, [item])}
    return [day for day in PROGRAM_DAYS if day in named]


SET_SCHEDULE_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_ids,
        vol.Required("program"): vol.In(WRITABLE_PROGRAM_BLOCKS),
        # vol.All is a pipeline, so the length check has to run before the
        # expansion -- afterwards a group has already become several days,
        # and an empty list is the only thing left that it could catch.
        vol.Required("days"): vol.All(
            cv.ensure_list,
            vol.Length(min=1),
            [vol.In([*PROGRAM_DAYS, *DAY_GROUPS])],
            expand_days,
        ),
        vol.Exclusive("slots", "day"): vol.All(
            cv.ensure_list,
            vol.Length(min=1, max=MAX_SLOTS),
            [
                vol.Schema(
                    {
                        vol.Required("time"): cv.time,
                        vol.Required("temperature"): vol.Coerce(float),
                    }
                )
            ],
        ),
        # A day of comfort periods, for a zone that holds its program that
        # way ; an empty list is a day with none. See docs/decisions.md.
        vol.Exclusive("periods", "day"): vol.All(
            cv.ensure_list,
            [
                vol.Schema(
                    {
                        vol.Required("start"): cv.time,
                        vol.Required("end"): cv.time,
                    }
                )
            ],
        ),
    }
)

GET_SCHEDULE_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_ids,
        vol.Required("program"): vol.In(WRITABLE_PROGRAM_BLOCKS),
    }
)


SET_AWAY_MODE_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required("entity_id"): cv.entity_ids,
            vol.Optional("start"): cv.datetime,
            vol.Exclusive("end", "return"): cv.datetime,
            vol.Exclusive("duration", "return"): cv.positive_time_period,
        }
    ),
    cv.has_at_least_one_key("end", "duration"),
)

CLEAR_AWAY_MODE_SCHEMA = vol.Schema({vol.Required("entity_id"): cv.entity_ids})

# Where a window with no start begins, as the switch does.
AWAY_MODE_LEAD = timedelta(minutes=1)


def away_window(data: dict, now: datetime) -> tuple[int, int]:
    """The two timestamps a set_away_mode call stands for.

    A naive date is the Home Assistant time zone's, which is what the date
    picker and a template both mean by one.
    """
    start = data.get("start", now + AWAY_MODE_LEAD)
    end = data["end"] if "end" in data else start + data["duration"]

    timestampStart = int(dt_util.as_timestamp(start))
    timestampEnd = int(dt_util.as_timestamp(end))

    if timestampEnd <= timestampStart:
        raise ServiceValidationError("The absence has to end after it starts")

    if timestampEnd <= now.timestamp():
        raise ServiceValidationError("That absence would already be over")

    return timestampStart, timestampEnd


def _overkiz_of(hass: HomeAssistant, entry_id: str | None):
    """The Overkiz coordinator of a loaded entry, refusing any other."""
    entry = hass.config_entries.async_get_entry(entry_id or "")
    loaded = entry is not None and entry.state is ConfigEntryState.LOADED
    overkiz = entry.runtime_data.overkiz if loaded else None
    if overkiz is None:
        raise ServiceValidationError(
            "The Cozytouch entry behind that entity is not loaded"
        )
    return overkiz


def _overkiz_entity(hass: HomeAssistant, entity_id: str):
    """An Overkiz entity's coordinator and unique id, None for any other."""
    found = er.async_get(hass).async_get(entity_id)
    unique_id = getattr(found, "unique_id", None)
    if not overkiz_absence.is_ours(unique_id):
        return None

    return _overkiz_of(hass, found.config_entry_id), unique_id


async def _overkiz_absence(
    hass: HomeAssistant,
    entity_ids: list[str],
    start: datetime | None,
    end: datetime | None,
) -> list[str]:
    """Send the absence to the Overkiz appliances named ; the other targets.

    An entity of the Overkiz half has no hub : its appliance takes the
    absence itself. See docs/decisions.md.
    """
    registry = er.async_get(hass)
    others = []
    by_entry: dict[str, list[str]] = {}
    for entity_id in entity_ids:
        found = registry.async_get(entity_id)
        unique_id = getattr(found, "unique_id", None)
        if not overkiz_absence.is_ours(unique_id):
            others.append(entity_id)
            continue
        by_entry.setdefault(found.config_entry_id or "", []).append(unique_id)

    for entry_id, unique_ids in by_entry.items():
        overkiz = _overkiz_of(hass, entry_id)
        await overkiz_absence.async_set_absence(overkiz, unique_ids, start, end)

    return others


def _away_hubs(hass: HomeAssistant, entity_ids: list[str]) -> list:
    """One hub per account among the targets, refusing a device with no switch.

    The window is the account's, so two targets on one account are one write.
    """
    hubs: dict[int, Any] = {}
    for entity_id in entity_ids:
        hub = _resolve_hub(hass, entity_id)
        if not hub.away_mode_switches():
            raise ServiceValidationError(
                f"{entity_id} is on a device that does not switch the absence; "
                "target the away mode switch of its gateway"
            )

        hubs.setdefault(id(hub.account), hub)

    return list(hubs.values())




def _resolve_hub(hass: HomeAssistant, entity_id: str):
    """Find the hub behind an entity."""
    registry_entry = er.async_get(hass).async_get(entity_id)
    if registry_entry is None:
        raise ServiceValidationError(
            f"There is no entity called {entity_id}. Check the exact id in "
            "Developer tools > States -- renaming an entity does not change it."
        )

    # Two separate things to rule out, which the old hass.data lookup conflated:
    # an entity from another integration, and one of ours whose entry is not
    # loaded and therefore has no hub on it yet.
    entry = hass.config_entries.async_get_entry(registry_entry.config_entry_id or "")
    if entry is None or entry.domain != DOMAIN:
        raise ServiceValidationError(
            f"{entity_id} is provided by {registry_entry.platform}, not by "
            "Cozytouch"
        )

    if entry.state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(
            f"The Cozytouch entry behind {entity_id} is not loaded ({entry.state})"
        )

    # A device is a subentry of its account, and the hub that drives it is
    # keyed on that subentry. An entity with no subentry is one this
    # integration did not build under the shape it builds them today.
    hub = entry.runtime_data.hubs.get(registry_entry.config_subentry_id or "")
    if hub is None:
        raise ServiceValidationError(
            f"{entity_id} is not attached to a Cozytouch device this entry "
            "drives; remove it and add the device again"
        )

    return hub




def _block_of(hub, entity_id: str, program: str) -> int:
    """Where this device stores a program, refusing one it does not hold."""
    first = where_stored(hub, program)
    if first is None and period_week_of(hub, program) is not None:
        raise ServiceValidationError(
            f"{entity_id} holds its {program} program as comfort periods, "
            "which the Cozytouch cloud lets nobody but the app write: read it "
            "with get_schedule, change it from the app"
        )

    if first is None:
        runs = " or ".join(str(candidate) for candidate in PROGRAM_BLOCKS[program])
        raise ServiceValidationError(
            f"{entity_id} reports no {program} program: it starts none of the "
            f"seven-day runs at {runs}"
        )

    return first


def _legacy(hass: HomeAssistant, name: str, handler):
    """A service under its old name : it answers, and says it moved."""

    async def _call(call: ServiceCall):
        _LOGGER.warning(
            "%s.%s is now %s.%s ; the old name will stop answering",
            LEGACY_DOMAIN,
            name,
            DOMAIN,
            name,
        )
        ir.async_create_issue(
            hass,
            DOMAIN,
            f"legacy_service_{name}",
            is_fixable=False,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="legacy_service",
            translation_placeholders={
                "old": f"{LEGACY_DOMAIN}.{name}",
                "new": f"{DOMAIN}.{name}",
            },
        )
        return await handler(call)

    return _call


@callback
def async_register_services(hass: HomeAssistant, *, old_names: bool = True) -> None:
    """Register the integration services, once for all config entries.

    `old_names` is False while other code answers under the old domain.
    """
    if hass.services.has_service(DOMAIN, SERVICE_SET_SCHEDULE):
        return

    async def async_set_schedule(call: ServiceCall) -> None:
        """Write the same day program to every requested day."""
        slots = call.data.get("slots")
        periods = call.data.get("periods")
        program = call.data["program"]
        if slots is None and periods is None:
            raise ServiceValidationError("Give the day its slots or its periods")

        for entity_id in call.data["entity_id"]:
            if found := _overkiz_entity(hass, entity_id):
                if periods is None:
                    raise ServiceValidationError(
                        f"{entity_id} holds comfort periods : give `periods`, "
                        "a start and an end each, three a day at most"
                    )
                await overkiz_schedule.async_set_periods(
                    *found, program, call.data["days"], periods
                )
                continue

            if slots is None:
                raise ServiceValidationError(
                    f"{entity_id} holds setpoints : give `slots`, a time and "
                    "a temperature each"
                )

            hub = _resolve_hub(hass, entity_id)
            first = _block_of(hub, entity_id, program)

            limit = slot_limit(hub)
            if len(slots) > limit:
                raise ServiceValidationError(
                    f"{entity_id} holds {limit} slots a day at most, "
                    f"{len(slots)} were given"
                )

            value = build_matrix(slots, stores_extended(first))
            for day in call.data["days"]:
                capabilityId = first + PROGRAM_DAYS.index(day)
                _LOGGER.debug(
                    "set_schedule %s %s %s -> capability %d = %s",
                    entity_id,
                    program,
                    day,
                    capabilityId,
                    value,
                )
                await hub.set_capability_value(capabilityId, value)

            await hub.async_request_refresh()

    async def async_get_schedule(call: ServiceCall) -> ServiceResponse:
        """Read a whole week back, in the shape set_schedule takes."""
        program = call.data["program"]

        response: dict[str, Any] = {}
        for entity_id in call.data["entity_id"]:
            if found := _overkiz_entity(hass, entity_id):
                response[entity_id] = {
                    "program": program,
                    "periods": overkiz_schedule.periods_of(*found, program),
                    # see docs/decisions.md, *The card edits a zone's periods*
                    "writable": True,
                }
                continue

            hub = _resolve_hub(hass, entity_id)

            week = None if where_stored(hub, program) else period_week_of(hub, program)
            if week is not None:
                response[entity_id] = {
                    "program": program,
                    "periods": parse_periods(hub.get_capability_value(week, None)),
                }
                continue

            first = _block_of(hub, entity_id, program)

            days = {}
            for index, day in enumerate(PROGRAM_DAYS):
                # The default is the string "0", which parses as a number
                # rather than a matrix; None is what makes a device that does
                # not have this program tellable from one whose day is empty.
                value = hub.get_capability_value(first + index, None)
                if value is not None:
                    days[day] = parse_slots(value, first + index)

            response[entity_id] = {"program": program, "days": days}

        return response

    async def async_set_away_mode(call: ServiceCall) -> None:
        """Send the window and switch the absence on, as one action."""
        timestampStart, timestampEnd = away_window(
            call.data, dt_util.now()
        )

        entity_ids = await _overkiz_absence(
            hass,
            call.data["entity_id"],
            dt_util.as_local(dt_util.utc_from_timestamp(timestampStart)),
            dt_util.as_local(dt_util.utc_from_timestamp(timestampEnd)),
        )

        for hub in _away_hubs(hass, entity_ids):
            if not await hub.set_away_mode(timestampStart, timestampEnd):
                raise HomeAssistantError(
                    "Atlantic did not accept the absence; the log says why"
                )

    async def async_clear_away_mode(call: ServiceCall) -> None:
        """Switch the absence off, window included."""
        entity_ids = await _overkiz_absence(hass, call.data["entity_id"], None, None)

        for hub in _away_hubs(hass, entity_ids):
            if not await hub.set_away_mode(None, None):
                raise HomeAssistantError(
                    "Atlantic did not accept the end of the absence; the log "
                    "says why"
                )

    services = (
        (SERVICE_SET_SCHEDULE, async_set_schedule, SET_SCHEDULE_SCHEMA, None),
        (SERVICE_SET_AWAY_MODE, async_set_away_mode, SET_AWAY_MODE_SCHEMA, None),
        (SERVICE_CLEAR_AWAY_MODE, async_clear_away_mode, CLEAR_AWAY_MODE_SCHEMA, None),
        (
            SERVICE_GET_SCHEDULE,
            async_get_schedule,
            GET_SCHEDULE_SCHEMA,
            SupportsResponse.ONLY,
        ),
    )
    for name, handler, schema, response in services:
        extra = {"supports_response": response} if response else {}
        hass.services.async_register(DOMAIN, name, handler, schema=schema, **extra)
        # The names scripts and automations called before the move, kept
        # answering for a while. See docs/decisions.md, *A domain of its own*.
        if not old_names or hass.services.has_service(LEGACY_DOMAIN, name):
            continue
        hass.services.async_register(
            LEGACY_DOMAIN,
            name,
            _legacy(hass, name, handler),
            schema=schema,
            **extra,
        )
        # see docs/decisions.md, *The old names carry their own description*
        async_set_service_schema(
            hass,
            LEGACY_DOMAIN,
            name,
            {"description": f"Moved to {DOMAIN}.{name}."},
        )

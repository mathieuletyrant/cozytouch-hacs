"""The selects of the Magellan devices : modes, durations, the system's service."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from ..account.const import UNIQUE_ID_PREFIX
from ..account.entry import CozytouchConfigEntry
from .air import narrowed_modes
from .capability import describe_capability_value
from .const import SERVICE_VALUES
from .entity import CapabilityEntity
from .hub import CozytouchDeviceEntity, Hub, add_capability_entities
from .infos import CapabilityInfos, CapabilityType
from .readings import clock
from .tank import declared_dhw_modes


def parse_duration(option: str) -> int:
    """The minutes an option label stands for."""
    hours, minutes = option.split(":")
    return int(hours) * 60 + int(minutes)


# The order the app lists the system's services in.
SYSTEM_SERVICE_ORDER = ("off", "heat", "cool", "auto", "dry", "fan")

SUPPORTED_MODES_CAPABILITY_ID = 100022


def duration_options(lowest: int, highest: int, step: int) -> list[str]:
    """Every whole step between the bounds, as option labels."""
    if step <= 0:
        return []
    return [clock(minutes) for minutes in range(lowest, highest + 1, step)]


def add_entities(
    config_entry: CozytouchConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a select per capability that is one of a list."""
    add_capability_entities(
        config_entry,
        async_add_entities,
        {
            CapabilityType.SELECT: CozytouchSelect,
            CapabilityType.DURATION_SELECT: CozytouchDurationSelect,
            CapabilityType.SYSTEM_SERVICE: CozytouchSystemServiceSelect,
        },
    )


class CozytouchSelect(CapabilityEntity, SelectEntity):
    """A capability whose values the model names."""

    def __init__(
        self, coordinator: Hub, capability: CapabilityInfos, subentry_id: str
    ) -> None:
        """Take the values from the model, and from the tank what it declares."""
        super().__init__(coordinator, capability, subentry_id)
        names = coordinator.get_model_infos().get(
            capability.get("modelList"), {-1: "Undefined"}
        )
        if declaring := capability.get("dhwModesCapabilityId"):
            names = declared_dhw_modes(
                names,
                coordinator.get_capability_value(declaring, None),
                coordinator.get_capability_value(capability.capabilityId, None),
            )
        self._names: dict[int, str] = names
        self._choices = list(names.values())

    @property
    def current_option(self) -> str | None:
        """The value's name, unknown for one the device sends empty.

        See docs/decisions.md.
        """
        try:
            value = int(self._reported())
        except (TypeError, ValueError):
            return None
        return self._names.get(value) or describe_capability_value(
            self._capability.capabilityId, value
        )

    @property
    def options(self) -> list[str]:
        """The choices, and the option running where it is none of them.

        Home Assistant shows no option it does not list, so a speed the
        device runs but does not offer joins the list while it runs. See
        docs/decisions.md.
        """
        current = self.current_option
        if current is None or current in self._choices:
            return self._choices
        return [*self._choices, current]

    async def async_select_option(self, option: str) -> None:
        """Write the value the option names."""
        for value, name in self._names.items():
            if name == option:
                await self.coordinator.write(
                    [(self._capability.capabilityId, str(value))]
                )
                return


class CozytouchDurationSelect(CapabilityEntity, SelectEntity):
    """A duration in minutes, offered on the grid the device declares.

    A number entity cannot promise a step, which is why this is a select. See
    docs/decisions.md.
    """

    _id_kind = "select_"

    def _grid(self, stated: str, usual: str) -> int:
        """One of the grid's numbers : the device's, or the row's without it."""
        value = None
        if stated in self._capability:
            value = self.coordinator.get_capability_value(
                self._capability[stated], None
            )
        try:
            return int(value)
        except (TypeError, ValueError):
            return int(self._capability.get(usual, 0))

    @property
    def options(self) -> list[str]:
        """The grid the device declares now."""
        return duration_options(
            self._grid("lowestValueCapabilityId", "lowest_value"),
            self._grid("highestValueCapabilityId", "highest_value"),
            self._grid("stepCapabilityId", "step"),
        )

    @property
    def current_option(self) -> str | None:
        """The duration set, unknown off the grid rather than a neighbour."""
        try:
            current = clock(int(self._reported()))
        except (TypeError, ValueError):
            return None
        return current if current in self.options else None

    async def async_select_option(self, option: str) -> None:
        """Write the minutes the option stands for."""
        await self.coordinator.write(
            [(self._capability.capabilityId, str(parse_duration(option)))]
        )


class CozytouchSystemServiceSelect(CozytouchDeviceEntity, SelectEntity):
    """The service the whole system runs, general stop included.

    The app's own dropdown, shown on every room and moving all of them ; the
    room's climate entity switching off stays the room's alone. See
    docs/decisions.md.
    """

    _attr_icon = "mdi:home-thermometer"

    def __init__(
        self,
        coordinator: Hub,
        capability: CapabilityInfos,
        subentry_id: str,
    ) -> None:
        """Initialize a Select entity."""
        super().__init__(coordinator, subentry_id)

        capabilityId = capability.capabilityId
        self._capability = capability
        self._attr_translation_key = capability.name
        self._attr_unique_id = f"{UNIQUE_ID_PREFIX}_{subentry_id}_select_{capabilityId}"

        modes = narrowed_modes(
            coordinator.get_model_infos().get("HVACModes", {}),
            coordinator.get_capability_value(SUPPORTED_MODES_CAPABILITY_ID, None),
        )
        offered = {
            SERVICE_VALUES[str(value)]: str(value)
            for value in modes
            if str(value) in SERVICE_VALUES
        }
        self._values = {
            option: offered[option] for option in sorted(offered, key=_app_order)
        }
        self._attr_options = list(self._values)

    @property
    def current_option(self) -> str | None:
        """The service running, or unknown for one the list does not offer."""
        value = self.coordinator.get_capability_value(
            self._capability.capabilityId, None
        )
        option = SERVICE_VALUES.get(str(value))
        return option if option in self._values else None

    async def async_select_option(self, option: str) -> None:
        """Write the service ; every room of the system follows."""
        await self.coordinator.write(
            [(self._capability.capabilityId, self._values[option])]
        )


def _app_order(option: str) -> int:
    if option in SYSTEM_SERVICE_ORDER:
        return SYSTEM_SERVICE_ORDER.index(option)
    return len(SYSTEM_SERVICE_ORDER)

"""The setup's energy price as entities, on the installation's device."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import consumption, tariff
from .const import DOMAIN, UNIQUE_ID_PREFIX
from .entry import CozytouchConfigEntry

PRICE_KEYS = {
    tariff.BASE: "tariff_base_price",
    tariff.PEAK: "tariff_peak_price",
    tariff.OFFPEAK: "tariff_offpeak_price",
}


class _TariffEntity(CoordinatorEntity):
    """What the tariff entities share : the account, and the setup's device."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, config_entry: CozytouchConfigEntry, key: str) -> None:
        """Initialize on the installation's device."""
        runtime = config_entry.runtime_data
        super().__init__(runtime.coordinator)
        self._account = runtime.account
        self._attr_translation_key = key
        self._attr_unique_id = f"{UNIQUE_ID_PREFIX}_{config_entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, config_entry.entry_id)},
            manufacturer="Atlantic",
            name=self._account.setup.get("name") or "Cozytouch",
            model="Installation",
        )

    async def _written(self, write) -> None:
        try:
            await write
        except tariff.TariffError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key=err.key
            ) from err

        self.coordinator.async_update_listeners()


class TariffPrice(_TariffEntity, NumberEntity):
    """The price of one tariff period, per kWh. See docs/decisions.md."""

    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 5
    _attr_native_step = 0.0001

    def __init__(
        self, config_entry: CozytouchConfigEntry, mode: int, currency: str
    ) -> None:
        """Initialize the price of one period."""
        super().__init__(config_entry, PRICE_KEYS[mode])
        self._mode = mode
        self._attr_native_unit_of_measurement = f"{currency}/kWh"

    @property
    def available(self) -> bool:
        """Only on the plan in force. See docs/decisions.md."""
        return super().available and tariff.in_force(
            self._account.tariffs, self._mode
        )

    @property
    def native_value(self) -> float | None:
        """The price of this period's current tariff."""
        return tariff.price(self._account.tariffs, self._mode)

    async def async_set_native_value(self, value: float) -> None:
        """Create the tariff again at this price, and put it in force."""
        account = self._account

        async def write() -> None:
            await account.create_tariffs(
                tariff.with_price(
                    account.setup["id"], account.tariffs, self._mode, round(value, 4)
                )
            )

        await self._written(write())


class TariffPlan(_TariffEntity, SelectEntity):
    """Which plan the setup is billed on. See docs/decisions.md."""

    def __init__(self, config_entry: CozytouchConfigEntry) -> None:
        """Initialize the plan select."""
        super().__init__(config_entry, "tariff_plan")
        self._attr_options = list(tariff.PLANS)

    @property
    def current_option(self) -> str | None:
        """The plan whose tariffs are in force."""
        return tariff.plan(self._account.tariffs)

    async def async_select_option(self, option: str) -> None:
        """Put the plan's last tariffs back in force."""
        account = self._account

        async def write() -> None:
            await account.enable_tariffs(tariff.ids_of(account.tariffs, option))

        await self._written(write())


def _currency(account) -> str | None:
    day = consumption.latest_days(account.consumptions).get(consumption.ELECTRICITY)
    return day.currency if day else None


def tariff_prices(config_entry: CozytouchConfigEntry) -> list:
    """A price per period the setup has a tariff for, and the base one."""
    account = config_entry.runtime_data.account
    currency = _currency(account)
    if account.tariffs is None or currency is None:
        return []

    return [
        TariffPrice(config_entry, mode, currency)
        for mode in PRICE_KEYS
        if mode == tariff.BASE or tariff.current(account.tariffs, mode)
    ]


def tariff_plans(config_entry: CozytouchConfigEntry) -> list:
    """The plan select, where the prices are shown."""
    return [TariffPlan(config_entry)] if tariff_prices(config_entry) else []

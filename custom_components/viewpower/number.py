"""Writable ViewPower numbers and option safety margin."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ViewPowerConfigEntry
from .client import ViewPowerError
from .const import (
    CONF_SAFETY_MARGIN,
    CONF_SELFTEST_INTERVAL_DAYS,
    MAX_SELFTEST_INTERVAL_DAYS,
    MIN_SELFTEST_INTERVAL_DAYS,
    SECONDS_PER_MINUTE,
)
from .controls import OptionControl
from .coordinator import ViewPowerCoordinator
from .device_info import device_info_for_data
from .entity import ViewPowerEntity
from .shutdown_recommendation import OS_SHUTDOWN_CHOICES
from .shutdown_settings import with_bat_capacity, with_bat_mode_shutdown_seconds

PARALLEL_UPDATES = 1

MIN_SAFETY_MARGIN_MINUTES = 0
MAX_SAFETY_MARGIN_MINUTES = OS_SHUTDOWN_CHOICES[-1] // SECONDS_PER_MINUTE


@dataclass(frozen=True, kw_only=True)
class ViewPowerNumberDescription(NumberEntityDescription):
    value_key: str
    write_fn: Callable[[ViewPowerCoordinator, float], Awaitable[None]]


async def _fresh_local(coordinator: ViewPowerCoordinator) -> dict:
    try:
        local = await coordinator.client.async_get_shutdown_local()
    except ViewPowerError as err:
        raise HomeAssistantError(f"Could not read shutdown settings: {err}") from err
    if not local:
        raise HomeAssistantError("ViewPower returned no local shutdown settings")
    return local


async def _write_shutdown_seconds(
    coordinator: ViewPowerCoordinator, value: float
) -> None:
    local = await _fresh_local(coordinator)
    fields = with_bat_mode_shutdown_seconds(local, int(value))
    try:
        await coordinator.client.async_update_local_shutdown(fields)
    except ViewPowerError as err:
        raise HomeAssistantError(f"Could not write shutdown time: {err}") from err
    await coordinator.async_request_refresh()


async def _write_low_battery(coordinator: ViewPowerCoordinator, value: float) -> None:
    local = await _fresh_local(coordinator)
    fields = with_bat_capacity(local, int(value))
    try:
        await coordinator.client.async_update_local_shutdown(fields)
    except ViewPowerError as err:
        raise HomeAssistantError(
            f"Could not write low battery threshold: {err}"
        ) from err
    await coordinator.async_request_refresh()


NUMBERS: tuple[ViewPowerNumberDescription, ...] = (
    ViewPowerNumberDescription(
        key="device_shutdown_time_set",
        translation_key="device_shutdown_time_set",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=NumberDeviceClass.DURATION,
        native_min_value=0,
        native_max_value=999 * 60,
        native_step=60,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        value_key="device_shutdown_time",
        write_fn=_write_shutdown_seconds,
    ),
    ViewPowerNumberDescription(
        key="low_battery_threshold_set",
        translation_key="low_battery_threshold_set",
        native_unit_of_measurement=PERCENTAGE,
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        value_key="low_battery_threshold",
        write_fn=_write_low_battery,
    ),
)


class SafetyMarginNumber(OptionControl, NumberEntity):
    """Minutes added to the assumed OS shutdown time."""

    _attr_mode = NumberMode.BOX
    _attr_device_class = NumberDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_native_min_value = MIN_SAFETY_MARGIN_MINUTES
    _attr_native_max_value = MAX_SAFETY_MARGIN_MINUTES
    _attr_native_step = 1

    @property
    def native_value(self) -> float:
        return float(self._current) / SECONDS_PER_MINUTE

    async def async_set_native_value(self, value: float) -> None:
        self._store(round(value * SECONDS_PER_MINUTE))


class SelfTestIntervalNumber(OptionControl, NumberEntity):
    """Days between two scheduled battery self tests."""

    _attr_mode = NumberMode.BOX
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_native_min_value = MIN_SELFTEST_INTERVAL_DAYS
    _attr_native_max_value = MAX_SELFTEST_INTERVAL_DAYS
    _attr_native_step = 1

    @property
    def native_value(self) -> float:
        return float(self._current)

    async def async_set_native_value(self, value: float) -> None:
        self._store(int(value))


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ViewPowerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ViewPower numbers."""
    coordinator = entry.runtime_data
    info = device_info_for_data(entry, coordinator.data)
    async_add_entities(
        [
            *(ViewPowerNumber(coordinator, description) for description in NUMBERS),
            SafetyMarginNumber(entry, info, CONF_SAFETY_MARGIN, "safety_margin"),
            SelfTestIntervalNumber(
                entry, info, CONF_SELFTEST_INTERVAL_DAYS, "selftest_interval"
            ),
        ]
    )


class ViewPowerNumber(ViewPowerEntity, NumberEntity):
    """One writable ViewPower number."""

    entity_description: ViewPowerNumberDescription

    def __init__(
        self,
        coordinator: ViewPowerCoordinator,
        description: ViewPowerNumberDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        """Return the current value."""
        value = self.coordinator.data.get(self.entity_description.value_key)
        return float(value) if value is not None else None

    async def async_set_native_value(self, value: float) -> None:
        """Write the value to ViewPower."""
        await self.entity_description.write_fn(self.coordinator, value)

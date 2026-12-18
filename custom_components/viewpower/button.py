"""ViewPower action buttons."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ViewPowerConfigEntry
from .actions import (
    async_apply_recommended_shutdown,
    async_report_tested_device,
    async_start_battery_test,
    async_start_os_shutdown_measurement,
    async_stop_battery_test,
)
from .coordinator import ViewPowerCoordinator
from .entity import ViewPowerEntity

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class ViewPowerButtonDescription(ButtonEntityDescription):
    press: Callable[[ViewPowerCoordinator], Awaitable[None]]


BUTTONS: tuple[ViewPowerButtonDescription, ...] = (
    ViewPowerButtonDescription(
        key="start_battery_test",
        translation_key="start_battery_test",
        entity_category=EntityCategory.DIAGNOSTIC,
        press=async_start_battery_test,
    ),
    ViewPowerButtonDescription(
        key="stop_battery_test",
        translation_key="stop_battery_test",
        entity_category=EntityCategory.DIAGNOSTIC,
        press=async_stop_battery_test,
    ),
    ViewPowerButtonDescription(
        key="apply_recommended_shutdown_settings",
        translation_key="apply_recommended_shutdown_settings",
        entity_category=EntityCategory.CONFIG,
        press=lambda coordinator: async_apply_recommended_shutdown(
            coordinator, refresh=True
        ),
    ),
    ViewPowerButtonDescription(
        key="start_os_shutdown_measurement",
        translation_key="start_os_shutdown_measurement",
        entity_category=EntityCategory.CONFIG,
        press=async_start_os_shutdown_measurement,
    ),
    ViewPowerButtonDescription(
        key="report_tested_device",
        translation_key="report_tested_device",
        entity_category=EntityCategory.DIAGNOSTIC,
        press=async_report_tested_device,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ViewPowerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ViewPower buttons."""
    coordinator = entry.runtime_data
    async_add_entities(
        ViewPowerButton(coordinator, description) for description in BUTTONS
    )


class ViewPowerButton(ViewPowerEntity, ButtonEntity):
    """One ViewPower action button."""

    entity_description: ViewPowerButtonDescription

    def __init__(
        self,
        coordinator: ViewPowerCoordinator,
        description: ViewPowerButtonDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        """Run the bound action."""
        await self.entity_description.press(self.coordinator)

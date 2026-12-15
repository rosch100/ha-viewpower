"""ViewPower binary sensors."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ViewPowerConfigEntry
from .coordinator import ViewPowerCoordinator
from .entity import ViewPowerEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ViewPowerBinaryDescription(BinarySensorEntityDescription):
    value_key: str


BINARIES: tuple[ViewPowerBinaryDescription, ...] = (
    ViewPowerBinaryDescription(
        key="bypass_active",
        translation_key="bypass_active",
        device_class=BinarySensorDeviceClass.SAFETY,
        value_key="bypass_active",
    ),
    ViewPowerBinaryDescription(
        key="buzzer_ctrl",
        translation_key="buzzer_ctrl",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_key="buzzer_ctrl",
    ),
    ViewPowerBinaryDescription(
        key="charge_on",
        translation_key="charge_on",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_key="charge_on",
    ),
    ViewPowerBinaryDescription(
        key="turn_on_ups",
        translation_key="turn_on_ups",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_key="turn_on_ups",
    ),
    ViewPowerBinaryDescription(
        key="over_temperature_shutdown",
        translation_key="over_temperature_shutdown",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_key="over_temperature_shutdown",
    ),
    ViewPowerBinaryDescription(
        key="can_battery_test",
        translation_key="can_battery_test",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_key="can_battery_test",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ViewPowerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ViewPower binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        ViewPowerBinarySensor(coordinator, description) for description in BINARIES
    )


class ViewPowerBinarySensor(ViewPowerEntity, BinarySensorEntity):
    """Binary flag from coordinator data."""

    entity_description: ViewPowerBinaryDescription

    def __init__(
        self,
        coordinator: ViewPowerCoordinator,
        description: ViewPowerBinaryDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return True when the flag is set."""
        value = self.coordinator.data.get(self.entity_description.value_key)
        if value is None:
            return None
        return bool(value)

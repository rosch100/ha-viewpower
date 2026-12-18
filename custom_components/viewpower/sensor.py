"""ViewPower sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfFrequency,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType

from . import ViewPowerConfigEntry
from .entity import ViewPowerEntity
from .values import parse_number, text_or_none

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ViewPowerSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], StateType]


SENSORS: tuple[ViewPowerSensorDescription, ...] = (
    ViewPowerSensorDescription(
        key="ups_state",
        translation_key="ups_state",
        value_fn=lambda d: d.get("ups_state"),
    ),
    ViewPowerSensorDescription(
        key="input_voltage",
        translation_key="input_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("input_voltage"),
    ),
    ViewPowerSensorDescription(
        key="input_frequency",
        translation_key="input_frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("input_frequency"),
    ),
    ViewPowerSensorDescription(
        key="output_voltage",
        translation_key="output_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("output_voltage"),
    ),
    ViewPowerSensorDescription(
        key="output_frequency",
        translation_key="output_frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("output_frequency"),
    ),
    ViewPowerSensorDescription(
        key="output_load",
        translation_key="output_load",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("output_load"),
    ),
    ViewPowerSensorDescription(
        key="output_current",
        translation_key="output_current",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("output_current"),
    ),
    ViewPowerSensorDescription(
        key="battery_capacity",
        translation_key="battery_capacity",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("battery_capacity"),
    ),
    ViewPowerSensorDescription(
        key="battery_voltage",
        translation_key="battery_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("battery_voltage"),
    ),
    ViewPowerSensorDescription(
        key="battery_runtime",
        translation_key="battery_runtime",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("battery_runtime"),
    ),
    ViewPowerSensorDescription(
        key="recommended_shutdown_time",
        translation_key="recommended_shutdown_time",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("recommended_shutdown_time"),
    ),
    ViewPowerSensorDescription(
        key="battery_reserve",
        translation_key="battery_reserve",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("battery_reserve"),
    ),
    ViewPowerSensorDescription(
        key="device_shutdown_time",
        translation_key="device_shutdown_time",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("device_shutdown_time"),
    ),
    ViewPowerSensorDescription(
        key="measured_os_shutdown_seconds",
        translation_key="measured_os_shutdown_seconds",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: parse_number(d.get("measured_os_shutdown_seconds")),
    ),
    ViewPowerSensorDescription(
        key="low_battery_threshold",
        translation_key="low_battery_threshold",
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("low_battery_threshold"),
    ),
    ViewPowerSensorDescription(
        key="warning_count",
        translation_key="warning_count",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("warning_count"),
    ),
    ViewPowerSensorDescription(
        key="input_rating_voltage",
        translation_key="input_rating_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("input_rating_voltage"),
    ),
    ViewPowerSensorDescription(
        key="output_rating_voltage",
        translation_key="output_rating_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("output_rating_voltage"),
    ),
    ViewPowerSensorDescription(
        key="output_rating_frequency",
        translation_key="output_rating_frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        device_class=SensorDeviceClass.FREQUENCY,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("output_rating_frequency"),
    ),
    ViewPowerSensorDescription(
        key="over_temperature_value",
        translation_key="over_temperature_value",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("over_temperature_value"),
    ),
    ViewPowerSensorDescription(
        key="firmware_version",
        translation_key="firmware_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: text_or_none(d.get("firmware_version")),
    ),
    ViewPowerSensorDescription(
        key="product_sn",
        translation_key="product_sn",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: text_or_none(d.get("product_sn")),
    ),
    ViewPowerSensorDescription(
        key="recommendation_problem",
        translation_key="recommendation_problem",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("recommendation_problem"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ViewPowerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ViewPower sensors from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        ViewPowerSensor(coordinator, description) for description in SENSORS
    )


class ViewPowerSensor(ViewPowerEntity, SensorEntity):
    """One ViewPower sensor."""

    entity_description: ViewPowerSensorDescription

    def __init__(
        self,
        coordinator: Any,
        description: ViewPowerSensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> StateType:
        """Return the sensor value or None when unavailable."""
        return self.entity_description.value_fn(self.coordinator.data)

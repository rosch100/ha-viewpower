"""Shared entity base for ViewPower."""

from __future__ import annotations

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import ViewPowerCoordinator
from .device_info import device_info_for_data
from .values import text_or_none


class ViewPowerEntity(CoordinatorEntity[ViewPowerCoordinator]):
    """Entity bound to the ViewPower coordinator."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ViewPowerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        host = coordinator.entry.data[CONF_HOST]
        port_name = text_or_none(coordinator.data.get("port_name")) or "ups"
        self._attr_unique_id = f"viewpower_{host}_{port_name}_{key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Device registry fields; identity refreshes run in the coordinator."""
        return device_info_for_data(self.coordinator.entry, self.coordinator.data)

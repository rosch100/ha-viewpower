"""Shared entity base for ViewPower."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ViewPowerCoordinator


def device_info_for_data(entry: ConfigEntry, data: dict[str, Any]) -> DeviceInfo:
    """Build DeviceInfo from entry host and coordinator snapshot."""
    host = entry.data[CONF_HOST]
    port_name = data.get("port_name") or "ups"
    return DeviceInfo(
        identifiers={(DOMAIN, f"{host}_{port_name}")},
        name=f"ViewPower {port_name}",
        manufacturer="ViewPower",
        model=str(data.get("morphological") or "UPS"),
        sw_version=str(data.get("version") or ""),
    )


class ViewPowerEntity(CoordinatorEntity[ViewPowerCoordinator]):
    """Entity bound to the ViewPower coordinator."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ViewPowerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        host = coordinator.entry.data[CONF_HOST]
        port_name = coordinator.data.get("port_name") or "ups"
        self._attr_unique_id = f"viewpower_{host}_{port_name}_{key}"
        self._attr_device_info = device_info_for_data(
            coordinator.entry, coordinator.data
        )

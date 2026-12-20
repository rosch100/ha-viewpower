"""ViewPower services."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service

from .actions import (
    async_apply_recommended_shutdown,
    async_report_tested_device,
    async_start_battery_test,
    async_start_os_shutdown_measurement,
    async_stop_battery_test,
)
from .const import (
    DOMAIN,
    SERVICE_APPLY_RECOMMENDED,
    SERVICE_REPORT_TESTED_DEVICE,
    SERVICE_START_BATTERY_TEST,
    SERVICE_START_OS_SHUTDOWN_MEASUREMENT,
    SERVICE_STOP_BATTERY_TEST,
)
from .coordinator import ViewPowerCoordinator

ATTR_ENTRY_ID = "entry_id"
SERVICE_SCHEMA = vol.Schema({vol.Required(ATTR_ENTRY_ID): cv.string})


def _loaded_entry(
    hass: HomeAssistant, entry_id: str
) -> ConfigEntry[ViewPowerCoordinator]:
    """Return a loaded ViewPower entry, or explain why there is none."""
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or entry.domain != DOMAIN:
        raise ServiceValidationError(f"No ViewPower entry with id {entry_id}")
    if entry.state is not ConfigEntryState.LOADED or entry.runtime_data is None:
        raise ServiceValidationError(f"ViewPower entry {entry_id} is not loaded")
    return entry


@callback
def async_register_services(hass: HomeAssistant) -> None:
    """Register ViewPower admin services once.

    Apply, battery test, OS shutdown measurement, and the tested-device report
    change the UPS or the host and are admin only. Matching buttons stay on
    the device for users who may control the ViewPower entities.
    """
    if hass.services.has_service(DOMAIN, SERVICE_APPLY_RECOMMENDED):
        return

    async def _apply(call: ServiceCall) -> None:
        entry = _loaded_entry(hass, call.data[ATTR_ENTRY_ID])
        await async_apply_recommended_shutdown(entry.runtime_data, refresh=True)

    async def _battery_start(call: ServiceCall) -> None:
        entry = _loaded_entry(hass, call.data[ATTR_ENTRY_ID])
        await async_start_battery_test(entry.runtime_data)

    async def _battery_stop(call: ServiceCall) -> None:
        entry = _loaded_entry(hass, call.data[ATTR_ENTRY_ID])
        await async_stop_battery_test(entry.runtime_data)

    async def _start_measurement(call: ServiceCall) -> None:
        entry = _loaded_entry(hass, call.data[ATTR_ENTRY_ID])
        await async_start_os_shutdown_measurement(entry.runtime_data)

    async def _report_tested_device(call: ServiceCall) -> None:
        entry = _loaded_entry(hass, call.data[ATTR_ENTRY_ID])
        await async_report_tested_device(entry.runtime_data)

    for service, handler in (
        (SERVICE_APPLY_RECOMMENDED, _apply),
        (SERVICE_START_BATTERY_TEST, _battery_start),
        (SERVICE_STOP_BATTERY_TEST, _battery_stop),
        (SERVICE_START_OS_SHUTDOWN_MEASUREMENT, _start_measurement),
        (SERVICE_REPORT_TESTED_DEVICE, _report_tested_device),
    ):
        async_register_admin_service(
            hass, DOMAIN, service, handler, schema=SERVICE_SCHEMA
        )

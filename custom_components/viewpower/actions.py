"""Shared ViewPower actions used by buttons and services."""

from __future__ import annotations

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .client import ViewPowerError
from .const import (
    CONF_TURN_OFF_UPS,
    REALTIME_BATTERY_TEST_CANCEL,
    REALTIME_BATTERY_TEST_START,
    options_with_defaults,
)
from .coordinator import ViewPowerCoordinator
from .shutdown_recommendation import recommendation
from .shutdown_settings import with_bat_mode_shutdown_seconds


async def async_start_battery_test(coordinator: ViewPowerCoordinator) -> None:
    """Start the UPS battery self-test."""
    port = str(coordinator.data.get("port_name") or "")
    try:
        await coordinator.client.async_realtime_ctrl(port, REALTIME_BATTERY_TEST_START)
    except ViewPowerError as err:
        raise HomeAssistantError(f"Battery test failed: {err}") from err
    await coordinator.async_request_refresh()


async def async_stop_battery_test(coordinator: ViewPowerCoordinator) -> None:
    """Cancel a running UPS battery self-test."""
    port = str(coordinator.data.get("port_name") or "")
    try:
        await coordinator.client.async_realtime_ctrl(port, REALTIME_BATTERY_TEST_CANCEL)
    except ViewPowerError as err:
        raise HomeAssistantError(f"Stop battery test failed: {err}") from err
    await coordinator.async_request_refresh()


async def async_apply_recommended_shutdown(
    coordinator: ViewPowerCoordinator, *, refresh: bool = False
) -> None:
    """Write recommended local shutdown settings after optional fresh poll."""
    if refresh:
        await coordinator.async_refresh()
        if not coordinator.last_update_success:
            raise HomeAssistantError("ViewPower could not be read; nothing was changed")

    opts = options_with_defaults(coordinator.entry.options)
    rec = recommendation(coordinator.data, opts)
    if rec.shutdown_time is None or rec.problem is not None:
        raise ServiceValidationError(rec.problem or "no recommendation available")

    try:
        local = await coordinator.client.async_get_shutdown_local()
    except ViewPowerError as err:
        raise HomeAssistantError(
            f"Could not read shutdown settings: {err}"
        ) from err
    if not local:
        raise ServiceValidationError("ViewPower returned no local shutdown settings")

    local = {**local, "batModeShutdownUps": bool(opts[CONF_TURN_OFF_UPS])}
    fields = with_bat_mode_shutdown_seconds(local, rec.shutdown_time)
    try:
        await coordinator.client.async_update_local_shutdown(fields)
    except ViewPowerError as err:
        raise HomeAssistantError(
            f"ViewPower did not take the shutdown settings: {err}"
        ) from err
    await coordinator.async_request_refresh()

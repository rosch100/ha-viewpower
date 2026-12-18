"""ViewPower switches: buzzer and boolean options."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ViewPowerConfigEntry
from .client import ViewPowerError
from .const import (
    CONF_AUTO_APPLY_SHUTDOWN_SETTINGS,
    CONF_ENABLE_SCHEDULED_SELFTEST,
    CONF_TURN_OFF_UPS,
    REALTIME_BUZZER_OFF,
    REALTIME_BUZZER_ON,
)
from .controls import OptionSwitch
from .coordinator import ViewPowerCoordinator
from .device_info import device_info_for_data
from .entity import ViewPowerEntity

PARALLEL_UPDATES = 0

BUZZER = SwitchEntityDescription(
    key="buzzer",
    translation_key="buzzer",
    entity_category=EntityCategory.CONFIG,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ViewPowerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ViewPower switches."""
    coordinator = entry.runtime_data
    info = device_info_for_data(entry, coordinator.data)
    async_add_entities(
        [
            ViewPowerBuzzerSwitch(coordinator),
            OptionSwitch(
                entry,
                info,
                CONF_AUTO_APPLY_SHUTDOWN_SETTINGS,
                "auto_apply_shutdown_settings",
            ),
            OptionSwitch(
                entry,
                info,
                CONF_TURN_OFF_UPS,
                "turn_off_ups",
            ),
            OptionSwitch(
                entry,
                info,
                CONF_ENABLE_SCHEDULED_SELFTEST,
                "enable_scheduled_selftest",
            ),
        ]
    )


class ViewPowerBuzzerSwitch(ViewPowerEntity, SwitchEntity):
    """Buzzer on/off via control/realTimeCtrl."""

    entity_description = BUZZER

    def __init__(self, coordinator: ViewPowerCoordinator) -> None:
        super().__init__(coordinator, BUZZER.key)

    @property
    def is_on(self) -> bool | None:
        """Return whether the buzzer is enabled."""
        value = self.coordinator.data.get("buzzer_ctrl")
        if value is None:
            return None
        return bool(value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable the buzzer."""
        await self._async_set_buzzer(REALTIME_BUZZER_ON)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable the buzzer."""
        await self._async_set_buzzer(REALTIME_BUZZER_OFF)

    async def _async_set_buzzer(self, ctrl_type: str) -> None:
        port = str(self.coordinator.data.get("port_name") or "")
        try:
            await self.coordinator.client.async_realtime_ctrl(port, ctrl_type)
        except ViewPowerError as err:
            raise HomeAssistantError(f"Could not set buzzer: {err}") from err
        await self.coordinator.async_request_refresh()

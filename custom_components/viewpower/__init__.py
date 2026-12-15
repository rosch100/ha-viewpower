"""ViewPower integration (ViewPowerHTML HTTP API)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_USERNAME,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import ViewPowerClient, base_url
from .const import CONF_PATH, DEFAULT_PATH
from .coordinator import ViewPowerCoordinator
from .services import async_register_services

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]

type ViewPowerConfigEntry = ConfigEntry[ViewPowerCoordinator]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register ViewPower services."""
    async_register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ViewPowerConfigEntry) -> bool:
    """Set up ViewPower from a config entry (login + coordinator)."""
    client = ViewPowerClient(
        async_get_clientsession(hass),
        base_url(
            entry.data[CONF_HOST],
            entry.data[CONF_PORT],
            entry.data.get(CONF_PATH, DEFAULT_PATH),
        ),
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
    )
    await client.async_login()
    coordinator = ViewPowerCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_options_updated(
    hass: HomeAssistant, entry: ViewPowerConfigEntry
) -> None:
    """Reload when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ViewPowerConfigEntry) -> bool:
    """Unload a ViewPower config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

"""ViewPower integration (ViewPowerHTML HTTP API)."""

from __future__ import annotations

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_USERNAME,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .client import (
    ViewPowerAuthError,
    ViewPowerClient,
    ViewPowerError,
    base_url,
    host_unique_id,
    normalize_host,
)
from .const import CONF_PATH, DEFAULT_PATH, DOMAIN
from .coordinator import ViewPowerCoordinator
from .os_shutdown_measure import os_shutdown_store
from .selftest import selftest_store
from .services import async_register_services

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type ViewPowerConfigEntry = ConfigEntry[ViewPowerCoordinator]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register ViewPower services."""
    async_register_services(hass)
    return True


def create_session(hass: HomeAssistant) -> aiohttp.ClientSession:
    """Per-entry session; unsafe jar so IP hosts keep login cookies."""
    return async_create_clientsession(
        hass,
        cookie_jar=aiohttp.CookieJar(unsafe=True),
    )


def _async_migrate_host_derived_ids(
    hass: HomeAssistant,
    entry: ViewPowerConfigEntry,
    old_host: str,
    new_host: str,
) -> None:
    """Rewrite entity/device IDs that embed the config host string."""
    if old_host == new_host:
        return
    entity_registry = er.async_get(hass)
    for reg_entry in er.async_entries_for_config_entry(entity_registry, entry.entry_id):
        if old_host not in reg_entry.unique_id:
            continue
        new_uid = reg_entry.unique_id.replace(old_host, new_host, 1)
        if new_uid != reg_entry.unique_id:
            entity_registry.async_update_entity(
                reg_entry.entity_id, new_unique_id=new_uid
            )
    device_registry = dr.async_get(hass)
    for device in device_registry.devices.get_devices_for_config_entry_id(
        entry.entry_id
    ):
        new_identifiers: set[tuple[str, str]] = set()
        changed = False
        for ident_domain, ident in device.identifiers:
            if old_host in ident:
                new_identifiers.add(
                    (ident_domain, ident.replace(old_host, new_host, 1))
                )
                changed = True
            else:
                new_identifiers.add((ident_domain, ident))
        if changed:
            device_registry.async_update_device(
                device.id, new_identifiers=new_identifiers
            )


def _async_reconcile_host_identity(
    hass: HomeAssistant, entry: ViewPowerConfigEntry
) -> None:
    """Rewrite host/unique_id to normalized form (IPv6 compression, brackets)."""
    raw_host = str(entry.data[CONF_HOST])
    normalized = normalize_host(raw_host)
    wanted_uid = host_unique_id(normalized)
    new_data = (
        {**entry.data, CONF_HOST: normalized}
        if entry.data[CONF_HOST] != normalized
        else entry.data
    )
    update_uid = entry.unique_id != wanted_uid
    if update_uid:
        for other in hass.config_entries.async_entries(DOMAIN):
            if other.entry_id != entry.entry_id and other.unique_id == wanted_uid:
                update_uid = False
                break
    if new_data is entry.data and not update_uid:
        return
    if raw_host != normalized:
        _async_migrate_host_derived_ids(hass, entry, raw_host, normalized)
    kwargs: dict[str, object] = {}
    if new_data is not entry.data:
        kwargs["data"] = new_data
    if update_uid:
        kwargs["unique_id"] = wanted_uid
    hass.config_entries.async_update_entry(entry, **kwargs)


async def async_setup_entry(hass: HomeAssistant, entry: ViewPowerConfigEntry) -> bool:
    """Set up ViewPower from a config entry (login + coordinator)."""
    _async_reconcile_host_identity(hass, entry)
    client = ViewPowerClient(
        create_session(hass),
        base_url(
            entry.data[CONF_HOST],
            entry.data[CONF_PORT],
            entry.data.get(CONF_PATH, DEFAULT_PATH),
        ),
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
    )
    try:
        await client.async_login()
    except ViewPowerAuthError as err:
        raise ConfigEntryAuthFailed from err
    except ViewPowerError as err:
        raise ConfigEntryNotReady(str(err)) from err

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


async def async_remove_entry(hass: HomeAssistant, entry: ViewPowerConfigEntry) -> None:
    """Remove persisted stores when the entry is deleted."""
    await os_shutdown_store(hass, entry.entry_id).async_remove()
    await selftest_store(hass, entry.entry_id).async_remove()

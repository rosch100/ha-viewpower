"""Diagnostics download for ViewPower (credentials redacted)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from . import ViewPowerConfigEntry

ENTRY_REDACT = {CONF_HOST, CONF_USERNAME, CONF_PASSWORD}
# Top-level HA keys and nested ViewPower JSON spellings (productSN / upspn).
DATA_REDACT = {
    CONF_PASSWORD,
    "product_sn",
    "productSN",
    "buy_ups_pn",
    "upspn",
}
_RAW_PAYLOAD_KEYS = (
    "raw_monitor",
    "raw_ups_info",
    # The device tree names every ViewPower host in the topology, not only
    # the one this entry monitors, so it stays out of the download as well.
    "raw_device_tree",
    "raw_shutdown_local",
    "raw_shutdown_remote",
)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ViewPowerConfigEntry
) -> dict[str, Any]:
    """Return entry config and last coordinator snapshot without secrets."""
    data = dict(entry.runtime_data.data)
    for key in _RAW_PAYLOAD_KEYS:
        data.pop(key, None)
    return {
        "entry": async_redact_data(dict(entry.data), ENTRY_REDACT),
        "options": dict(entry.options),
        "data": async_redact_data(data, DATA_REDACT),
    }

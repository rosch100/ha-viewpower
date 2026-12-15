"""Device registry helpers for ViewPower."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.device_registry import DeviceInfo

from .client import base_url
from .const import CONF_PATH, DEFAULT_PATH, DOMAIN
from .values import text_or_none, ups_model_label

MANUFACTURER = "BlueWalker"


def device_info_for_data(entry: ConfigEntry, data: dict[str, Any]) -> DeviceInfo:
    """Build DeviceInfo from UPS identity fields, not only the software name."""
    host = entry.data[CONF_HOST]
    port_name = text_or_none(data.get("port_name")) or "ups"
    product_name = text_or_none(data.get("buy_ups_pn"))
    model = ups_model_label(
        product_name=product_name,
        ups_type=text_or_none(data.get("ups_type")),
        morphological=text_or_none(data.get("morphological")),
        protocol_type=text_or_none(data.get("protocol_type")),
    )
    device_name = (
        product_name
        or text_or_none(data.get("device_label"))
        or model
        or f"ViewPower {port_name}"
    )
    return DeviceInfo(
        identifiers={(DOMAIN, f"{host}_{port_name}")},
        name=device_name,
        manufacturer=MANUFACTURER,
        model=model,
        model_id=text_or_none(data.get("rated_capacity")),
        sw_version=text_or_none(data.get("version")),
        hw_version=text_or_none(data.get("firmware_version")),
        serial_number=text_or_none(data.get("product_sn")),
        configuration_url=base_url(
            host,
            entry.data[CONF_PORT],
            entry.data.get(CONF_PATH, DEFAULT_PATH),
        ),
    )

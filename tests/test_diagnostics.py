"""Diagnostics redaction for ViewPower."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from custom_components.viewpower.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME


@pytest.mark.asyncio
async def test_diagnostics_redact_identity_and_drop_raw() -> None:
    entry = SimpleNamespace(
        data={
            CONF_HOST: "ups.example",
            CONF_USERNAME: "Administrator",
            CONF_PASSWORD: "administrator",
            "port": 15178,
        },
        options={},
        runtime_data=SimpleNamespace(
            data={
                "product_sn": "SN-REAL-123",
                "buy_ups_pn": "PN-REAL",
                "raw_monitor": {"secret": True},
                "raw_ups_info": {"identity": {"productSN": "SN-NESTED"}},
                # Names a second ViewPower host that is not this entry's device.
                "raw_device_tree": [
                    {"id": "1", "name": "CURRENT", "pId": "0"},
                    {"id": "111", "name": "USB (id=OTHERHOST123_PMV)", "pId": "11"},
                ],
                "raw_shutdown_local": {"batCapacity": 30},
                "raw_shutdown_remote": {"remoteAddrs": "203.0.113.9"},
                "ups_state": "Line Mode",
            }
        ),
    )
    result = await async_get_config_entry_diagnostics(MagicMock(), entry)
    assert result["entry"][CONF_PASSWORD] != "administrator"
    assert result["entry"][CONF_HOST] != "ups.example"
    assert "raw_monitor" not in result["data"]
    assert "raw_ups_info" not in result["data"]
    assert "raw_device_tree" not in result["data"]
    assert "raw_shutdown_local" not in result["data"]
    assert "raw_shutdown_remote" not in result["data"]
    assert "OTHERHOST123" not in str(result)
    assert result["data"]["product_sn"] != "SN-REAL-123"
    assert result["data"]["ups_state"] == "Line Mode"

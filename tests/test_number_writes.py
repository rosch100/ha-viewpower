"""Number write-backs must refuse empty getDefaultLocal replies."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
from custom_components.viewpower.number import (
    _write_low_battery,
    _write_shutdown_seconds,
)
from homeassistant.exceptions import HomeAssistantError


def _coordinator(local: dict[str, Any]):
    client = SimpleNamespace(
        async_get_shutdown_local=AsyncMock(return_value=local),
        async_update_local_shutdown=AsyncMock(),
    )
    return SimpleNamespace(
        client=client,
        async_request_refresh=AsyncMock(),
    )


@pytest.mark.asyncio
async def test_shutdown_seconds_refuses_empty_reply() -> None:
    coordinator = _coordinator({})
    with pytest.raises(HomeAssistantError, match="no local shutdown settings"):
        await _write_shutdown_seconds(coordinator, 600)
    coordinator.client.async_update_local_shutdown.assert_not_awaited()


@pytest.mark.asyncio
async def test_low_battery_refuses_empty_reply() -> None:
    coordinator = _coordinator({})
    with pytest.raises(HomeAssistantError, match="no local shutdown settings"):
        await _write_low_battery(coordinator, 40)
    coordinator.client.async_update_local_shutdown.assert_not_awaited()


@pytest.mark.asyncio
async def test_write_proceeds_with_settings_present() -> None:
    coordinator = _coordinator({"batCapacity": 30, "batModeShutdownTime": 2})
    await _write_low_battery(coordinator, 40)
    coordinator.client.async_update_local_shutdown.assert_awaited_once()
    fields = coordinator.client.async_update_local_shutdown.await_args.args[0]
    assert fields["batCapacity"] == "40"
    coordinator.async_request_refresh.assert_awaited_once()

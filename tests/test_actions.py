"""Unit tests for ViewPower shared actions."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
from custom_components.viewpower.actions import async_apply_recommended_shutdown
from custom_components.viewpower.const import DEFAULT_OPTIONS
from custom_components.viewpower.shutdown_recommendation import recommendation
from homeassistant.exceptions import ServiceValidationError


def _coordinator(data: dict[str, Any], *, options: dict[str, Any] | None = None):
    local = dict(data.get("raw_shutdown_local") or {})
    client = SimpleNamespace(
        async_update_local_shutdown=AsyncMock(),
        async_get_shutdown_local=AsyncMock(return_value=local),
    )
    entry = SimpleNamespace(options=options or {})
    return SimpleNamespace(
        data=data,
        entry=entry,
        client=client,
        async_refresh=AsyncMock(),
        async_request_refresh=AsyncMock(),
        last_update_success=True,
    )


@pytest.mark.asyncio
async def test_apply_refuses_when_recommendation_has_problem() -> None:
    data = {
        "battery_runtime": 120,
        "battery_capacity": 40.0,
        "low_battery_threshold": 30,
        "raw_shutdown_local": {"batModeShutdownTime": 30, "batCapacity": 30},
    }
    assert recommendation(data, DEFAULT_OPTIONS).problem is not None
    coordinator = _coordinator(data)
    with pytest.raises(ServiceValidationError):
        await async_apply_recommended_shutdown(coordinator)


@pytest.mark.asyncio
async def test_apply_writes_when_recommendation_ok() -> None:
    data = {
        "battery_runtime": 2340,
        "battery_capacity": 90.0,
        "low_battery_threshold": 30,
        "raw_shutdown_local": {
            "batModeShutdownTime": 30,
            "batModeShutdownSeconds": 0,
            "batCapacity": 30,
            "shutdownTimeMillis": 120000,
            "shutdownTime": 2,
            "batModeShutdownUps": False,
        },
    }
    coordinator = _coordinator(data)
    await async_apply_recommended_shutdown(coordinator)
    coordinator.client.async_get_shutdown_local.assert_awaited_once()
    coordinator.client.async_update_local_shutdown.assert_awaited_once()
    fields = coordinator.client.async_update_local_shutdown.await_args.args[0]
    assert fields["batModeShutdownTime"] == "10"
    assert fields["batModeShutdownUps"] == "on"
    coordinator.async_request_refresh.assert_awaited_once()

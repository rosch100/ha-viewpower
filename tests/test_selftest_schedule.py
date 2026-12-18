"""Scheduled battery self-test: opt-in default, due calculation, mains check."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import custom_components.viewpower.coordinator as coordinator_module
import pytest
from custom_components.viewpower.client import ViewPowerError
from custom_components.viewpower.const import (
    CONF_ENABLE_SCHEDULED_SELFTEST,
    CONF_SELFTEST_INTERVAL_DAYS,
    DEFAULT_ENABLE_SCHEDULED_SELFTEST,
    DEFAULT_SELFTEST_INTERVAL_DAYS,
    SELFTEST_RETRY_SECONDS,
    options_with_defaults,
)
from custom_components.viewpower.coordinator import ViewPowerCoordinator
from custom_components.viewpower.selftest import (
    can_run_battery_test,
    on_mains,
    selftest_due,
)
from freezegun.api import FrozenDateTimeFactory
from homeassistant.util import dt as dt_util

START = "2026-12-01T10:00:00+00:00"
DAY = 24 * 3600


def test_scheduled_selftest_defaults_to_off() -> None:
    assert DEFAULT_ENABLE_SCHEDULED_SELFTEST is False
    assert options_with_defaults({})[CONF_ENABLE_SCHEDULED_SELFTEST] is False
    assert (
        options_with_defaults({})[CONF_SELFTEST_INTERVAL_DAYS]
        == DEFAULT_SELFTEST_INTERVAL_DAYS
    )
    assert DEFAULT_SELFTEST_INTERVAL_DAYS == 30


def test_selftest_due_uses_last_test_or_due_from(
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    interval = timedelta(days=30)

    assert selftest_due({"last_test": None, "due_from": START}, interval) is False
    freezer.tick(30 * DAY + 60)
    assert selftest_due({"last_test": None, "due_from": START}, interval) is True

    freezer.move_to(START)
    assert (
        selftest_due(
            {"last_test": "2026-11-01T10:00:00+00:00", "due_from": START},
            interval,
        )
        is True
    )
    assert (
        selftest_due(
            {"last_test": "2026-12-01T09:00:00+00:00", "due_from": START},
            timedelta(days=1),
        )
        is False
    )


def test_selftest_due_rejects_invalid_time() -> None:
    with pytest.raises(ValueError, match="not a valid date"):
        selftest_due({"last_test": "not a time", "due_from": None}, timedelta(days=1))


def test_on_mains_requires_positive_input_voltage() -> None:
    assert on_mains({"input_voltage": 230.0}) is True
    assert on_mains({"input_voltage": 0}) is False
    assert on_mains({"input_voltage": None}) is False
    assert on_mains({}) is False


def test_can_run_battery_test_is_truthy() -> None:
    assert can_run_battery_test({"can_battery_test": True}) is True
    assert can_run_battery_test({"can_battery_test": 1}) is True
    assert can_run_battery_test({"can_battery_test": "true"}) is True
    assert can_run_battery_test({"can_battery_test": False}) is False
    assert can_run_battery_test({"can_battery_test": "false"}) is False
    assert can_run_battery_test({"can_battery_test": None}) is False
    assert can_run_battery_test({}) is False


def _coordinator(
    monkeypatch: pytest.MonkeyPatch,
    *,
    options: dict[str, Any] | None = None,
    state: dict[str, Any] | None = None,
    clock: dict[str, float] | None = None,
) -> ViewPowerCoordinator:
    """Minimal coordinator for schedule unit tests (no HA setup)."""
    mono = clock if clock is not None else {"now": 0.0}
    monkeypatch.setattr(
        coordinator_module,
        "time",
        SimpleNamespace(monotonic=lambda: mono["now"]),
    )
    store = MagicMock()
    store.async_load = AsyncMock(return_value=None)
    store.async_save = AsyncMock()
    client = SimpleNamespace(async_realtime_ctrl=AsyncMock())
    entry = SimpleNamespace(options=options or {}, entry_id="entry-1")
    coordinator = object.__new__(ViewPowerCoordinator)
    coordinator.hass = MagicMock()
    coordinator.client = client
    coordinator.entry = entry
    coordinator.data = None
    coordinator._selftest_store = store
    coordinator._selftest_state = state
    coordinator._selftest_lock = asyncio.Lock()
    coordinator._next_selftest = 0.0
    coordinator._problems = SimpleNamespace(
        report=MagicMock(),
        clear=MagicMock(),
    )
    return coordinator


@pytest.mark.asyncio
async def test_default_setup_does_not_run_scheduled_selftest(
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    coordinator = _coordinator(
        monkeypatch,
        state={"due_from": START, "last_test": None},
    )
    freezer.tick(30 * DAY + 60)
    data = {
        "input_voltage": 230.0,
        "can_battery_test": True,
        "port_name": "USB",
    }
    await coordinator._async_scheduled_selftest(data)
    coordinator.client.async_realtime_ctrl.assert_not_awaited()


@pytest.mark.asyncio
async def test_scheduled_selftest_runs_when_enabled_and_due(
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    state = {"due_from": START, "last_test": None}
    coordinator = _coordinator(
        monkeypatch,
        options={CONF_ENABLE_SCHEDULED_SELFTEST: True},
        state=state,
    )
    freezer.tick(30 * DAY + 60)
    data = {
        "input_voltage": 230.0,
        "can_battery_test": True,
        "port_name": "USB",
    }
    await coordinator._async_scheduled_selftest(data)
    coordinator.client.async_realtime_ctrl.assert_awaited_once_with(
        "USB", "secondsTestStart"
    )
    assert state["last_test"] is not None
    assert dt_util.parse_datetime(state["last_test"]) is not None
    coordinator._selftest_store.async_save.assert_awaited()
    coordinator._problems.clear.assert_called_with("selftest")


@pytest.mark.asyncio
async def test_scheduled_selftest_skips_without_mains(
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    coordinator = _coordinator(
        monkeypatch,
        options={CONF_ENABLE_SCHEDULED_SELFTEST: True},
        state={"due_from": START, "last_test": None},
    )
    freezer.tick(31 * DAY)
    data = {
        "input_voltage": 0.0,
        "can_battery_test": True,
        "port_name": "USB",
    }
    with caplog.at_level(logging.DEBUG):
        await coordinator._async_scheduled_selftest(data)
    coordinator.client.async_realtime_ctrl.assert_not_awaited()
    assert "postponed: no mains power" in caplog.text


@pytest.mark.asyncio
async def test_scheduled_selftest_skips_without_can_battery_test(
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(START)
    coordinator = _coordinator(
        monkeypatch,
        options={CONF_ENABLE_SCHEDULED_SELFTEST: True},
        state={"due_from": START, "last_test": None},
    )
    freezer.tick(31 * DAY)
    data = {
        "input_voltage": 230.0,
        "can_battery_test": False,
        "port_name": "USB",
    }
    with caplog.at_level(logging.DEBUG):
        await coordinator._async_scheduled_selftest(data)
    coordinator.client.async_realtime_ctrl.assert_not_awaited()
    assert "canBatteryTest is not available" in caplog.text


@pytest.mark.asyncio
async def test_scheduled_selftest_retries_after_failure(
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    clock = {"now": 100.0}
    coordinator = _coordinator(
        monkeypatch,
        options={CONF_ENABLE_SCHEDULED_SELFTEST: True},
        state={"due_from": START, "last_test": None},
        clock=clock,
    )
    coordinator.client.async_realtime_ctrl = AsyncMock(
        side_effect=ViewPowerError("busy")
    )
    freezer.tick(31 * DAY)
    data = {
        "input_voltage": 230.0,
        "can_battery_test": True,
        "port_name": "USB",
    }
    await coordinator._async_scheduled_selftest(data)
    assert coordinator._next_selftest == 100.0 + SELFTEST_RETRY_SECONDS
    coordinator._problems.report.assert_called_once()

    coordinator.client.async_realtime_ctrl.reset_mock()
    clock["now"] = 100.0 + SELFTEST_RETRY_SECONDS - 1
    await coordinator._async_scheduled_selftest(data)
    coordinator.client.async_realtime_ctrl.assert_not_awaited()

    coordinator.client.async_realtime_ctrl = AsyncMock()
    clock["now"] = 100.0 + SELFTEST_RETRY_SECONDS
    await coordinator._async_scheduled_selftest(data)
    coordinator.client.async_realtime_ctrl.assert_awaited_once()


@pytest.mark.asyncio
async def test_manual_run_records_last_test(
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    state = {"due_from": START, "last_test": None}
    coordinator = _coordinator(monkeypatch, state=state)
    coordinator.data = {"port_name": "COM1", "input_voltage": 230.0}
    await coordinator.async_run_selftest()
    coordinator.client.async_realtime_ctrl.assert_awaited_once_with(
        "COM1", "secondsTestStart"
    )
    assert state["last_test"] == dt_util.utcnow().isoformat()


@pytest.mark.asyncio
async def test_load_selftest_state_anchors_due_from(
    monkeypatch: pytest.MonkeyPatch,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(START)
    coordinator = _coordinator(monkeypatch, state=None)
    coordinator._selftest_store.async_load = AsyncMock(return_value=None)
    loaded = await coordinator._async_load_selftest_state()
    assert loaded["due_from"] == dt_util.utcnow().isoformat()
    assert loaded["last_test"] is None
    coordinator._selftest_store.async_save.assert_awaited_once()

"""Tests for ViewPower shutdown form mapping."""

import json
from pathlib import Path

from custom_components.viewpower.shutdown_settings import (
    device_shutdown_seconds,
    form_fields_from_local,
    low_battery_threshold_percent,
    with_bat_capacity,
    with_bat_mode_shutdown_seconds,
)

FIXTURE = json.loads(
    (
        Path(__file__).parent
        / "fixtures"
        / "shutdown-getDefaultLocal-live-2026-12-14.json"
    ).read_text(encoding="utf-8")
)


def test_device_shutdown_prefers_millis() -> None:
    assert device_shutdown_seconds(FIXTURE) == 120


def test_low_battery_threshold() -> None:
    assert low_battery_threshold_percent(FIXTURE) == 30


def test_form_fields_bool_and_mode() -> None:
    fields = form_fields_from_local(FIXTURE)
    assert fields["modeShutdown"] == "0"
    assert fields["batModeShutdownTime"] == "30"
    assert "batCapacityShutdown" not in fields
    assert fields["turnOnUPS"] == "on"


def test_with_bat_mode_shutdown_seconds() -> None:
    fields = with_bat_mode_shutdown_seconds(FIXTURE, 360)
    assert fields["batModeShutdownTime"] == "6"
    assert fields["batModeShutdownSeconds"] == "0"
    assert fields["shutdownTime"] == "6"
    assert fields["shutdownTimeMillis"] == "360000"


def test_with_bat_capacity() -> None:
    fields = with_bat_capacity(FIXTURE, 25)
    assert fields["batCapacity"] == "25"

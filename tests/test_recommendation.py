"""Tests for ViewPower shutdown recommendation."""

from custom_components.viewpower.const import (
    CONF_ASSUMED_OS_SHUTDOWN,
    CONF_SAFETY_MARGIN,
    DEFAULT_OPTIONS,
)
from custom_components.viewpower.shutdown_recommendation import (
    battery_reserve_seconds,
    recommendation,
    shutdown_time_to_viewpower_minutes,
)


def test_battery_reserve_linear() -> None:
    assert battery_reserve_seconds(2340, 90, 30) == 1560
    assert battery_reserve_seconds(2340, 30, 30) == 0
    assert battery_reserve_seconds(2340, 20, 30) == 0


def test_recommendation_from_defaults() -> None:
    data = {
        "battery_runtime": 2340,
        "battery_capacity": 90.0,
        "low_battery_threshold": 30,
    }
    rec = recommendation(data, DEFAULT_OPTIONS)
    # 180 s OS + 180 s margin = 360 s → next choice 600 s
    assert rec.shutdown_time == 600
    assert rec.battery_reserve == 1560
    assert rec.problem is None


def test_recommendation_problem_when_reserve_short() -> None:
    data = {
        "battery_runtime": 120,
        "battery_capacity": 40.0,
        "low_battery_threshold": 30,
    }
    opts = {
        **DEFAULT_OPTIONS,
        CONF_ASSUMED_OS_SHUTDOWN: 180,
        CONF_SAFETY_MARGIN: 180,
    }
    rec = recommendation(data, opts)
    assert rec.shutdown_time == 600
    assert rec.battery_reserve == 30
    assert rec.problem is not None


def test_shutdown_time_to_minutes() -> None:
    assert shutdown_time_to_viewpower_minutes(600) == 10
    assert shutdown_time_to_viewpower_minutes(61) == 2

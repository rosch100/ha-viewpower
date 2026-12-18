"""Recommended shutdown time and battery reserve for ViewPower (calculated)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final

from .const import (
    CONF_ASSUMED_OS_SHUTDOWN,
    CONF_SAFETY_MARGIN,
    DEFAULT_ASSUMED_OS_SHUTDOWN,
    OS_SHUTDOWN_MEASURED,
    SECONDS_PER_MINUTE,
    options_with_defaults,
)
from .shutdown_calibration import choice_at_least, os_shutdown_seconds

# ViewPower batModeShutdownTime is free-form minutes; expose second choices for HA UX.
OS_SHUTDOWN_CHOICES: Final[tuple[int, ...]] = (
    60,
    120,
    180,
    300,
    600,
    900,
    1200,
    1500,
    1800,
    2700,
    3600,
)

DEFAULT_LOW_BATTERY_PERCENT: Final = 30


@dataclass(frozen=True)
class Recommendation:
    """Recommendation result; None means not determinable."""

    shutdown_time: int | None
    battery_reserve: int | None
    problem: str | None


def battery_reserve_seconds(
    runtime_seconds: int,
    capacity_percent: float,
    low_threshold_percent: int,
) -> int:
    """Estimate remaining runtime at the low-battery threshold (linear model)."""
    if capacity_percent <= low_threshold_percent:
        return 0
    if capacity_percent <= 0:
        return 0
    return int(
        runtime_seconds * (capacity_percent - low_threshold_percent) / capacity_percent
    )


def _assumed_os_seconds(
    data: dict[str, Any], options: dict[str, Any]
) -> tuple[int, str]:
    """Resolve assumed OS shutdown seconds and source from options and measurement."""
    option = options[CONF_ASSUMED_OS_SHUTDOWN]
    if option == OS_SHUTDOWN_MEASURED:
        measured_raw = data.get("measured_os_shutdown_seconds")
        measured = int(measured_raw) if measured_raw is not None else None
        return os_shutdown_seconds(
            None,
            None,
            OS_SHUTDOWN_CHOICES,
            DEFAULT_ASSUMED_OS_SHUTDOWN,
            measured=measured,
        )
    return os_shutdown_seconds(
        int(option),
        None,
        OS_SHUTDOWN_CHOICES,
        DEFAULT_ASSUMED_OS_SHUTDOWN,
    )


def recommendation(
    data: dict[str, Any], options: dict[str, Any] | None
) -> Recommendation:
    """Compute recommended shutdown seconds and battery reserve from coordinator data."""
    opts = options_with_defaults(options)
    os_seconds, source = _assumed_os_seconds(data, opts)
    if opts[CONF_ASSUMED_OS_SHUTDOWN] == OS_SHUTDOWN_MEASURED and source == "default":
        return Recommendation(
            shutdown_time=None,
            battery_reserve=None,
            problem=(
                "No measured OS shutdown time is available yet; "
                "run Start OS shutdown measurement or choose a fixed duration"
            ),
        )

    required = os_seconds + int(opts[CONF_SAFETY_MARGIN])
    shutdown_time = choice_at_least(required, OS_SHUTDOWN_CHOICES)
    if shutdown_time is None:
        return Recommendation(
            shutdown_time=None,
            battery_reserve=None,
            problem=(
                f"Required shutdown time {required} s exceeds the largest "
                f"supported choice ({OS_SHUTDOWN_CHOICES[-1]} s)"
            ),
        )

    runtime = data.get("battery_runtime")
    capacity = data.get("battery_capacity")
    if runtime is None or capacity is None:
        return Recommendation(
            shutdown_time=shutdown_time,
            battery_reserve=None,
            problem="Battery runtime or capacity is unavailable",
        )

    threshold = data.get("low_battery_threshold")
    if threshold is None:
        threshold = DEFAULT_LOW_BATTERY_PERCENT
    reserve = battery_reserve_seconds(int(runtime), float(capacity), int(threshold))
    problem = None
    if reserve < shutdown_time:
        problem = (
            f"Estimated battery reserve {reserve} s is shorter than the required "
            f"shutdown time {shutdown_time} s"
        )
    return Recommendation(
        shutdown_time=shutdown_time, battery_reserve=reserve, problem=problem
    )


def shutdown_time_to_viewpower_minutes(seconds: int) -> int:
    """Convert recommended seconds to whole minutes for ViewPower form fields."""
    minutes = (seconds + SECONDS_PER_MINUTE - 1) // SECONDS_PER_MINUTE
    return max(0, minutes)

"""Map ViewPower local-shutdown JSON to form fields and HA values."""

from __future__ import annotations

from typing import Any

from .const import SECONDS_PER_MINUTE


def form_fields_from_local(local: dict[str, Any]) -> dict[str, str]:
    """Build a form-urlencoded payload from getDefaultLocal JSON."""
    fields: dict[str, str] = {}
    for key, value in local.items():
        if isinstance(value, bool):
            if value:
                fields[key] = "on"
            continue
        if value is None:
            continue
        fields[key] = str(value)
    # Radios / mode flags the UI expects as modeShutdown values
    if local.get("batCapacityShutdown"):
        fields["modeShutdown"] = "2"
    elif local.get("noShutLocalExecute"):
        fields["modeShutdown"] = "1"
    else:
        fields["modeShutdown"] = "0"
    return fields


def device_shutdown_seconds(local: dict[str, Any]) -> int | None:
    """Prefer millis, else batModeShutdownTime minutes + seconds."""
    millis = local.get("shutdownTimeMillis")
    if isinstance(millis, (int, float)) and millis > 0:
        return int(millis) // 1000
    minutes = local.get("batModeShutdownTime")
    seconds = local.get("batModeShutdownSeconds") or 0
    if isinstance(minutes, (int, float)):
        return int(minutes) * SECONDS_PER_MINUTE + int(seconds)
    return None


def low_battery_threshold_percent(local: dict[str, Any]) -> int | None:
    """Capacity threshold used for capacity-based local shutdown."""
    capacity = local.get("batCapacity")
    if isinstance(capacity, (int, float)):
        return int(capacity)
    return None


def with_bat_mode_shutdown_seconds(
    local: dict[str, Any], total_seconds: int
) -> dict[str, str]:
    """Return form fields with batModeShutdown time set from total seconds."""
    minutes = total_seconds // SECONDS_PER_MINUTE
    seconds = total_seconds % SECONDS_PER_MINUTE
    updated = {
        **local,
        "batModeShutdownTime": minutes,
        "batModeShutdownSeconds": seconds,
    }
    if "shutdownTimeMillis" in local:
        updated["shutdownTimeMillis"] = total_seconds * 1000
    if "shutdownTime" in local:
        updated["shutdownTime"] = minutes
    return form_fields_from_local(updated)


def with_bat_capacity(local: dict[str, Any], percent: int) -> dict[str, str]:
    """Return form fields with batCapacity updated."""
    updated = {**local, "batCapacity": percent}
    return form_fields_from_local(updated)

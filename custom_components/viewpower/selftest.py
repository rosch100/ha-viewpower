"""Battery self-test schedule helpers for ViewPower.

ViewPower has no completion payload after a battery test (unlike PowerMaster+).
A successful realtime start is treated as schedule completion: ``last_test`` is
set so the next interval starts from that moment.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .values import parse_bool

SELFTEST_STORAGE_VERSION: Final = 1


def selftest_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Persistent self-test schedule record for one config entry."""
    return Store(hass, SELFTEST_STORAGE_VERSION, f"{DOMAIN}_selftest_{entry_id}")


def empty_selftest_state() -> dict[str, Any]:
    """Initial store content before the first scheduled or manual self-test."""
    return {
        "due_from": None,
        "last_test": None,
    }


def parse_selftest_timestamp(value: Any) -> datetime | None:
    """Parse a stored self-test time (ISO string)."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if "T" not in text and " " in text:
        text = text.replace(" ", "T", 1)
    parsed = dt_util.parse_datetime(text)
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=dt_util.UTC)
    return dt_util.as_utc(parsed)


def on_mains(data: dict[str, Any]) -> bool:
    """True when the UPS reports a positive input voltage."""
    voltage = data.get("input_voltage")
    return isinstance(voltage, (int, float)) and voltage > 0


def can_run_battery_test(data: dict[str, Any]) -> bool:
    """True when ViewPower reports that a battery test can be started."""
    return parse_bool(data.get("can_battery_test")) is True


def selftest_due(state: dict[str, Any], interval: timedelta) -> bool:
    """True when the interval has elapsed since last_test or due_from."""
    base = parse_selftest_timestamp(state.get("last_test") or state.get("due_from"))
    if base is None:
        raise ValueError("stored self test time is not a valid date")
    return dt_util.utcnow() - base >= interval

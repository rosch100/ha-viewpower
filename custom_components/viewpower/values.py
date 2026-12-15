"""Parse ViewPower workInfo scalars without inventing dummy values."""

from __future__ import annotations

from typing import Any

_SENTINELS = frozenset({"", "----", "null", "None", "N/A", "n/a"})


def is_sentinel(raw: Any) -> bool:
    """Return True for empty or ViewPower placeholder values."""
    if raw is None:
        return True
    return isinstance(raw, str) and raw.strip() in _SENTINELS


def parse_number(raw: Any) -> float | None:
    """Parse a numeric field; sentinels and garbage become None."""
    if is_sentinel(raw):
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    text = str(raw).strip()
    if text in _SENTINELS:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_load_percent(raw: Any) -> float | None:
    """Parse outputLoadPercent including zero-padded strings such as ``008``."""
    return parse_number(raw)


def minutes_to_seconds(raw: Any) -> int | None:
    """Convert ViewPower remaining minutes to seconds for HA."""
    minutes = parse_number(raw)
    if minutes is None:
        return None
    return int(minutes * 60)

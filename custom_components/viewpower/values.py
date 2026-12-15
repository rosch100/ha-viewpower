"""Parse ViewPower workInfo scalars without inventing dummy values."""

from __future__ import annotations

import math
import re
from typing import Any

_SENTINELS = frozenset({"", "----", "null", "None", "N/A", "n/a"})
_BOOL_TRUE = frozenset({"1", "true", "on", "yes"})
_BOOL_FALSE = frozenset({"0", "false", "off", "no"})
_MORPHOLOGY_LABELS = {
    "line-interactive": "Line-Interactive",
    "online": "Online",
    "offline": "Offline",
}
_DEVICE_TREE_USB = re.compile(
    r"^USB\s*\(\s*id=([0-9A-Fa-f]+)(?:_([A-Za-z0-9]+))?\s*\)$",
    re.IGNORECASE,
)


def is_sentinel(raw: Any) -> bool:
    """Return True for empty or ViewPower placeholder values."""
    if raw is None:
        return True
    return isinstance(raw, str) and raw.strip() in _SENTINELS


def parse_number(raw: Any) -> float | None:
    """Parse a numeric field; sentinels, NaN/Inf and garbage become None."""
    if is_sentinel(raw):
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        value = float(raw)
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    text = str(raw).strip()
    if text in _SENTINELS:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if math.isnan(value) or math.isinf(value):
        return None
    return value


def parse_bool(raw: Any) -> bool | None:
    """Parse a ViewPower boolean; unknown strings stay None."""
    if raw is None:
        return None
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, (int, float)):
        if math.isnan(float(raw)) or math.isinf(float(raw)):
            return None
        return raw != 0
    if isinstance(raw, str):
        text = raw.strip().lower()
        if text in _BOOL_TRUE:
            return True
        if text in _BOOL_FALSE or text in _SENTINELS:
            return False if text in _BOOL_FALSE else None
        return None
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


def text_or_none(raw: Any) -> str | None:
    """Return stripped text; ViewPower placeholders become None."""
    if is_sentinel(raw):
        return None
    text = str(raw).strip()
    return text or None


def morphology_label(raw: Any) -> str | None:
    """Normalize ViewPower topology strings for device display."""
    text = text_or_none(raw)
    if text is None:
        return None
    return _MORPHOLOGY_LABELS.get(text.casefold(), text)


def humanize_device_tree_name(name: str) -> str:
    """Turn ViewPower tree labels such as ``USB (id=2616F549_PMV)`` into a clear name."""
    match = _DEVICE_TREE_USB.match(name.strip())
    if match is None:
        return name
    usb_id, protocol = match.group(1), match.group(2)
    if protocol:
        return f"USV USB {usb_id} ({protocol})"
    return f"USV USB {usb_id}"


def device_label_from_tree(tree: Any, port_name: str) -> str | None:
    """Pick the device-tree node whose USB id equals the active port id."""
    if not isinstance(tree, list) or not port_name:
        return None
    port_id = port_name.removeprefix("USB").removeprefix("usb")
    if not port_id:
        return None
    port_id_fold = port_id.casefold()
    for node in tree:
        if not isinstance(node, dict):
            continue
        name = text_or_none(node.get("name"))
        if name is None:
            continue
        match = _DEVICE_TREE_USB.match(name.strip())
        if match is not None and match.group(1).casefold() == port_id_fold:
            return humanize_device_tree_name(name)
        if name.casefold() == port_name.casefold():
            return humanize_device_tree_name(name)
    return None


def ups_model_label(
    *,
    product_name: str | None,
    ups_type: str | None,
    morphological: str | None,
    protocol_type: str | None,
) -> str | None:
    """Build a compact UPS model string from the best available ViewPower fields."""
    product_name = text_or_none(product_name)
    ups_type = text_or_none(ups_type)
    protocol_type = text_or_none(protocol_type)
    topology = morphology_label(morphological)
    if product_name:
        return product_name
    if ups_type and topology:
        return f"{ups_type} ({topology})"
    if ups_type:
        return ups_type
    if topology:
        return topology
    return protocol_type

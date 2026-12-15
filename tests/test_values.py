"""Unit tests for ViewPower value parsing."""

from custom_components.viewpower.values import (
    device_label_from_tree,
    is_sentinel,
    minutes_to_seconds,
    parse_bool,
    parse_load_percent,
    parse_number,
    text_or_none,
    ups_model_label,
)


def test_sentinel_detection() -> None:
    assert is_sentinel(None)
    assert is_sentinel("")
    assert is_sentinel("----")
    assert not is_sentinel("228.7")


def test_parse_number() -> None:
    assert parse_number("228.7") == 228.7
    assert parse_number(90) == 90.0
    assert parse_number("----") is None
    assert parse_number("") is None
    assert parse_number("nope") is None
    assert parse_number("NaN") is None
    assert parse_number("inf") is None


def test_parse_bool() -> None:
    assert parse_bool(True) is True
    assert parse_bool(False) is False
    assert parse_bool("0") is False
    assert parse_bool("false") is False
    assert parse_bool("1") is True
    assert parse_bool("maybe") is None


def test_parse_load_percent_zero_padded() -> None:
    assert parse_load_percent("008") == 8.0


def test_minutes_to_seconds() -> None:
    assert minutes_to_seconds(39) == 2340
    assert minutes_to_seconds("39") == 2340
    assert minutes_to_seconds("----") is None


def test_text_or_none() -> None:
    assert text_or_none("----") is None
    assert text_or_none("  PMVH ") == "PMVH"


def test_device_label_from_tree() -> None:
    tree = [
        {"id": "1", "name": "CURRENT", "pId": "0"},
        {"id": "111", "name": "USB (id=2616F549_PMV)", "pId": "11"},
    ]
    assert device_label_from_tree(tree, "USB2616F549") == "USV USB 2616F549 (PMV)"
    assert device_label_from_tree([], "USB2616F549") is None
    collision = [
        {"id": "1", "name": "USB (id=12616F549_PMV)", "pId": "0"},
        {"id": "2", "name": "USB (id=2616F549_PMV)", "pId": "0"},
    ]
    assert device_label_from_tree(collision, "USB2616F549") == (
        "USV USB 2616F549 (PMV)"
    )
    assert device_label_from_tree(collision, "USB12616F549") == (
        "USV USB 12616F549 (PMV)"
    )


def test_ups_model_label() -> None:
    assert (
        ups_model_label(
            product_name=None,
            ups_type="PMVH",
            morphological="line-interactive",
            protocol_type="PMV",
        )
        == "PMVH (Line-Interactive)"
    )
    assert (
        ups_model_label(
            product_name="VI 1500",
            ups_type="PMVH",
            morphological="line-interactive",
            protocol_type="PMV",
        )
        == "VI 1500"
    )
    assert (
        ups_model_label(
            product_name="----",
            ups_type="PMVH",
            morphological="line-interactive",
            protocol_type="PMV",
        )
        == "PMVH (Line-Interactive)"
    )
    assert (
        ups_model_label(
            product_name="----",
            ups_type="----",
            morphological="line-interactive",
            protocol_type="----",
        )
        == "Line-Interactive"
    )

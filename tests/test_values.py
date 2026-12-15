"""Unit tests for ViewPower value parsing."""

from custom_components.viewpower.values import (
    is_sentinel,
    minutes_to_seconds,
    parse_load_percent,
    parse_number,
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


def test_parse_load_percent_zero_padded() -> None:
    assert parse_load_percent("008") == 8.0


def test_minutes_to_seconds() -> None:
    assert minutes_to_seconds(39) == 2340
    assert minutes_to_seconds("39") == 2340
    assert minutes_to_seconds("----") is None

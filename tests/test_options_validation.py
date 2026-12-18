"""Options schema: measured OS shutdown and ping target validation."""

from __future__ import annotations

import pytest
import voluptuous as vol
from custom_components.viewpower.config_flow import OPTIONS_SCHEMA
from custom_components.viewpower.const import (
    CONF_ASSUMED_OS_SHUTDOWN,
    CONF_AUTO_APPLY_SHUTDOWN_SETTINGS,
    CONF_PING_TARGET,
    CONF_SAFETY_MARGIN,
    CONF_TURN_OFF_UPS,
    OS_SHUTDOWN_MEASURED,
)


def _base_options(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        CONF_AUTO_APPLY_SHUTDOWN_SETTINGS: False,
        CONF_SAFETY_MARGIN: 3,
        CONF_ASSUMED_OS_SHUTDOWN: "180",
        CONF_TURN_OFF_UPS: True,
        CONF_PING_TARGET: "",
    }
    data.update(overrides)
    return data


def test_options_accept_measured_and_empty_ping() -> None:
    result = OPTIONS_SCHEMA(
        _base_options(**{CONF_ASSUMED_OS_SHUTDOWN: OS_SHUTDOWN_MEASURED})
    )
    assert result[CONF_ASSUMED_OS_SHUTDOWN] == OS_SHUTDOWN_MEASURED
    assert result[CONF_PING_TARGET] == ""


def test_options_accept_valid_ping_target() -> None:
    result = OPTIONS_SCHEMA(
        _base_options(**{CONF_PING_TARGET: "192.168.1.50"})
    )
    assert result[CONF_PING_TARGET] == "192.168.1.50"


def test_options_reject_invalid_ping_target() -> None:
    with pytest.raises(vol.Invalid):
        OPTIONS_SCHEMA(_base_options(**{CONF_PING_TARGET: "evil;rm"}))


def test_options_reject_unsupported_os_shutdown_choice() -> None:
    with pytest.raises(vol.Invalid):
        OPTIONS_SCHEMA(_base_options(**{CONF_ASSUMED_OS_SHUTDOWN: "90"}))

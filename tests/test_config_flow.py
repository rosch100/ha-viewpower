"""Config-flow schema checks (password selector, no credential defaults)."""

from __future__ import annotations

import voluptuous as vol
from custom_components.viewpower.config_flow import (
    OPTIONS_SCHEMA,
    REAUTH_SCHEMA,
    RECONFIGURE_SCHEMA,
    USER_SCHEMA,
)
from custom_components.viewpower.const import (
    CONF_ASSUMED_OS_SHUTDOWN,
    CONF_PING_TARGET,
    DEFAULT_AUTO_APPLY_SHUTDOWN_SETTINGS,
    OS_SHUTDOWN_MEASURED,
)
from homeassistant.const import CONF_PASSWORD
from homeassistant.helpers import selector


def test_password_fields_use_password_text_selector_without_default() -> None:
    for schema in (USER_SCHEMA, REAUTH_SCHEMA, RECONFIGURE_SCHEMA):
        key = next(
            marker
            for marker in schema.schema
            if isinstance(marker, vol.Required) and marker.schema == CONF_PASSWORD
        )
        assert key.default == vol.UNDEFINED
        field = schema.schema[key]
        assert isinstance(field, selector.TextSelector)
        assert field.config["type"] == selector.TextSelectorType.PASSWORD


def test_auto_apply_is_off_by_default() -> None:
    assert DEFAULT_AUTO_APPLY_SHUTDOWN_SETTINGS is False


def test_options_schema_includes_measured_and_ping_target() -> None:
    keys = {getattr(marker, "schema", marker) for marker in OPTIONS_SCHEMA.schema}
    assert CONF_ASSUMED_OS_SHUTDOWN in keys
    assert CONF_PING_TARGET in keys
    assert OS_SHUTDOWN_MEASURED == "measured"

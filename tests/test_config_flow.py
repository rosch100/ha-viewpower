"""Config flow: UI setup, errors, duplicates, reauth and reconfigure."""

from __future__ import annotations

from typing import Any

import pytest
import voluptuous as vol
from custom_components.viewpower.client import (
    ViewPowerAuthError,
    ViewPowerClient,
    ViewPowerError,
    ViewPowerNotInitializedError,
)
from custom_components.viewpower.config_flow import (
    OPTIONS_SCHEMA,
    REAUTH_SCHEMA,
    RECONFIGURE_SCHEMA,
    USER_SCHEMA,
)
from custom_components.viewpower.const import (
    CONF_ASSUMED_OS_SHUTDOWN,
    CONF_PATH,
    CONF_PING_TARGET,
    DEFAULT_AUTO_APPLY_SHUTDOWN_SETTINGS,
    DEFAULT_PASSWORD,
    DEFAULT_PATH,
    DEFAULT_PORT,
    DEFAULT_USERNAME,
    DOMAIN,
    OS_SHUTDOWN_MEASURED,
)
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import selector
from pytest_homeassistant.common import MockConfigEntry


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


USER_INPUT: dict[str, Any] = {
    CONF_HOST: "ups.example",
    CONF_PORT: DEFAULT_PORT,
    CONF_PATH: DEFAULT_PATH,
    CONF_USERNAME: DEFAULT_USERNAME,
    CONF_PASSWORD: DEFAULT_PASSWORD,
}

RECONFIGURE_INPUT = {k: v for k, v in USER_INPUT.items() if k != CONF_HOST}


def _fail_validate(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    async def _validate(self: ViewPowerClient) -> None:
        raise error

    monkeypatch.setattr(ViewPowerClient, "async_validate", _validate)


def _succeed_validate(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _validate(self: ViewPowerClient) -> None:
        return None

    monkeypatch.setattr(ViewPowerClient, "async_validate", _validate)


async def test_user_flow_creates_entry(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _succeed_validate(monkeypatch)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "ViewPower ups.example"
    assert result["data"][CONF_HOST] == "ups.example"


async def test_user_flow_invalid_auth(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fail_validate(monkeypatch, ViewPowerAuthError("login rejected"))
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_cannot_connect(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fail_validate(monkeypatch, ViewPowerError("unreachable"))
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_not_initialized(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fail_validate(monkeypatch, ViewPowerNotInitializedError("not initialized"))
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "not_initialized"}


async def test_user_flow_aborts_for_configured_host(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _succeed_validate(monkeypatch)
    existing = MockConfigEntry(
        domain=DOMAIN, unique_id="ups.example", title="ViewPower", data=USER_INPUT
    )
    existing.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_with_new_password_succeeds(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _succeed_validate(monkeypatch)
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="ups.example", title="ViewPower", data=USER_INPUT
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_USERNAME: DEFAULT_USERNAME, CONF_PASSWORD: "new-secret"},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_PASSWORD] == "new-secret"


async def test_reconfigure_changes_settings_and_reloads(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _succeed_validate(monkeypatch)

    async def _no_login(self: ViewPowerClient) -> None:
        return None

    monkeypatch.setattr(ViewPowerClient, "async_login", _no_login)
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="ups.example", title="ViewPower", data=USER_INPUT
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": config_entries.SOURCE_RECONFIGURE,
            "entry_id": entry.entry_id,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    changed = {**RECONFIGURE_INPUT, CONF_PORT: 15179, CONF_PASSWORD: "new-secret"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], changed)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_PORT] == 15179
    assert entry.data[CONF_HOST] == "ups.example"
    assert entry.unique_id == "ups.example"


async def test_reconfigure_shows_errors_for_rejected_login(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fail_validate(monkeypatch, ViewPowerAuthError("login rejected"))
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="ups.example", title="ViewPower", data=USER_INPUT
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": config_entries.SOURCE_RECONFIGURE,
            "entry_id": entry.entry_id,
        },
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**RECONFIGURE_INPUT, CONF_PASSWORD: "wrong"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}
    assert entry.data[CONF_PASSWORD] == DEFAULT_PASSWORD

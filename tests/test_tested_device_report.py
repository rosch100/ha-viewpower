"""Prefill helpers for the GitHub tested-device issue form."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from custom_components.viewpower.tested_device_report import (
    build_issue_url,
    build_report_url,
    notification_message,
)
from homeassistant.exceptions import ServiceValidationError

_ISSUES_NEW = "https://github.com/rosch100/ha-viewpower/issues/new"
_INTEGRATION_VERSION = "0.7.1"


def test_build_issue_url_prefills_known_fields() -> None:
    url = build_issue_url(
        issues_new_url=_ISSUES_NEW,
        manufacturer="BlueWalker",
        model="PowerWalker VI 1000",
        ha_version="2026.12.0",
        integration_version_value=_INTEGRATION_VERSION,
        software_version="2.0",
        firmware="1.2.3",
        hw_version="1000 VA",
    )

    parsed = urlparse(url)
    assert parsed.path == "/rosch100/ha-viewpower/issues/new"
    query = {key: values[0] for key, values in parse_qs(parsed.query).items()}
    assert query["template"] == "tested_device.yml"
    assert query["title"] == "[Device]: PowerWalker VI 1000"
    assert query["manufacturer"] == "BlueWalker"
    assert query["model"] == "PowerWalker VI 1000"
    assert query["firmware"] == "1.2.3"
    assert query["hw_version"] == "1000 VA"
    assert query["software_version"] == "2.0"
    assert query["result"] == "works"


def test_notification_message_mentions_manual_submit() -> None:
    message = notification_message("https://example.test/issue", "PowerWalker VI 1000")
    assert "does not upload" in message
    assert "ViewPower version" in message


def test_build_report_url_from_coordinator_data() -> None:
    data: dict[str, Any] = {
        "buy_ups_pn": "PowerWalker VI 1000",
        "ups_type": "VI",
        "morphological": "line-interactive",
        "protocol_type": "PMV",
        "version": "2.0",
        "firmware_version": "1.2.3",
        "rated_capacity": "1000 VA",
    }
    url, model = build_report_url(
        data,
        integration_version_value=_INTEGRATION_VERSION,
        issues_new_url=_ISSUES_NEW,
    )
    assert model == "PowerWalker VI 1000"
    query = parse_qs(urlparse(url).query)
    assert query["firmware"] == ["1.2.3"]
    assert query["hw_version"] == ["1000 VA"]
    assert query["integration-version"] == [_INTEGRATION_VERSION]


def test_build_report_url_requires_model() -> None:
    with pytest.raises(ServiceValidationError, match="UPS model"):
        build_report_url(
            {},
            integration_version_value=_INTEGRATION_VERSION,
            issues_new_url=_ISSUES_NEW,
        )

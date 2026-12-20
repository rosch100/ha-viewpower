"""ViewPower domain services are admin-only."""

from __future__ import annotations

import pytest
from custom_components.viewpower.const import DOMAIN, SERVICE_APPLY_RECOMMENDED
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import Unauthorized
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockUser


async def test_apply_service_is_admin_only(
    hass: HomeAssistant,
    enable_custom_integrations: None,
    hass_read_only_user: MockUser,
) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_APPLY_RECOMMENDED,
            {"entry_id": "missing"},
            blocking=True,
            context=Context(user_id=hass_read_only_user.id),
        )

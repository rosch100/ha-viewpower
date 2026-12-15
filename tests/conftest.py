"""Shared pytest fixtures."""

import pytest


@pytest.fixture
def expected_lingering_timers() -> bool:
    """Coordinator refresh timers are expected to linger in HA tests."""
    return True

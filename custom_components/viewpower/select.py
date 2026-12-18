"""Select entity: the assumed OS shutdown time (writable option)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ViewPowerConfigEntry
from .const import CONF_ASSUMED_OS_SHUTDOWN, OS_SHUTDOWN_MEASURED
from .controls import OptionControl
from .device_info import device_info_for_data
from .shutdown_recommendation import OS_SHUTDOWN_CHOICES

# Option changes are written one at a time.
PARALLEL_UPDATES = 1

OS_SHUTDOWN_VALUES: list[str] = [
    OS_SHUTDOWN_MEASURED,
    *(str(choice) for choice in OS_SHUTDOWN_CHOICES),
]


class AssumedOsShutdownSelect(OptionControl, SelectEntity):
    """Choose the assumed OS shutdown time from a measurement or the page choices."""

    _attr_options = OS_SHUTDOWN_VALUES

    @property
    def current_option(self) -> str:
        return str(self._current)

    async def async_select_option(self, option: str) -> None:
        self._store(option if option == OS_SHUTDOWN_MEASURED else int(option))


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ViewPowerConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Create the select entity of the entry."""
    info: DeviceInfo = device_info_for_data(entry, entry.runtime_data.data)
    async_add_entities(
        [
            AssumedOsShutdownSelect(
                entry, info, CONF_ASSUMED_OS_SHUTDOWN, "assumed_os_shutdown"
            )
        ]
    )

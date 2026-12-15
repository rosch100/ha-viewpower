"""Poll ViewPower monitor, UPS info and shutdown settings."""

from __future__ import annotations

import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import ViewPowerAuthError, ViewPowerClient, ViewPowerError
from .const import (
    CONF_AUTO_APPLY_SHUTDOWN_SETTINGS,
    CONF_TURN_OFF_UPS,
    DOMAIN,
    SCAN_INTERVAL,
    options_with_defaults,
)
from .shutdown_calibration import ProblemLog, RetryBackoff
from .shutdown_recommendation import recommendation
from .shutdown_settings import (
    device_shutdown_seconds,
    low_battery_threshold_percent,
    with_bat_mode_shutdown_seconds,
)
from .values import minutes_to_seconds, parse_load_percent, parse_number

_LOGGER = logging.getLogger(__name__)


class ViewPowerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch and normalize ViewPower data."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: ViewPowerClient,
    ) -> None:
        super().__init__(
            hass,
            logger=_LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
            config_entry=entry,
        )
        self.client = client
        self.entry = entry
        self._write_backoff = RetryBackoff(time.monotonic)
        self._problems = ProblemLog(_LOGGER)

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            monitor = await self.client.async_get_monitor()
        except ViewPowerAuthError as err:
            raise ConfigEntryAuthFailed from err
        except ViewPowerError as err:
            raise UpdateFailed(str(err)) from err

        work = monitor.get("workInfo") or {}
        if not isinstance(work, dict):
            raise UpdateFailed("workInfo missing or invalid")

        port_name = monitor.get("portName") or ""
        ups_info: dict[str, Any] = {}
        shutdown_local: dict[str, Any] = {}
        shutdown_remote: dict[str, Any] = {}
        try:
            if port_name:
                ups_info = await self.client.async_get_ups_info(str(port_name))
            shutdown_local = await self.client.async_get_shutdown_local()
            shutdown_remote = await self.client.async_get_shutdown_remote()
        except ViewPowerAuthError as err:
            raise ConfigEntryAuthFailed from err
        except ViewPowerError as err:
            _LOGGER.debug("Optional ViewPower endpoints failed: %s", err)

        identity = ups_info.get("identity") if isinstance(ups_info, dict) else {}
        rating = ups_info.get("ratingInfo") if isinstance(ups_info, dict) else {}
        buy = ups_info.get("buyInfo") if isinstance(ups_info, dict) else {}
        if not isinstance(identity, dict):
            identity = {}
        if not isinstance(rating, dict):
            rating = {}
        if not isinstance(buy, dict):
            buy = {}

        warnings = work.get("warnings")
        warning_count = len(warnings) if isinstance(warnings, list) else None

        data: dict[str, Any] = {
            "raw_monitor": monitor,
            "raw_ups_info": ups_info,
            "raw_shutdown_local": shutdown_local,
            "raw_shutdown_remote": shutdown_remote,
            "port_name": port_name,
            "protocol_type": monitor.get("protocolType") or ups_info.get("protocolType"),
            "version": monitor.get("version"),
            "ups_state": work.get("workMode"),
            "input_voltage": parse_number(work.get("inputVoltage")),
            "input_frequency": parse_number(work.get("inputFrequency")),
            "output_voltage": parse_number(work.get("outputVoltage")),
            "output_frequency": parse_number(work.get("outputFrequency")),
            "output_load": parse_load_percent(work.get("outputLoadPercent")),
            "output_current": parse_number(work.get("outputCurrent")),
            "battery_capacity": parse_number(work.get("batteryCapacity")),
            "battery_voltage": parse_number(work.get("batteryVoltage")),
            "battery_runtime": minutes_to_seconds(work.get("batteryRemainTime")),
            "bypass_active": work.get("bypassActive"),
            "buzzer_ctrl": work.get("buzzerCtrl"),
            "charge_on": work.get("chargeON"),
            "morphological": work.get("morphological") or identity.get("morphological"),
            "can_battery_test": work.get("canBatteryTest"),
            "warning_count": warning_count,
            "fault_type": work.get("faultType"),
            "input_rating_voltage": parse_number(identity.get("inputRatingVoltage")),
            "output_rating_voltage": parse_number(
                identity.get("outputRatingVoltage") or rating.get("outputRatingVoltage")
            ),
            "output_rating_frequency": parse_number(rating.get("outputRatingFrequency")),
            "rated_battery_voltage": parse_number(rating.get("batteryVoltage")),
            "firmware_version": identity.get("fwVersion"),
            "product_sn": identity.get("productSN"),
            "io_phase": identity.get("ioPhase"),
            "device_shutdown_time": device_shutdown_seconds(shutdown_local)
            if shutdown_local
            else None,
            "low_battery_threshold": low_battery_threshold_percent(shutdown_local)
            if shutdown_local
            else None,
            "turn_on_ups": shutdown_local.get("turnOnUPS") if shutdown_local else None,
            "turn_on_ups_delay": parse_number(shutdown_local.get("turnOnUPSdelay"))
            if shutdown_local
            else None,
            "before_alert_time": parse_number(shutdown_local.get("beforeAlertTime"))
            if shutdown_local
            else None,
            "alert_interval_time": parse_number(shutdown_local.get("alertIntervalTime"))
            if shutdown_local
            else None,
            "over_temperature_shutdown": shutdown_local.get("overTemperatureShutdown")
            if shutdown_local
            else None,
            "over_temperature_value": parse_number(
                shutdown_local.get("overTemperatureValue")
            )
            if shutdown_local
            else None,
            "buy_ups_pn": buy.get("upspn"),
        }

        rec = recommendation(data, options_with_defaults(self.entry.options))
        data["recommended_shutdown_time"] = rec.shutdown_time
        data["battery_reserve"] = rec.battery_reserve
        data["recommendation_problem"] = rec.problem
        await self._async_keep_shutdown_settings_current(data)
        return data

    async def _async_keep_shutdown_settings_current(self, data: dict[str, Any]) -> None:
        """Write recommended shutdown settings when auto-apply is on and values differ."""
        options = options_with_defaults(self.entry.options)
        if not options[CONF_AUTO_APPLY_SHUTDOWN_SETTINGS]:
            return
        if data.get("recommendation_problem") is not None:
            self._problems.report("calculation", str(data["recommendation_problem"]))
            return
        self._problems.clear("calculation")
        recommended = data.get("recommended_shutdown_time")
        if recommended is None:
            return
        local = data.get("raw_shutdown_local")
        if not isinstance(local, dict) or not local:
            self._problems.report(
                "shutdown_settings",
                "ViewPower returned no local shutdown settings",
            )
            return
        self._problems.clear("shutdown_settings")
        current = data.get("device_shutdown_time")
        want_off = bool(options[CONF_TURN_OFF_UPS])
        have_off = bool(local.get("batModeShutdownUps"))
        if current == recommended and have_off == want_off:
            self._write_backoff.reset()
            self._problems.clear("write")
            return
        if not self._write_backoff.ready():
            return
        try:
            payload_local = {**local, "batModeShutdownUps": want_off}
            fields = with_bat_mode_shutdown_seconds(payload_local, int(recommended))
            await self.client.async_update_local_shutdown(fields)
        except ViewPowerError as err:
            delay = self._write_backoff.record_failure()
            self._problems.report(
                "write",
                f"ViewPower did not take the shutdown settings ({err}); "
                f"retrying in {delay} s",
            )
            return
        self._write_backoff.reset()
        self._problems.clear("write")
        _LOGGER.info(
            "ViewPower shutdown settings updated: shutdown time %s s, switch off UPS %s",
            recommended,
            want_off,
        )

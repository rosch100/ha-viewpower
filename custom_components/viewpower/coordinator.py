"""Poll ViewPower monitor, UPS info and shutdown settings."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .client import ViewPowerAuthError, ViewPowerClient, ViewPowerError
from .const import (
    CONF_AUTO_APPLY_SHUTDOWN_SETTINGS,
    CONF_ENABLE_SCHEDULED_SELFTEST,
    CONF_SELFTEST_INTERVAL_DAYS,
    CONF_TURN_OFF_UPS,
    DOMAIN,
    REALTIME_BATTERY_TEST_START,
    SCAN_INTERVAL,
    SELFTEST_RETRY_SECONDS,
    options_with_defaults,
)
from .device_info import device_info_for_data
from .os_shutdown_measure import (
    async_complete_guided_if_pending,
    async_load_measurement_state,
    async_mark_guided_pending,
    async_progress_ping_measurement,
    async_start_ping_measurement,
    async_try_record_from_host_logs,
    ensure_guided_measurement_available,
    measurement_sensor_values,
    os_shutdown_store,
)
from .os_shutdown_measurement import empty_measurement_state
from .selftest import (
    can_run_battery_test,
    empty_selftest_state,
    on_mains,
    selftest_due,
    selftest_store,
)
from .shutdown_calibration import ProblemLog, RetryBackoff
from .shutdown_recommendation import recommendation
from .shutdown_settings import (
    device_shutdown_seconds,
    low_battery_threshold_percent,
    with_bat_mode_shutdown_seconds,
)
from .values import (
    device_label_from_tree,
    minutes_to_seconds,
    parse_bool,
    parse_load_percent,
    parse_number,
    text_or_none,
)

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
        self._selftest_store = selftest_store(hass, entry.entry_id)
        self._selftest_state: dict[str, Any] | None = None
        self._os_shutdown_store = os_shutdown_store(hass, entry.entry_id)
        self._os_shutdown_state: dict[str, Any] | None = None
        self._os_shutdown_logs_checked = False
        # One self test at a time: the scheduled test and the service share this lock.
        self._selftest_lock = asyncio.Lock()
        # One measurement update at a time: poll and start share this lock.
        self._os_shutdown_lock = asyncio.Lock()
        self._next_selftest = 0.0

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

        port_name = str(monitor.get("portName") or "")
        ups_info: dict[str, Any] = {}
        shutdown_local: dict[str, Any] = {}
        shutdown_remote: dict[str, Any] = {}
        device_tree: list[Any] = []
        if port_name:
            try:
                ups_info = await self.client.async_get_ups_info(port_name)
            except ViewPowerAuthError as err:
                raise ConfigEntryAuthFailed from err
            except ViewPowerError as err:
                _LOGGER.debug("ViewPower ups info failed: %s", err)
        try:
            device_tree = await self.client.async_get_device_tree()
        except ViewPowerAuthError as err:
            raise ConfigEntryAuthFailed from err
        except ViewPowerError as err:
            _LOGGER.debug("ViewPower device tree failed: %s", err)
        try:
            shutdown_local = await self.client.async_get_shutdown_local()
        except ViewPowerAuthError as err:
            raise ConfigEntryAuthFailed from err
        except ViewPowerError as err:
            _LOGGER.debug("ViewPower local shutdown failed: %s", err)
        try:
            shutdown_remote = await self.client.async_get_shutdown_remote()
        except ViewPowerAuthError as err:
            raise ConfigEntryAuthFailed from err
        except ViewPowerError as err:
            _LOGGER.debug("ViewPower remote shutdown failed: %s", err)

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
        morphological = text_or_none(work.get("morphological")) or text_or_none(
            identity.get("morphological")
        )
        ups_type = text_or_none(work.get("upsType"))
        protocol_type = text_or_none(monitor.get("protocolType")) or text_or_none(
            ups_info.get("protocolType")
        )

        data: dict[str, Any] = {
            "raw_monitor": monitor,
            "raw_ups_info": ups_info,
            "raw_device_tree": device_tree,
            "raw_shutdown_local": shutdown_local,
            "raw_shutdown_remote": shutdown_remote,
            "port_name": port_name or None,
            "device_label": device_label_from_tree(device_tree, port_name),
            "protocol_type": protocol_type,
            "ups_type": ups_type,
            "version": text_or_none(monitor.get("version")),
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
            "bypass_active": parse_bool(work.get("bypassActive")),
            "buzzer_ctrl": parse_bool(work.get("buzzerCtrl")),
            "charge_on": parse_bool(work.get("chargeON")),
            "morphological": morphological,
            "can_battery_test": work.get("canBatteryTest"),
            "warning_count": warning_count,
            "fault_type": text_or_none(work.get("faultType")),
            "input_rating_voltage": parse_number(identity.get("inputRatingVoltage")),
            "output_rating_voltage": parse_number(
                identity.get("outputRatingVoltage") or rating.get("outputRatingVoltage")
            ),
            "output_rating_frequency": parse_number(
                rating.get("outputRatingFrequency")
            ),
            "rated_battery_voltage": parse_number(rating.get("batteryVoltage")),
            "rated_capacity": text_or_none(rating.get("ratedCapacity")),
            "firmware_version": text_or_none(identity.get("fwVersion")),
            "product_sn": text_or_none(identity.get("productSN")),
            "io_phase": text_or_none(identity.get("ioPhase"))
            or text_or_none(work.get("ioPhase")),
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
            "buy_ups_pn": text_or_none(buy.get("upspn")),
        }

        try:
            measurement = await self._async_refresh_os_shutdown_measurement()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("OS shutdown measurement refresh failed: %s", err)
            measurement = self._os_shutdown_state or empty_measurement_state()
        data.update(measurement_sensor_values(measurement))

        rec = recommendation(data, options_with_defaults(self.entry.options))
        data["recommended_shutdown_time"] = rec.shutdown_time
        data["battery_reserve"] = rec.battery_reserve
        data["recommendation_problem"] = rec.problem
        await self._async_keep_shutdown_settings_current(data)
        await self._async_scheduled_selftest(data)
        data["selftest"] = await self._async_load_selftest_state()
        self._async_update_device_registry(data)
        return data

    async def _async_load_selftest_state(self) -> dict[str, Any]:
        """Load the self-test record; a new entry starts its first interval now.

        The first scheduled test therefore runs one interval after setup, never
        directly after installation. Missing due_from on a legacy empty store is
        filled once so scheduling has an anchor.
        """
        if self._selftest_state is None:
            stored = await self._selftest_store.async_load()
            if not isinstance(stored, dict):
                stored = empty_selftest_state()
                stored["due_from"] = dt_util.utcnow().isoformat()
                await self._selftest_store.async_save(stored)
            elif stored.get("due_from") is None and stored.get("last_test") is None:
                stored = {**stored, "due_from": dt_util.utcnow().isoformat()}
                await self._selftest_store.async_save(stored)
            self._selftest_state = stored
        return self._selftest_state

    async def async_record_selftest_started(self) -> None:
        """Record last_test after a successful realtime battery-test start."""
        state = await self._async_load_selftest_state()
        state["last_test"] = dt_util.utcnow().isoformat()
        self._selftest_state = state
        await self._selftest_store.async_save(state)
        _LOGGER.info(
            "ViewPower battery self-test start recorded at %s", state["last_test"]
        )

    async def async_run_selftest(self) -> None:
        """Start the battery self-test now (service/button) and record last_test.

        Raises ViewPowerError when the realtime start fails.
        """
        async with self._selftest_lock:
            await self._async_run_selftest_locked(self.data or {})

    async def _async_run_selftest_locked(self, data: dict[str, Any]) -> None:
        """Start the battery test via realtime control and record the schedule."""
        port = str(data.get("port_name") or "")
        await self.client.async_realtime_ctrl(port, REALTIME_BATTERY_TEST_START)
        await self.async_record_selftest_started()

    async def _async_scheduled_selftest(self, data: dict[str, Any]) -> None:
        """Run the self-test when the interval has passed, with mains power present.

        A failed start/connection is tried again after SELFTEST_RETRY_SECONDS.
        Scheduled runs are opt-in (enable_scheduled_selftest); manual service/button
        still call async_run_selftest directly.

        ViewPower has no completion payload: a successful realtime start is treated
        as schedule completion (last_test is set).
        """
        options = options_with_defaults(self.entry.options)
        if not options[CONF_ENABLE_SCHEDULED_SELFTEST]:
            return
        state = await self._async_load_selftest_state()
        interval = timedelta(days=options[CONF_SELFTEST_INTERVAL_DAYS])
        if not selftest_due(state, interval):
            return
        if time.monotonic() < self._next_selftest:
            return
        if not on_mains(data):
            _LOGGER.debug("ViewPower battery self test postponed: no mains power")
            return
        if not can_run_battery_test(data):
            _LOGGER.debug(
                "ViewPower battery self test postponed: canBatteryTest is not available"
            )
            return
        async with self._selftest_lock:
            # A service call may have run the test while this poll waited for the lock.
            state = await self._async_load_selftest_state()
            if not selftest_due(state, interval):
                return
            try:
                await self._async_run_selftest_locked(data)
            except ViewPowerError as err:
                self._next_selftest = time.monotonic() + SELFTEST_RETRY_SECONDS
                self._problems.report(
                    "selftest",
                    f"ViewPower battery self test failed ({err}); "
                    f"retrying in {SELFTEST_RETRY_SECONDS // 60} minutes",
                )
            else:
                self._problems.clear("selftest")

    @callback
    def _async_update_device_registry(self, data: dict[str, Any]) -> None:
        """Push identity fields into the device registry on each poll."""
        device_registry = dr.async_get(self.hass)
        device_registry.async_get_or_create_from_info(
            config_entry_id=self.entry.entry_id,
            device_info=device_info_for_data(self.entry, data),
        )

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
            fresh = await self.client.async_get_shutdown_local()
            if not fresh:
                self._problems.report(
                    "shutdown_settings",
                    "ViewPower returned no local shutdown settings",
                )
                return
            payload_local = {**fresh, "batModeShutdownUps": want_off}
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

    async def _async_load_os_shutdown_state(self) -> dict[str, Any]:
        if self._os_shutdown_state is None:
            self._os_shutdown_state = await async_load_measurement_state(
                self._os_shutdown_store
            )
        return self._os_shutdown_state

    async def _async_refresh_os_shutdown_measurement(self) -> dict[str, Any]:
        """Load measurement; on HassOS try host logs once or when a guided run is pending."""
        async with self._os_shutdown_lock:
            state = await self._async_load_os_shutdown_state()
            if state.get("pending") and state.get("ping_target"):
                state = await async_progress_ping_measurement(
                    self._os_shutdown_store, state
                )
                self._os_shutdown_state = state
                return state
            state = await async_complete_guided_if_pending(
                self.hass,
                self._os_shutdown_store,
                state,
                source="custom.viewpower",
            )
            self._os_shutdown_state = state
            if state.get("seconds") is not None and not state.get("pending"):
                return state
            if self._os_shutdown_logs_checked and not state.get("pending"):
                return state
            updated = await async_try_record_from_host_logs(
                self.hass,
                self._os_shutdown_store,
                state,
                source="custom.viewpower",
            )
            self._os_shutdown_logs_checked = True
            self._os_shutdown_state = updated
            return updated

    async def async_start_os_shutdown_measurement(
        self, *, ping_target: str | None = None
    ) -> None:
        """Start a guided measurement or arm a ping observer (progressed on polls)."""
        async with self._os_shutdown_lock:
            state = await self._async_load_os_shutdown_state()
            if ping_target:
                self._os_shutdown_state = await async_start_ping_measurement(
                    self._os_shutdown_store, state, ping_target
                )
                return
            ensure_guided_measurement_available(self.hass)
            self._os_shutdown_state = await async_mark_guided_pending(
                self._os_shutdown_store, state
            )
            self._os_shutdown_logs_checked = False

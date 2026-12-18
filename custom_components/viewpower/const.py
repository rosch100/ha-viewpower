"""Constants for the ViewPower integration."""

from datetime import timedelta
from typing import Any

DOMAIN = "viewpower"
DEFAULT_PORT = 15178
DEFAULT_PATH = "/ViewPower"
# Factory defaults from the ViewPower / ViewPowerHTML manual.
DEFAULT_USERNAME = "Administrator"
DEFAULT_PASSWORD = "administrator"
SCAN_INTERVAL = timedelta(seconds=60)
LOGIN_TYPE_LOCAL = "local"
SECONDS_PER_MINUTE = 60

CONF_PATH = "path"
CONF_SAFETY_MARGIN = "safety_margin_seconds"
CONF_ASSUMED_OS_SHUTDOWN = "assumed_os_shutdown_seconds"
CONF_TURN_OFF_UPS = "turn_off_ups_after_os_shutdown"
CONF_AUTO_APPLY_SHUTDOWN_SETTINGS = "auto_apply_shutdown_settings"
CONF_SELFTEST_INTERVAL_DAYS = "selftest_interval_days"
CONF_ENABLE_SCHEDULED_SELFTEST = "enable_scheduled_selftest"
CONF_PING_TARGET = "os_shutdown_ping_target"

DEFAULT_SAFETY_MARGIN = 180
DEFAULT_ASSUMED_OS_SHUTDOWN = 180
OS_SHUTDOWN_MEASURED = "measured"
DEFAULT_TURN_OFF_UPS = True
DEFAULT_AUTO_APPLY_SHUTDOWN_SETTINGS = False
# The battery self test runs this often (days); the user can change it in the options.
DEFAULT_SELFTEST_INTERVAL_DAYS = 30
MIN_SELFTEST_INTERVAL_DAYS = 1
MAX_SELFTEST_INTERVAL_DAYS = 365
# Scheduled battery self tests are opt-in; manual service/button stay available.
DEFAULT_ENABLE_SCHEDULED_SELFTEST = False
DEFAULT_PING_TARGET = ""

DEFAULT_OPTIONS: dict[str, Any] = {
    CONF_SAFETY_MARGIN: DEFAULT_SAFETY_MARGIN,
    CONF_ASSUMED_OS_SHUTDOWN: DEFAULT_ASSUMED_OS_SHUTDOWN,
    CONF_TURN_OFF_UPS: DEFAULT_TURN_OFF_UPS,
    CONF_AUTO_APPLY_SHUTDOWN_SETTINGS: DEFAULT_AUTO_APPLY_SHUTDOWN_SETTINGS,
    CONF_SELFTEST_INTERVAL_DAYS: DEFAULT_SELFTEST_INTERVAL_DAYS,
    CONF_ENABLE_SCHEDULED_SELFTEST: DEFAULT_ENABLE_SCHEDULED_SELFTEST,
    CONF_PING_TARGET: DEFAULT_PING_TARGET,
}

# A failed scheduled self test is tried again after this long (seconds).
SELFTEST_RETRY_SECONDS = 3600

SERVICE_APPLY_RECOMMENDED = "apply_recommended_shutdown_settings"
SERVICE_START_BATTERY_TEST = "start_battery_test"
SERVICE_STOP_BATTERY_TEST = "stop_battery_test"
SERVICE_START_OS_SHUTDOWN_MEASUREMENT = "start_os_shutdown_measurement"
SERVICE_REPORT_TESTED_DEVICE = "report_tested_device"

# realTimeCtrl type values used by ViewPowerHTML (PMV UI).
REALTIME_BUZZER_ON = "buzzerON"
REALTIME_BUZZER_OFF = "buzzerOFF"
REALTIME_BATTERY_TEST_START = "secondsTestStart"
REALTIME_BATTERY_TEST_CANCEL = "secondsTestCancel"


def options_with_defaults(options: dict[str, Any] | None) -> dict[str, Any]:
    """Merge entry options with defaults."""
    return {**DEFAULT_OPTIONS, **(options or {})}

# ViewPower for Home Assistant

Sensors and controls for UPS devices managed by **ViewPower** / **ViewPowerHTML** (HTTP on port 15178).

Setup requires **username** and **password**. Factory defaults (ViewPower manual): user `Administrator`, password `administrator`. The client logs in like the ViewPower web UI, keeps a session cookie, and re-authenticates on `nologin`.

> German: [README.de.md](README.de.md)

## Requirements

- Home Assistant 2026.12.0 or newer
- ViewPowerHTML with a connected UPS (`isInitialized` → `SYSTEM_INITIALIZED`)
- Network access to `http://{host}:15178/ViewPower`

## Configuration

| Field | Default |
|---|---|
| Host | Hostname, IP, or ViewPower URL (scheme/path stripped) |
| Port | `15178` |
| URL path | `/ViewPower` |
| Username | `Administrator` |
| Password | `administrator` |

### Options

| Option | Default | Purpose |
|---|---|---|
| Assumed operating-system shutdown | 3 min | Base duration for the recommendation; choose **From measurement** to use a measured value |
| Safety margin | 3 min | Added to the assumed OS shutdown duration |
| Turn off UPS after OS shutdown | on | Maps to `batModeShutdownUps` |
| Auto-apply shutdown settings | off | Write recommendation on each poll when values differ |
| Run scheduled battery self tests | off | Opt-in: run the battery self-test automatically on the interval below (mains + `canBatteryTest`) |
| Battery self test interval (days) | 30 | Used only when scheduled self tests are enabled (1–365) |
| Ping target for OS shutdown measurement | (empty) | Optional host for the ping observer; leave empty on Home Assistant OS for guided Supervisor host-log measurement. Required without Supervisor |

## Supported vs. not available

**Supported (entities / services):** monitor voltages/load/battery/runtime, bypass, buzzer switch, charge/over-temp flags, warning count, UPS info ratings, shutdown time and low-battery threshold (read + write), safety-margin number, assumed OS shutdown select (fixed durations or measured), measured OS shutdown time sensor, recommended shutdown time / battery reserve, battery test start/stop (scheduled opt-in), apply recommended shutdown settings, start OS shutdown measurement (guided timestamped HassOS host logs, or ping without Supervisor), report tested device, diagnostics download.

**Not available (no ViewPower Struts API):** command-file test, runtime estimation, energy/CO₂, connected equipment, scheduled shutdowns.

## Platforms

`sensor`, `binary_sensor`, `switch`, `number`, `select`, `button` — plus domain services and an options flow.

## Actions

All actions take the config entry (`entry_id`). Call them under **Developer tools → Actions** or from automations. Only administrators can call these services. Matching buttons on the device are available to anyone who may control the ViewPower entities.

| Action | Effect |
|---|---|
| `viewpower.apply_recommended_shutdown_settings` | Writes the calculated shutdown time and “Switch off the UPS after the OS shutdown”. Writes nothing when the recommendation reports a problem (for example measured selected but no measurement yet). |
| `viewpower.start_os_shutdown_measurement` | On Home Assistant OS, starts a guided measurement from timestamped previous-boot host logs. Without Supervisor, set a ping target; the ping runs until the target is unreachable. Button: **Start OS shutdown measurement**. |
| `viewpower.start_battery_test` / `viewpower.stop_battery_test` | Start or cancel the UPS battery self-test. Scheduled runs are opt-in (see Options). |
| `viewpower.report_tested_device` | Creates a notification with a prefilled GitHub issue form for the supported-devices list. Nothing is uploaded automatically. Button: **Report tested device**. |

## Installation

1. In HACS, search for **ViewPower** and install it from the default catalog.
2. Restart Home Assistant.
3. Add the integration under **Settings → Devices & services → Add integration** and choose **ViewPower**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=viewpower)

If the integration is not listed yet (or you prefer a pin to this repo), add this repository as a custom repository in HACS (category: Integration), then install **ViewPower** and restart.

## Supported devices

<!-- supported-devices:start -->
UPS devices managed by **ViewPower**.

| Manufacturer | Model | Agent version | UPS firmware | Hardware | Result | Notes |
|---|---|---|---|---|---|---|

Please report other working models with the **Tested device** issue template. New reports are merged into this list automatically.
<!-- supported-devices:end -->

## Data updates

The coordinator polls ViewPower every **60 seconds** (monitor, UPS info, and shutdown settings). Entities update from that poll. Writes (options, numbers, buttons, services) go to the UPS immediately and then trigger a refresh.

## Use cases

- Watch UPS status, load and battery on a dashboard.
- Notify when the UPS goes to battery or charge runs low.
- Measure how long Home Assistant needs to shut down and use that value for the recommended shutdown time.
- Apply recommended shutdown settings once, or enable auto-apply after review.
- Report a working UPS model to the supported-devices list without leaving Home Assistant.

## Automation examples

Notify when the UPS is on battery (status text is not `Normal` / online-like — adjust to your entity):

```yaml
alias: "ViewPower: on battery"
triggers:
  - trigger: state
    entity_id: sensor.viewpower_ups_status
    not_to:
      - unavailable
      - unknown
actions:
  - action: notify.send_message
    target:
      entity_id: notify.my_device
    data:
      message: "UPS status: {{ states('sensor.viewpower_ups_status') }}"
```

Notify when battery charge is low:

```yaml
alias: "ViewPower: battery low"
triggers:
  - trigger: numeric_state
    entity_id: sensor.viewpower_battery_charge
    below: 25
actions:
  - action: notify.send_message
    target:
      entity_id: notify.my_device
    data:
      message: "UPS battery charge is below 25 percent."
```

Replace `notify.my_device` and the entity IDs with your own under **Settings → Devices & services → ViewPower → Entities**.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Login failed / re-authentication | Password changed in ViewPower. Use the re-authentication dialog or **Reconfigure**. |
| Cannot connect / not initialized | Check host, port `15178`, path `/ViewPower`. Open the URL in a browser from the Home Assistant host. ViewPower must report `SYSTEM_INITIALIZED`. |
| Measured OS shutdown stays empty | On Home Assistant OS run **Start OS shutdown measurement** and complete a guided reboot. Without Supervisor set a ping target first. Then select **From measurement**. |
| Auto-apply does nothing | Off by default. Enable the option/switch, or call `apply_recommended_shutdown_settings`. Nothing is written while the recommendation reports a problem. |
| Diagnostic sensors missing | Many are disabled by default — enable them under the entity settings. |

Download diagnostics via **Settings → Devices & services → ViewPower → Download diagnostics** (credentials redacted).

## Removal

1. Open **Settings → Devices & services**, select **ViewPower**.
2. Open the three-dot menu of the entry and select **Delete**.

Home Assistant removes the device and its entities. The ViewPower software and UPS are not changed.

## License

Apache License 2.0, see [LICENSE](LICENSE).

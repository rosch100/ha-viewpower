# ViewPower for Home Assistant

Sensors and controls for UPS devices managed by **ViewPower** / **ViewPowerHTML** (HTTP on port 15178).

Setup requires **username** and **password**. Factory defaults (ViewPower manual): user `Administrator`, password `administrator`. The client logs in like the ViewPower web UI, keeps a session cookie, and re-authenticates on `nologin`.

> German: [README.de.md](README.de.md)

## Requirements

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
| Assumed operating-system shutdown | 3 min | Base duration for the recommendation |
| Safety margin | 3 min | Added to the assumed OS shutdown duration |
| Turn off UPS after OS shutdown | on | Maps to `batModeShutdownUps` |
| Auto-apply shutdown settings | off | Write recommendation on each poll when values differ |

## Supported vs. not available

**Supported (entities / services):** monitor voltages/load/battery/runtime, bypass, buzzer switch, charge/over-temp flags, warning count, UPS info ratings, shutdown time and low-battery threshold (read + write), safety-margin number, recommended shutdown time / battery reserve, battery test start/stop, apply recommended shutdown settings, diagnostics download.

**Not available (no ViewPower Struts API):** command-file test, runtime estimation, energy/CO₂, connected equipment, scheduled shutdowns, OS-shutdown ping measurement.

## Platforms

`sensor`, `binary_sensor`, `switch`, `number`, `button` — plus domain services and an options flow.

## Installation

1. In HACS, search for **ViewPower** and install it from the default catalog.
2. Restart Home Assistant.
3. Add the integration under **Settings → Devices & services → Add integration** and choose **ViewPower**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=viewpower)

If the integration is not listed yet (or you prefer a pin to this repo), add this repository as a custom repository in HACS (category: Integration), then install **ViewPower** and restart.

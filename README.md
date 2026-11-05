<p align="center">
  <img src="icon.png" alt="Speedbox" width="128">
</p>

# Speedbox for Home Assistant

[![CI](https://github.com/pschmitt/homeassistant-speedbox/actions/workflows/ci.yaml/badge.svg)](https://github.com/pschmitt/homeassistant-speedbox/actions/workflows/ci.yaml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)

Monitor and control a Speedbox 4G/LTE modem-router locally: monthly data usage, signal,
connection state, the status LEDs and a reboot button. No cloud, no YAML, no shell scripts.

Works with Speedbox-style devices that expose the common `goform_get_cmd_process` /
`goform_set_cmd_process` admin API (the firmware family shared by several rebranded LTE CPEs).

## What you get

One device per router, set up from the UI.

| Entity | Type | Notes |
| --- | --- | --- |
| LTE data consumption | Sensor | Monthly TX + RX, shown in GiB. Resets with the carrier's billing cycle |
| LEDs | Light | Front-panel status LEDs, on/off |
| Reboot | Button | Restarts the router |
| Admin interface | Binary sensor | Whether the last poll reached the device. Stays available during an outage |
| Internet | Binary sensor | Mobile data connection is up |
| Signal strength | Sensor | Signal bars |
| Network type | Sensor | For example `LTE` |
| Network provider | Sensor | Disabled by default |
| Connected clients | Sensor | Disabled by default |
| Download / upload speed | Sensor | Live throughput, disabled by default |
| Battery, Charging | Sensor, binary sensor | Only created when the device reports a battery |

English and German translations. Diagnostics download with the password and host redacted.

## Installation

### Home Assistant 2026.11 and newer

[![Open this integration in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=pschmitt&repository=homeassistant-speedbox&category=integration)

Click the badge to add the repository, then install the integration. Restart
Home Assistant and add it from **Settings → Devices & services**.

### HACS (older installations)

For Home Assistant versions before 2026.11, use HACS → ⋮ →
**Custom repositories** and add
`https://github.com/pschmitt/homeassistant-speedbox` as an **Integration**.

1. Install **Speedbox** and restart Home Assistant.
2. Go to **Settings → Devices & services → Add integration → Speedbox**.

### Manual

Copy `custom_components/speedbox` into your `config/custom_components/` directory and restart.

Requires Home Assistant 2026.9.0 or newer.

## Configuration

| Field | Description |
| --- | --- |
| Host | Hostname or IP of the admin interface, for example `speedbox.lan` or `192.168.0.1` |
| Admin password | The password you use for the device's web interface |

Credentials are checked against the device before the entry is created. If the password changes,
Home Assistant asks for the new one (re-authentication). Use **Reconfigure** on the integration
to change the host or password without removing it.

**Device not online yet?** If the device can't be reached, the form offers **Save anyway
(device is offline)**. The entry is created without checking the password and keeps retrying
until the device answers. A wrong password is still caught then, and Home Assistant asks for
the right one.

### Options

| Option | Default | Description |
| --- | --- | --- |
| Polling interval | 60 s | Between 15 s and 3600 s |

## One session at a time

The router allows **a single admin session**. The integration keeps one session open and only
logs in again if the device dropped it, which happens when you sign in to the web interface
yourself. Expect that to log the integration out, and the next poll to log you out in return.
If that is annoying, raise the polling interval.

## Migrating from `speedbox.sh`

This integration replaces the old `command_line` / `shell_command` / template-light YAML and the
`speedbox.sh` script. With the config entry named **Speedbox**, the entity IDs line up with the
legacy ones, so dashboards keep working:

| Legacy | New |
| --- | --- |
| `sensor.speedbox_lte_data_consumption` | `sensor.speedbox_lte_data_consumption` |
| `binary_sensor.speedbox_admin_interface` | `binary_sensor.speedbox_admin_interface` |
| `light.speedbox_leds` | `light.speedbox_leds` |
| `shell_command.speedbox_reboot` | `button.press` on `button.speedbox_reboot` |

Remove the old YAML first and delete any leftover orphaned entities of the same name in
**Settings → Devices & services → Entities**, otherwise the new ones get a `_2` suffix.

## How it works

```mermaid
sequenceDiagram
    participant HA as Home Assistant
    participant D as Speedbox
    HA->>D: GET cmd=LD (login nonce)
    HA->>D: POST LOGIN (SHA256(SHA256(password) + nonce))
    D-->>HA: Set-Cookie zwsd
    loop every polling interval
        HA->>D: GET fields (cookie)
        D-->>HA: JSON
    end
    HA->>D: GET RD, wa_inner_version, cr_version
    HA->>D: POST LED_STATUS_SET / REBOOT_DEVICE (AD token)
```

The protocol was reverse-engineered from the device's own `service.js`. Login sends an
uppercase-hex SHA256 double-hash. State-changing commands need an `AD` token, the MD5 of
`MD5(wa_inner_version + cr_version) + RD`. The session cookie is read from `Set-Cookie` and
sent back verbatim, because Home Assistant's shared HTTP session discards cookies.

## Development

```sh
just          # format, lint, type-check and test
just test     # tests only
```

Tests run against a fake device (`tests/fake_device.py`) that implements the real protocol over
HTTP, so hashing, cookies, session expiry and command authorization are exercised end to end.
The password hashing is pinned to test vectors produced by the device's original JavaScript.

CI runs Ruff, Pyright, pytest, hassfest and the HACS validation.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).

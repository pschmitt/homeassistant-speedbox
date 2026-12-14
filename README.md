<p align="center">
  <img src="icon.png" width="128" alt="Speedbox integration icon">
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=pschmitt&amp;repository=homeassistant-speedbox&amp;category=integration"><img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open this integration in Home Assistant Marketplace"></a>
  <a href="https://github.com/pschmitt/homeassistant-speedbox/actions/workflows/ci.yaml"><img src="https://github.com/pschmitt/homeassistant-speedbox/actions/workflows/ci.yaml/badge.svg" alt="CI status"></a>
  <a href="https://build.brkn.lol/badge/homeassistant-speedbox"><img src="https://build.brkn.lol/badge/homeassistant-speedbox.svg" alt="circus"></a>
</p>

<h1 align="center">Speedbox for Home Assistant</h1>

<p align="center">Monitor monthly LTE data usage and control a Speedbox modem-router over its local admin API.</p>

The integration works with Speedbox-style devices exposing the `goform` admin
API; no cloud account or YAML configuration is required.

## Features

- **Network monitoring:** Show monthly data usage, connectivity, signal and optional client, throughput and battery sensors. See [Speedbox setup](docs/setup.md).
- **Device controls:** Switch status LEDs and reboot the router from Home Assistant.
- **UI configuration:** Reconfigure the host and password, with an option to save an offline router for later retry.
- **Local protocol:** Reuse a single admin session instead of logging in on every poll. See [Local protocol](docs/protocol.md).

## Install

Use the Marketplace badge above on Home Assistant 2026.11 or later to add this
repository as a custom integration. On older versions (2026.9 or later), add
it as a HACS custom repository of type **Integration**. Install and restart
Home Assistant. The badge does not imply a public catalog listing. For manual
installation, copy `custom_components/speedbox/` into Home Assistant's
`custom_components/` directory and restart.

## Quick start

1. Add **Speedbox** under **Settings → Devices & services → Add integration**.
2. Enter the router's hostname and admin password.
3. Inspect the data-usage sensor, network status and device controls.

## Documentation

| Topic | Description |
|-------|-------------|
| [Speedbox setup](docs/setup.md) | Sensors, credentials, polling and single-session behavior |
| [Migrating from speedbox.sh](docs/migration.md) | Entity mapping from the earlier YAML setup |
| [Local protocol](docs/protocol.md) | goform authentication and command transport |

## Nix

The flake packages the integration for NixOS. Add it to
`services.home-assistant.customComponents`:

```nix
{
  inputs.speedbox.url = "github:pschmitt/homeassistant-speedbox";

  # in a NixOS module
  services.home-assistant.customComponents = [
    inputs.speedbox.packages.${pkgs.stdenv.hostPlatform.system}.speedbox
  ];
}
```

Or apply `inputs.speedbox.overlays.default` and use
`pkgs.home-assistant-custom-components.speedbox`.

## License

[GPL-3.0-or-later](LICENSE).

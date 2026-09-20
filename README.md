# homeassistant-speedbox

Home Assistant integration for Speedbox-style 4G/LTE modem-routers that
expose the common `goform_get_cmd_process` / `goform_set_cmd_process` admin
API (the same firmware family used by several rebranded LTE CPE devices).

Provides, per configured device:

- `binary_sensor` — admin interface reachable (reflects the last poll's
  success/failure)
- `sensor` — monthly LTE data consumption (GiB, resets on the carrier's
  billing cycle)
- `light` — front-panel status LEDs, on/off
- `button` — reboot

## Authentication

Login exchanges an uppercase-hex SHA256 double-hash (`SHA256(SHA256(password)
+ login_nonce)`) for a `zwsd` session cookie. State-changing actions (LED
toggle, reboot) additionally require an `AD` authorization value derived from
two MD5 hashes of device-reported nonces (`RD`, `wa_inner_version`,
`cr_version`). See `client.py` for the exact derivation, reverse-engineered
from the device's own `service.js`.

Every poll cycle logs in fresh rather than trying to reuse a session across
requests, since the device only tracks one active session anyway -- this
trades one redundant login round-trip per poll for not having to detect
session expiry.

# Speedbox integration

- Local-polling integration for Speedbox 4G/LTE modem-routers (goform API). No cloud.
- The device allows **one** admin session. Keep a single long-lived session in
  `SpeedboxClient`; never log in on every poll, and serialise all traffic.
- The shared Home Assistant `aiohttp` session discards cookies. The `zwsd` cookie is
  read from `Set-Cookie` and sent back verbatim (quotes included); do not rely on a jar.
- Keep the admin password out of logs, diagnostics and test fixtures.
- Use native HA config, reauth, reconfigure and options flows. Entities use
  `translation_key`; add every new string to `strings.json`, `translations/en.json`
  and `translations/de.json`.
- Tests run against a fake device (`tests/fake_device.py`) over real HTTP. Extend it
  when adding endpoints rather than mocking client methods.
- Test gotchas: scheduled coordinator refreshes run as background tasks, so use
  `freezer.tick(...)`, `async_fire_time_changed(hass)` and
  `await hass.async_block_till_done(wait_background_tasks=True)`; tests that open
  sockets need the `socket_enabled` fixture.
- Home Assistant 2026.9+ uses `probatio` (voluptuous-compatible) for schemas; import
  it as `vol` in flows.
- Run `just` (format, lint, typecheck, test) before committing. Use the repository's
  configured remote build target for expensive builds instead of the local agent host.
- Version releases with integers (`manifest.json` and `pyproject.toml`).
- Make focused commits on main; do not open pull requests unless requested.

## CI

- CI runs `uv sync --locked`, Ruff formatting and lint checks, Pyright, pytest, and Hassfest.
- Before changing CI, check [pschmitt/ci-workflows](https://github.com/pschmitt/ci-workflows) for reusable components and preserve these checks.

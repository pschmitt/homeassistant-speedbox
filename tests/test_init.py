"""Tests for setup, unload, availability and diagnostics."""

from __future__ import annotations

from datetime import timedelta
from typing import Any, cast

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.speedbox.const import DEFAULT_SCAN_INTERVAL, DOMAIN

from . import get_state
from .fake_device import PASSWORD, FakeSpeedbox


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _poll(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Advance past one polling interval and let the coordinator refresh."""
    freezer.tick(timedelta(seconds=DEFAULT_SCAN_INTERVAL + 1))
    async_fire_time_changed(hass)
    # The scheduled refresh runs as a background task.
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_setup_and_unload(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_entry)
    assert mock_entry.state is ConfigEntryState.LOADED

    await hass.config_entries.async_unload(mock_entry.entry_id)
    assert mock_entry.state is ConfigEntryState.NOT_LOADED


async def test_device_is_registered(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_entry)

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, mock_entry.entry_id), mock_entry.entry_id
    )
    assert device is not None
    assert device.manufacturer == "Speedbox"
    assert device.configuration_url == f"http://{mock_entry.data['host']}"


async def test_legacy_entity_ids_are_preserved(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    """Dashboards written for the old YAML setup keep working."""
    await _setup(hass, mock_entry)

    for entity_id in (
        "sensor.speedbox_lte_data_consumption",
        "binary_sensor.speedbox_admin_interface",
        "light.speedbox_leds",
        "button.speedbox_reboot",
    ):
        assert hass.states.get(entity_id) is not None, entity_id


async def test_loaded_but_unavailable_when_unreachable(
    hass: HomeAssistant, socket_enabled: None
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Speedbox",
        unique_id="127.0.0.1:1",
        data={"host": "127.0.0.1:1", "password": PASSWORD},
    )
    await _setup(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert get_state(hass, "light.speedbox_leds").state == "unavailable"


async def test_wrong_password_starts_reauth(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    device.password = "changed"
    await _setup(hass, mock_entry)

    assert mock_entry.state is ConfigEntryState.LOADED
    assert get_state(hass, "light.speedbox_leds").state == "unavailable"
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [f.get("context", {}).get("source") for f in flows] == ["reauth"]


async def test_admin_interface_sensor_tracks_outage(
    hass: HomeAssistant,
    device: FakeSpeedbox,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _setup(hass, mock_entry)
    entity_id = "binary_sensor.speedbox_admin_interface"
    assert get_state(hass, entity_id).state == STATE_ON

    device.garbage = True
    await _poll(hass, freezer)
    assert get_state(hass, entity_id).state == STATE_OFF
    # Other entities go unavailable while the admin sensor keeps reporting.
    assert get_state(hass, "light.speedbox_leds").state == "unavailable"

    device.garbage = False
    await _poll(hass, freezer)
    assert get_state(hass, entity_id).state == STATE_ON
    assert get_state(hass, "light.speedbox_leds").state == STATE_ON


async def test_session_survives_many_polls(
    hass: HomeAssistant,
    device: FakeSpeedbox,
    mock_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _setup(hass, mock_entry)
    polls_before = len(device.get_requests)
    for _ in range(3):
        await _poll(hass, freezer)

    assert len(device.get_requests) == polls_before + 3
    assert device.logins == 1


async def test_diagnostics_redacts_credentials(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    mock_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_entry)

    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, mock_entry)

    assert diagnostics["entry"] == {"host": "**REDACTED**", "password": "**REDACTED**"}
    data = cast("dict[str, Any]", diagnostics["data"])
    assert data["data_used_bytes"] == 3 * 1024**3
    assert PASSWORD not in str(diagnostics)


async def test_disabled_by_default_entities(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_entry)
    registry = er.async_get(hass)

    for entity_id in (
        "sensor.speedbox_download_speed",
        "sensor.speedbox_upload_speed",
        "sensor.speedbox_network_provider",
    ):
        entry = registry.async_get(entity_id)
        assert entry is not None
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        assert hass.states.get(entity_id) is None

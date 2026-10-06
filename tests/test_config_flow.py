"""Tests for the config, reauth, reconfigure and options flows."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.speedbox.const import CONF_SCAN_INTERVAL, DOMAIN

from .fake_device import PASSWORD, FakeSpeedbox


async def _start(hass: HomeAssistant, host: str, password: str):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result.get("type") is FlowResultType.FORM
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: host, CONF_PASSWORD: password}
    )


async def test_user_flow_creates_entry(
    hass: HomeAssistant, device: FakeSpeedbox
) -> None:
    result = await _start(hass, device.host, PASSWORD)

    assert result.get("type") is FlowResultType.CREATE_ENTRY
    assert result.get("title") == "Speedbox"
    assert result.get("data") == {
        CONF_HOST: device.host,
        CONF_PASSWORD: PASSWORD,
    }


async def test_user_flow_invalid_auth_then_recovers(
    hass: HomeAssistant, device: FakeSpeedbox
) -> None:
    result = await _start(hass, device.host, "wrong")
    assert result.get("type") is FlowResultType.FORM
    assert result.get("errors") == {"base": "invalid_auth"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: device.host, CONF_PASSWORD: PASSWORD},
    )
    assert result.get("type") is FlowResultType.CREATE_ENTRY


async def test_user_flow_cannot_connect(
    hass: HomeAssistant, socket_enabled: None
) -> None:
    result = await _start(hass, "127.0.0.1:1", PASSWORD)

    assert result.get("type") is FlowResultType.FORM
    assert result.get("errors") == {"base": "cannot_connect"}


async def test_user_flow_already_configured(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    mock_entry.add_to_hass(hass)

    result = await _start(hass, device.host, PASSWORD)

    assert result.get("type") is FlowResultType.ABORT
    assert result.get("reason") == "already_configured"


async def test_reauth_flow(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    mock_entry.add_to_hass(hass)
    device.password = "rotated"

    result = await mock_entry.start_reauth_flow(hass)
    assert result.get("step_id") == "reauth_confirm"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "still-wrong"}
    )
    assert result.get("errors") == {"base": "invalid_auth"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "rotated"}
    )
    assert result.get("type") is FlowResultType.ABORT
    assert result.get("reason") == "reauth_successful"
    assert mock_entry.data[CONF_PASSWORD] == "rotated"


async def test_reconfigure_flow(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    mock_entry.add_to_hass(hass)

    result = await mock_entry.start_reconfigure_flow(hass)
    assert result.get("step_id") == "reconfigure"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: device.host, CONF_PASSWORD: "new-secret"},
    )
    # Wrong password for the fake device: stays on the form with an error.
    assert result.get("errors") == {"base": "invalid_auth"}

    device.password = "new-secret"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: device.host, CONF_PASSWORD: "new-secret"},
    )
    assert result.get("type") is FlowResultType.ABORT
    assert result.get("reason") == "reconfigure_successful"
    assert mock_entry.data[CONF_PASSWORD] == "new-secret"


async def test_reconfigure_rejects_other_device(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    mock_entry.add_to_hass(hass)

    result = await mock_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "other.lan", CONF_PASSWORD: PASSWORD}
    )

    assert result.get("type") is FlowResultType.ABORT
    assert result.get("reason") == "wrong_device"


async def test_options_flow(hass: HomeAssistant, mock_entry: MockConfigEntry) -> None:
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert result.get("type") is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL: 120}
    )
    await hass.async_block_till_done()

    assert result.get("type") is FlowResultType.CREATE_ENTRY
    assert mock_entry.options == {CONF_SCAN_INTERVAL: 120}
    assert mock_entry.runtime_data.update_interval.total_seconds() == 120


async def test_forms_render_through_the_http_api(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    device: FakeSpeedbox,
) -> None:
    """The frontend gets forms as JSON; schemas must serialise and validate."""
    assert await async_setup_component(hass, "config", {})
    client = await hass_client()

    response = await client.post(
        "/api/config/config_entries/flow", json={"handler": DOMAIN}
    )
    form = await response.json()
    assert response.status == 200
    assert form["step_id"] == "user"
    assert {field["name"] for field in form["data_schema"]} == {"host", "password"}

    # Missing a required field must be a clean 400, not a server error.
    response = await client.post(
        f"/api/config/config_entries/flow/{form['flow_id']}", json={"host": "x"}
    )
    assert response.status == 400

    response = await client.post(
        f"/api/config/config_entries/flow/{form['flow_id']}",
        json={"host": device.host, "password": PASSWORD},
    )
    assert response.status == 200
    assert (await response.json())["type"] == "create_entry"


async def test_user_flow_can_save_while_device_is_offline(
    hass: HomeAssistant, socket_enabled: None
) -> None:
    result = await _start(hass, "127.0.0.1:1", PASSWORD)
    assert result.get("errors") == {"base": "cannot_connect"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "127.0.0.1:1", CONF_PASSWORD: PASSWORD, "save_offline": True},
    )

    assert result.get("type") is FlowResultType.CREATE_ENTRY
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_offline_option_only_offered_after_connection_failure(
    hass: HomeAssistant,
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    schema = result.get("data_schema")
    assert schema is not None
    assert "save_offline" not in {str(k) for k in schema.schema}

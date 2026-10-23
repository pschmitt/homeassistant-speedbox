"""Tests for the entity platforms."""

from __future__ import annotations

import pytest
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN
from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from . import get_state
from .fake_device import FakeSpeedbox

LIGHT = "light.speedbox_leds"
BUTTON = "button.speedbox_reboot"


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_sensor_values(hass: HomeAssistant, mock_entry: MockConfigEntry) -> None:
    await _setup(hass, mock_entry)

    consumption = get_state(hass, "sensor.speedbox_lte_data_consumption")
    assert consumption.state == "3.0"
    assert consumption.attributes["unit_of_measurement"] == "GiB"
    assert consumption.attributes["device_class"] == "data_size"
    assert get_state(hass, "sensor.speedbox_signal_strength").state == "4"
    assert get_state(hass, "sensor.speedbox_network_type").state == "LTE"
    assert get_state(hass, "sensor.speedbox_battery").state == "87"


async def test_binary_sensor_values(
    hass: HomeAssistant, mock_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_entry)

    assert get_state(hass, "binary_sensor.speedbox_internet").state == STATE_ON
    assert get_state(hass, "binary_sensor.speedbox_charging").state == STATE_OFF


async def test_battery_entities_skipped_without_battery(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    device.state["battery_exist"] = "0"
    await _setup(hass, mock_entry)

    assert hass.states.get("sensor.speedbox_battery") is None
    assert hass.states.get("binary_sensor.speedbox_charging") is None


async def test_light_turn_off_and_on(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_entry)
    assert get_state(hass, LIGHT).state == STATE_ON

    await hass.services.async_call(
        LIGHT_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: LIGHT}, blocking=True
    )
    assert device.led == "0"
    assert get_state(hass, LIGHT).state == STATE_OFF

    await hass.services.async_call(
        LIGHT_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: LIGHT}, blocking=True
    )
    assert device.led == "1"
    assert get_state(hass, LIGHT).state == STATE_ON


async def test_light_error_is_surfaced(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_entry)
    device.fail_commands = True

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            LIGHT_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: LIGHT}, blocking=True
        )
    assert get_state(hass, LIGHT).state == STATE_ON


async def test_reboot_button(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_entry)

    await hass.services.async_call(
        BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: BUTTON}, blocking=True
    )

    assert device.rebooted == 1


async def test_reboot_error_is_surfaced(
    hass: HomeAssistant, device: FakeSpeedbox, mock_entry: MockConfigEntry
) -> None:
    await _setup(hass, mock_entry)
    device.fail_commands = True

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: BUTTON}, blocking=True
        )

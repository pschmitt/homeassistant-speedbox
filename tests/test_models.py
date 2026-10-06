"""Tests for payload parsing."""

from __future__ import annotations

from custom_components.speedbox.models import SpeedboxData


def test_empty_payload_is_all_unknown() -> None:
    data = SpeedboxData.from_raw({})

    assert data.led_on is None
    assert data.data_used_bytes is None
    assert data.connected is None
    assert data.has_battery is False
    assert data.firmware is None


def test_malformed_numbers_are_unknown() -> None:
    data = SpeedboxData.from_raw(
        {"monthly_tx_bytes": "abc", "monthly_rx_bytes": "1", "signalbar": ""}
    )

    assert data.data_used_bytes is None
    assert data.signal_bars is None


def test_led_flag() -> None:
    assert SpeedboxData.from_raw({"LED_SWITCHS_ALL": "0"}).led_on is False
    assert SpeedboxData.from_raw({"LED_SWITCHS_ALL": "1"}).led_on is True


def test_disconnected_status() -> None:
    assert SpeedboxData.from_raw({"ppp_status": "ppp_disconnected"}).connected is False

"""Tests for the goform client against the fake device."""

from __future__ import annotations

import aiohttp
import pytest

from custom_components.speedbox.client import (
    SpeedboxAuthError,
    SpeedboxClient,
    SpeedboxCommandError,
    SpeedboxConnectionError,
    action_token,
    hash_password,
    login_secret,
)

from .fake_device import PASSWORD, FakeSpeedbox


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        # Cross-checked against the device's own service.js SHA256.
        ("test", "9F86D081884C7D659A2FEAA0C55AD015A3BF4F1B2B0B822CD15D6C15B0F00A08"),
        (
            "pässwörd€",
            "A21DF308CD4727CCF738C2959EBD490274E932B54462749CDAF9F10F1F696BA2",
        ),
        ("Ab1!x", "36BB76054CFDBE44700B65ED4E889AA74F1AC1B2A73E3D20C767ADF512ECA6D0"),
    ],
)
def test_hash_password_matches_device_js(value: str, expected: str) -> None:
    assert hash_password(value) == expected


def test_login_secret_is_double_hash() -> None:
    assert login_secret("test", "NONCE") == hash_password(
        hash_password("test") + "NONCE"
    )


def test_action_token_is_double_md5() -> None:
    # Derived with the original shell script: md5(md5(wa+cr) + rd).
    assert action_token("a", "b", "c") == "a824ec2c4b39a44081b5ffd8153fc45d"


def make_client(session: aiohttp.ClientSession, device: FakeSpeedbox, **kw: str):
    return SpeedboxClient(session, device.host, kw.get("password", PASSWORD))


async def test_get_data_parses_state(
    session: aiohttp.ClientSession, device: FakeSpeedbox
) -> None:
    data = await make_client(session, device).async_get_data()

    assert data.led_on is True
    assert data.data_used_bytes == 3 * 1024**3
    assert data.signal_bars == 4
    assert data.network_type == "LTE"
    assert data.network_provider == "Test Telecom"
    assert data.connected is True
    assert data.has_battery is True
    assert data.battery_percent == 87
    assert data.battery_charging is False
    assert data.clients == 3
    assert data.rx_rate == 125000
    assert data.firmware == "WA_1.2.3"


async def test_session_is_reused_across_polls(
    session: aiohttp.ClientSession, device: FakeSpeedbox
) -> None:
    client = make_client(session, device)
    for _ in range(5):
        await client.async_get_data()

    assert device.logins == 1


async def test_relogin_when_session_dropped(
    session: aiohttp.ClientSession, device: FakeSpeedbox
) -> None:
    client = make_client(session, device)
    await client.async_get_data()
    device.drop_session()

    data = await client.async_get_data()

    assert data.led_on is True
    assert device.logins == 2


async def test_unreadable_led_does_not_login_every_poll(
    session: aiohttp.ClientSession, device: FakeSpeedbox
) -> None:
    """Firmware that never serves the LED field must not cause login storms."""
    device.led = ""
    client = make_client(session, device)
    data = await client.async_get_data()
    for _ in range(3):
        data = await client.async_get_data()

    assert data.led_on is None
    assert device.logins == 2  # initial login + one failed re-login probe


async def test_wrong_password(
    session: aiohttp.ClientSession, device: FakeSpeedbox
) -> None:
    with pytest.raises(SpeedboxAuthError):
        await make_client(session, device, password="nope").async_login()


async def test_unreachable_device(
    socket_enabled: None, session: aiohttp.ClientSession
) -> None:
    client = SpeedboxClient(session, "127.0.0.1:1", PASSWORD)
    with pytest.raises(SpeedboxConnectionError):
        await client.async_get_data()


async def test_non_json_response(
    session: aiohttp.ClientSession, device: FakeSpeedbox
) -> None:
    device.garbage = True
    with pytest.raises(SpeedboxConnectionError):
        await make_client(session, device).async_get_data()


async def test_set_led(session: aiohttp.ClientSession, device: FakeSpeedbox) -> None:
    client = make_client(session, device)

    await client.async_set_led(False)
    assert device.led == "0"
    await client.async_set_led(True)
    assert device.led == "1"
    assert device.logins == 1


async def test_set_led_recovers_from_dropped_session(
    session: aiohttp.ClientSession, device: FakeSpeedbox
) -> None:
    client = make_client(session, device)
    await client.async_get_data()
    device.drop_session()

    await client.async_set_led(False)

    assert device.led == "0"
    assert device.logins == 2


async def test_reboot(session: aiohttp.ClientSession, device: FakeSpeedbox) -> None:
    await make_client(session, device).async_reboot()
    assert device.rebooted == 1


async def test_refused_command_raises(
    session: aiohttp.ClientSession, device: FakeSpeedbox
) -> None:
    device.fail_commands = True
    with pytest.raises(SpeedboxCommandError):
        await make_client(session, device).async_reboot()
    assert device.rebooted == 0

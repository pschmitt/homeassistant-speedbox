"""Shared fixtures."""

from __future__ import annotations

from collections.abc import AsyncGenerator, Generator
from unittest.mock import patch

import aiohttp
import pytest
from aiohttp.test_utils import TestServer
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.speedbox.const import DOMAIN

from .fake_device import PASSWORD, FakeSpeedbox


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Allow the integration under test to load."""


@pytest.fixture
async def device(socket_enabled: None) -> AsyncGenerator[FakeSpeedbox]:
    """Run a fake Speedbox on a local port."""
    fake = FakeSpeedbox()
    server = TestServer(fake.app)
    await server.start_server()
    fake.host = f"{server.host}:{server.port}"
    yield fake
    await server.close()


@pytest.fixture
async def session() -> AsyncGenerator[aiohttp.ClientSession]:
    """A session that, like Home Assistant's shared one, ignores cookies."""
    async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as client:
        yield client


@pytest.fixture(autouse=True)
def patch_clientsession(session: aiohttp.ClientSession) -> Generator[None]:
    """Make the integration use the cookie-less test session."""
    with (
        patch(
            "custom_components.speedbox.async_get_clientsession", return_value=session
        ),
        patch(
            "custom_components.speedbox.config_flow.async_get_clientsession",
            return_value=session,
        ),
    ):
        yield


@pytest.fixture
def mock_entry(device: FakeSpeedbox) -> MockConfigEntry:
    """A config entry pointing at the fake device."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Speedbox",
        unique_id=device.host,
        data={CONF_HOST: device.host, CONF_PASSWORD: PASSWORD},
    )

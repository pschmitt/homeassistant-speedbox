"""Home Assistant integration for Speedbox 4G/LTE modem-routers."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import SpeedboxClient
from .coordinator import SpeedboxCoordinator

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.LIGHT,
    Platform.SENSOR,
]

type SpeedboxConfigEntry = ConfigEntry[SpeedboxCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: SpeedboxConfigEntry) -> bool:
    """Set up Speedbox from a config entry."""
    client = SpeedboxClient(
        async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PASSWORD]
    )
    coordinator = SpeedboxCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SpeedboxConfigEntry) -> bool:
    """Unload a Speedbox config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

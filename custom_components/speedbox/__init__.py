"""Home Assistant integration for Speedbox 4G/LTE modem-routers."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import SpeedboxClient
from .coordinator import SpeedboxConfigEntry, SpeedboxCoordinator

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.LIGHT,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: SpeedboxConfigEntry) -> bool:
    """Set up Speedbox from a config entry."""
    client = SpeedboxClient(
        async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PASSWORD]
    )
    coordinator = SpeedboxCoordinator(hass, entry, client)

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_update))
    if coordinator.data is None:
        coordinator.last_update_success = False
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(
        hass, coordinator.async_refresh(), "speedbox_first_refresh"
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SpeedboxConfigEntry) -> bool:
    """Unload a Speedbox config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload_on_update(
    hass: HomeAssistant, entry: SpeedboxConfigEntry
) -> None:
    """Reload when options or credentials change."""
    await hass.config_entries.async_reload(entry.entry_id)

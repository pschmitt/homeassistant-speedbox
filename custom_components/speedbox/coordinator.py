"""Data update coordinator for the Speedbox integration."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import SpeedboxAuthError, SpeedboxClient, SpeedboxError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN
from .models import SpeedboxData

_LOGGER = logging.getLogger(__name__)

type SpeedboxConfigEntry = ConfigEntry[SpeedboxCoordinator]


class SpeedboxCoordinator(DataUpdateCoordinator[SpeedboxData]):
    """Poll one Speedbox device."""

    config_entry: SpeedboxConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SpeedboxConfigEntry,
        client: SpeedboxClient,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
            config_entry=entry,
        )
        self.client = client

    async def _async_update_data(self) -> SpeedboxData:
        try:
            return await self.client.async_get_data()
        except SpeedboxAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except SpeedboxError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from err

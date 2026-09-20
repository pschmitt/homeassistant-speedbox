"""Data update coordinator for the Speedbox integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import SpeedboxClient, SpeedboxError
from .const import DOMAIN, POLL_FIELDS, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


class SpeedboxCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll one Speedbox device and hand out its latest goform field values."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: SpeedboxClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
            config_entry=entry,
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.get_data(POLL_FIELDS)
        except SpeedboxError as err:
            raise UpdateFailed(str(err)) from err

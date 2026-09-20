"""Speedbox status LED control."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .client import SpeedboxError
from .const import CMD_LED_STATE
from .coordinator import SpeedboxCoordinator
from .entity import SpeedboxEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Speedbox LED light."""
    async_add_entities([SpeedboxLedLight(entry.runtime_data)])


class SpeedboxLedLight(SpeedboxEntity, LightEntity):
    """The device's front-panel status LEDs, controlled as a single on/off light."""

    _attr_name = "Status LEDs"
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = frozenset({ColorMode.ONOFF})

    def __init__(self, coordinator: SpeedboxCoordinator) -> None:
        super().__init__(coordinator, "status_leds")

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        if not data or CMD_LED_STATE not in data:
            return None
        return str(data[CMD_LED_STATE]) != "0"

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_led(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_led(False)

    async def _async_set_led(self, on: bool) -> None:
        try:
            await self.coordinator.client.set_led(on)
        except SpeedboxError as err:
            raise HomeAssistantError(f"Could not set Speedbox LED state: {err}") from err
        await self.coordinator.async_request_refresh()

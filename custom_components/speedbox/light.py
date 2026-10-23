"""Speedbox status LED control."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .client import SpeedboxError
from .const import DOMAIN
from .coordinator import SpeedboxConfigEntry, SpeedboxCoordinator
from .entity import SpeedboxEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SpeedboxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Speedbox LED light."""
    async_add_entities([SpeedboxLedLight(entry.runtime_data)])


class SpeedboxLedLight(SpeedboxEntity, LightEntity):
    """The device's front-panel status LEDs, controlled as one on/off light."""

    _attr_color_mode = ColorMode.ONOFF

    def __init__(self, coordinator: SpeedboxCoordinator) -> None:
        super().__init__(coordinator, "leds")
        self._attr_supported_color_modes = {ColorMode.ONOFF}

    @property
    def is_on(self) -> bool | None:
        """Return whether the LEDs are on."""
        return self.coordinator.data.led_on if self.coordinator.data else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the LEDs on."""
        await self._async_set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the LEDs off."""
        await self._async_set(False)

    async def _async_set(self, on: bool) -> None:
        try:
            await self.coordinator.client.async_set_led(on)
        except SpeedboxError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="led_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        if self.coordinator.data is not None:
            self.coordinator.async_set_updated_data(
                replace(self.coordinator.data, led_on=on)
            )

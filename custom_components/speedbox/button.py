"""Speedbox reboot button."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .client import SpeedboxError
from .coordinator import SpeedboxCoordinator
from .entity import SpeedboxEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Speedbox reboot button."""
    async_add_entities([SpeedboxRebootButton(entry.runtime_data)])


class SpeedboxRebootButton(SpeedboxEntity, ButtonEntity):
    """Reboot the Speedbox device."""

    _attr_name = "Reboot"
    _attr_device_class = ButtonDeviceClass.RESTART

    def __init__(self, coordinator: SpeedboxCoordinator) -> None:
        super().__init__(coordinator, "reboot")

    async def async_press(self) -> None:
        try:
            await self.coordinator.client.reboot()
        except SpeedboxError as err:
            raise HomeAssistantError(f"Could not reboot Speedbox: {err}") from err

"""Speedbox reboot button."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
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
    """Set up the Speedbox reboot button."""
    async_add_entities([SpeedboxRebootButton(entry.runtime_data)])


class SpeedboxRebootButton(SpeedboxEntity, ButtonEntity):
    """Reboot the Speedbox device."""

    _attr_device_class = ButtonDeviceClass.RESTART

    def __init__(self, coordinator: SpeedboxCoordinator) -> None:
        super().__init__(coordinator, "reboot")

    async def async_press(self) -> None:
        """Reboot the device."""
        try:
            await self.coordinator.client.async_reboot()
        except SpeedboxError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="reboot_failed",
                translation_placeholders={"error": str(err)},
            ) from err

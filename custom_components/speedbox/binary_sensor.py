"""Speedbox binary sensors."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import SpeedboxCoordinator
from .entity import SpeedboxEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Speedbox binary sensor."""
    async_add_entities([SpeedboxAdminInterfaceSensor(entry.runtime_data)])


class SpeedboxAdminInterfaceSensor(SpeedboxEntity, BinarySensorEntity):
    """Reflect whether the last poll of the device's admin API succeeded."""

    _attr_name = "Admin interface"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_available = True  # always available: this entity *is* the health check

    def __init__(self, coordinator: SpeedboxCoordinator) -> None:
        super().__init__(coordinator, "admin_interface")

    @property
    def is_on(self) -> bool:
        return self.coordinator.last_update_success

"""Shared entity base for Speedbox."""

from __future__ import annotations

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import SpeedboxCoordinator


class SpeedboxEntity(CoordinatorEntity[SpeedboxCoordinator]):
    """Base entity tying every platform entity to the one Speedbox device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SpeedboxCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer=MANUFACTURER,
            sw_version=coordinator.data.firmware if coordinator.data else None,
            configuration_url=f"http://{entry.data[CONF_HOST]}",
        )

    @property
    def available(self) -> bool:
        """Wait for the first successful background poll."""
        return super().available and self.coordinator.data is not None

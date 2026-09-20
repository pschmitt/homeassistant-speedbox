"""Shared entity base for Speedbox."""

from __future__ import annotations

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SpeedboxCoordinator


class SpeedboxEntity(CoordinatorEntity[SpeedboxCoordinator]):
    """Base entity tying every platform entity to the one Speedbox device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SpeedboxCoordinator, key: str) -> None:
        super().__init__(coordinator)
        host = coordinator.config_entry.data[CONF_HOST]
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.config_entry.entry_id)},
            name=coordinator.config_entry.title,
            manufacturer="Speedbox",
            configuration_url=f"http://{host}",
        )

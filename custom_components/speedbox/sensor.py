"""Speedbox sensors."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfInformation
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CMD_MONTHLY_RX_BYTES, CMD_MONTHLY_TX_BYTES
from .coordinator import SpeedboxCoordinator
from .entity import SpeedboxEntity

_BYTES_PER_GIB = 1024**3


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Speedbox sensors."""
    async_add_entities([SpeedboxDataConsumptionSensor(entry.runtime_data)])


class SpeedboxDataConsumptionSensor(SpeedboxEntity, SensorEntity):
    """Monthly LTE data consumption (resets on the carrier's billing cycle)."""

    _attr_name = "LTE data consumption"
    _attr_device_class = SensorDeviceClass.DATA_SIZE
    _attr_native_unit_of_measurement = UnitOfInformation.GIBIBYTES
    _attr_state_class = SensorStateClass.TOTAL
    _attr_suggested_display_precision = 2

    def __init__(self, coordinator: SpeedboxCoordinator) -> None:
        super().__init__(coordinator, "lte_data_consumption")

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        if not data:
            return None
        try:
            tx_bytes = int(data[CMD_MONTHLY_TX_BYTES])
            rx_bytes = int(data[CMD_MONTHLY_RX_BYTES])
        except (KeyError, TypeError, ValueError):
            return None
        return round((tx_bytes + rx_bytes) / _BYTES_PER_GIB, 2)

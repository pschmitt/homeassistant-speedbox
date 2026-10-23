"""Speedbox sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfDataRate,
    UnitOfInformation,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SpeedboxConfigEntry, SpeedboxCoordinator
from .entity import SpeedboxEntity
from .models import SpeedboxData

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class SpeedboxSensorDescription(SensorEntityDescription):
    """Describe a Speedbox sensor."""

    value_fn: Callable[[SpeedboxData], int | str | None]
    requires_battery: bool = False


SENSORS: tuple[SpeedboxSensorDescription, ...] = (
    SpeedboxSensorDescription(
        key="lte_data_consumption",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.GIBIBYTES,
        suggested_display_precision=2,
        # Resets with the carrier's billing cycle.
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.data_used_bytes,
    ),
    SpeedboxSensorDescription(
        key="signal_strength",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.signal_bars,
    ),
    SpeedboxSensorDescription(
        key="network_type",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.network_type,
    ),
    SpeedboxSensorDescription(
        key="network_provider",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.network_provider,
    ),
    SpeedboxSensorDescription(
        key="connected_clients",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.clients,
    ),
    SpeedboxSensorDescription(
        key="download_speed",
        device_class=SensorDeviceClass.DATA_RATE,
        native_unit_of_measurement=UnitOfDataRate.BYTES_PER_SECOND,
        suggested_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        suggested_display_precision=2,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.rx_rate,
    ),
    SpeedboxSensorDescription(
        key="upload_speed",
        device_class=SensorDeviceClass.DATA_RATE,
        native_unit_of_measurement=UnitOfDataRate.BYTES_PER_SECOND,
        suggested_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        suggested_display_precision=2,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.tx_rate,
    ),
    SpeedboxSensorDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        requires_battery=True,
        value_fn=lambda data: data.battery_percent,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SpeedboxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Speedbox sensors."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_missing() -> None:
        entities = []
        for description in SENSORS:
            if description.key in known:
                continue
            if description.requires_battery and not (
                coordinator.data and coordinator.data.has_battery
            ):
                continue
            known.add(description.key)
            entities.append(SpeedboxSensor(coordinator, description))
        if entities:
            async_add_entities(entities)

    _add_missing()
    entry.async_on_unload(coordinator.async_add_listener(_add_missing))


class SpeedboxSensor(SpeedboxEntity, SensorEntity):
    """A value read from the device."""

    entity_description: SpeedboxSensorDescription

    def __init__(
        self, coordinator: SpeedboxCoordinator, description: SpeedboxSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | str | None:
        """Return the sensor value."""
        return (
            self.entity_description.value_fn(self.coordinator.data)
            if self.coordinator.data
            else None
        )

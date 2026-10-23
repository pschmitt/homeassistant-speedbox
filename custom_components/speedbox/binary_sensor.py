"""Speedbox binary sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SpeedboxConfigEntry, SpeedboxCoordinator
from .entity import SpeedboxEntity
from .models import SpeedboxData

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class SpeedboxBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a Speedbox binary sensor."""

    value_fn: Callable[[SpeedboxData], bool | None]
    requires_battery: bool = False


BINARY_SENSORS: tuple[SpeedboxBinarySensorDescription, ...] = (
    SpeedboxBinarySensorDescription(
        key="internet",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        value_fn=lambda data: data.connected,
    ),
    SpeedboxBinarySensorDescription(
        key="charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        entity_category=EntityCategory.DIAGNOSTIC,
        requires_battery=True,
        value_fn=lambda data: data.battery_charging,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SpeedboxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Speedbox binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities([SpeedboxAdminInterfaceSensor(coordinator)])
    known: set[str] = set()

    @callback
    def _add_missing() -> None:
        entities = []
        for description in BINARY_SENSORS:
            if description.key in known:
                continue
            if description.requires_battery and not (
                coordinator.data and coordinator.data.has_battery
            ):
                continue
            known.add(description.key)
            entities.append(SpeedboxBinarySensor(coordinator, description))
        if entities:
            async_add_entities(entities)

    _add_missing()
    entry.async_on_unload(coordinator.async_add_listener(_add_missing))


class SpeedboxBinarySensor(SpeedboxEntity, BinarySensorEntity):
    """A boolean read from the device."""

    entity_description: SpeedboxBinarySensorDescription

    def __init__(
        self,
        coordinator: SpeedboxCoordinator,
        description: SpeedboxBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the sensor state."""
        return (
            self.entity_description.value_fn(self.coordinator.data)
            if self.coordinator.data
            else None
        )


class SpeedboxAdminInterfaceSensor(SpeedboxEntity, BinarySensorEntity):
    """Whether the device's admin interface answered the last poll.

    Stays available while the device is down; reporting that is its job.
    """

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: SpeedboxCoordinator) -> None:
        super().__init__(coordinator, "admin_interface")

    @property
    def available(self) -> bool:
        """Always available."""
        return True

    @property
    def is_on(self) -> bool | None:
        """Return whether a poll succeeded, unknown before the first result."""
        if self.coordinator.data is None and self.coordinator.last_exception is None:
            return None
        return self.coordinator.last_update_success

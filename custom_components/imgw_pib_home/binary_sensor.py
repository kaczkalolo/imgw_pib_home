"""Binary sensor platform for active IMGW-PIB meteorological & hydrological warnings."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import ImgwHomeData
from .coordinator import ImgwHomeConfigEntry, ImgwHomeCoordinator
from .entity import ImgwHomeEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ImgwHomeBinarySensorDescription(BinarySensorEntityDescription):
    """Describe an IMGW-PIB Home binary sensor."""

    is_on_fn: Callable[[ImgwHomeData], bool]
    attrs_fn: Callable[[ImgwHomeData], dict[str, Any] | None] | None = None


BINARY_SENSORS: tuple[ImgwHomeBinarySensorDescription, ...] = (
    ImgwHomeBinarySensorDescription(
        key="warning_meteo_active",
        translation_key="warning_meteo_active",
        device_class=BinarySensorDeviceClass.SAFETY,
        is_on_fn=lambda d: d.warning_meteo.active,
        attrs_fn=lambda d: {
            "zdarzenie": d.warning_meteo.event,
            "stopien": d.warning_meteo.level,
            "obowiazuje_od": d.warning_meteo.valid_from,
            "obowiazuje_do": d.warning_meteo.valid_to,
            "tresc": d.warning_meteo.description,
        },
    ),
)

HYDRO_BINARY_SENSORS: tuple[ImgwHomeBinarySensorDescription, ...] = (
    ImgwHomeBinarySensorDescription(
        key="warning_hydro_active",
        translation_key="warning_hydro_active",
        device_class=BinarySensorDeviceClass.SAFETY,
        is_on_fn=lambda d: d.warning_hydro.active,
        attrs_fn=lambda d: {
            "zdarzenie": d.warning_hydro.event,
            "stopien": d.warning_hydro.level,
            "obowiazuje_od": d.warning_hydro.valid_from,
            "obowiazuje_do": d.warning_hydro.valid_to,
            "przebieg": d.warning_hydro.description,
        },
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ImgwHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up IMGW-PIB Home binary sensors."""
    coordinator = entry.runtime_data.coordinator
    descriptions = list(BINARY_SENSORS)
    if coordinator.client.include_hydro:
        descriptions.extend(HYDRO_BINARY_SENSORS)

    async_add_entities(
        ImgwHomeBinarySensorEntity(coordinator, desc) for desc in descriptions
    )


class ImgwHomeBinarySensorEntity(ImgwHomeEntity, BinarySensorEntity):
    """Representation of an IMGW-PIB Home warning binary sensor."""

    entity_description: ImgwHomeBinarySensorDescription

    def __init__(
        self,
        coordinator: ImgwHomeCoordinator,
        description: ImgwHomeBinarySensorDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = (
            f"{coordinator.config_entry.entry_id}_{description.key}"
        )

    @property
    def is_on(self) -> bool:
        """Return True if a warning is currently active."""
        return self.entity_description.is_on_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return warning metadata."""
        if self.entity_description.attrs_fn:
            return self.entity_description.attrs_fn(self.coordinator.data)
        return None

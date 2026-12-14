"""Base entity for IMGW-PIB Home Weather & Radar integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, CONFIGURATION_URL, DOMAIN
from .coordinator import ImgwHomeCoordinator


class ImgwHomeEntity(CoordinatorEntity[ImgwHomeCoordinator]):
    """Base entity belonging to the Home IMGW-PIB device."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(self, coordinator: ImgwHomeCoordinator) -> None:
        """Initialize base entity."""
        super().__init__(coordinator)
        lat = coordinator.client.latitude
        lon = coordinator.client.longitude

        meteo_name = (
            coordinator.data.meteo.station_name
            if coordinator.data and coordinator.data.meteo
            else "IMGW-PIB"
        )
        synop_name = (
            coordinator.data.synop.station_name
            if coordinator.data and coordinator.data.synop
            else ""
        )
        model = f"Meteo: {meteo_name}" + (f" / Synop: {synop_name}" if synop_name else "")

        self._attr_device_info = DeviceInfo(
            entry_type=DeviceEntryType.SERVICE,
            identifiers={(DOMAIN, coordinator.config_entry.entry_id)},
            manufacturer="IMGW-PIB",
            model=model,
            name=coordinator.location_name,
            configuration_url=CONFIGURATION_URL.format(
                latitude=f"{lat:.6f}",
                longitude=f"{lon:.6f}",
            ),
        )

"""Camera platform providing live precipitation radar and IMGW synoptic maps."""

from __future__ import annotations

import time

from homeassistant.components.camera import Camera
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import RADAR_CACHE_SECONDS
from .coordinator import ImgwHomeConfigEntry, ImgwHomeCoordinator
from .entity import ImgwHomeEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ImgwHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up radar and synoptic map camera entities."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            ImgwRadarCamera(coordinator),
            ImgwSynopticMapCamera(coordinator),
        ]
    )


class ImgwRadarCamera(ImgwHomeEntity, Camera):
    """Camera entity showing live precipitation radar centered on Home."""

    _attr_translation_key = "radar_map"
    content_type = "image/png"

    def __init__(self, coordinator: ImgwHomeCoordinator) -> None:
        """Initialize radar camera."""
        ImgwHomeEntity.__init__(self, coordinator)
        Camera.__init__(self)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_radar_map"
        self._cached_image: bytes | None = None
        self._cached_at: float = 0.0

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return PNG image of the precipitation radar centered on Home."""
        now = time.monotonic()
        if (
            self._cached_image is not None
            and (now - self._cached_at) < RADAR_CACHE_SECONDS
        ):
            return self._cached_image

        img = await self.coordinator.client.async_fetch_radar_map(
            zoom=self.coordinator.radar_zoom
        )
        if img:
            self._cached_image = img
            self._cached_at = now
        return self._cached_image


class ImgwSynopticMapCamera(ImgwHomeEntity, Camera):
    """Camera entity showing official IMGW-PIB synoptic weather map."""

    _attr_translation_key = "synoptic_map"
    content_type = "image/png"

    def __init__(self, coordinator: ImgwHomeCoordinator) -> None:
        """Initialize synoptic map camera."""
        ImgwHomeEntity.__init__(self, coordinator)
        Camera.__init__(self)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_synoptic_map"
        self._cached_image: bytes | None = None
        self._cached_at: float = 0.0

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return official IMGW-PIB synoptic map PNG."""
        now = time.monotonic()
        if (
            self._cached_image is not None
            and (now - self._cached_at) < RADAR_CACHE_SECONDS * 2
        ):
            return self._cached_image

        img = await self.coordinator.client.async_fetch_synoptic_map()
        if img:
            self._cached_image = img
            self._cached_at = now
        return self._cached_image

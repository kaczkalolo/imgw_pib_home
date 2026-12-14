"""DataUpdateCoordinator for IMGW-PIB Home Weather & Radar."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ImgwApiError, ImgwHomeApiClient, ImgwHomeData
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

type ImgwHomeConfigEntry = ConfigEntry[ImgwHomeRuntimeData]


@dataclass
class ImgwHomeRuntimeData:
    """Runtime data stored in ConfigEntry."""

    coordinator: ImgwHomeCoordinator


class ImgwHomeCoordinator(DataUpdateCoordinator[ImgwHomeData]):
    """Coordinator managing IMGW-PIB API polling for a home location."""

    config_entry: ImgwHomeConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ImgwHomeConfigEntry,
        client: ImgwHomeApiClient,
        location_name: str,
        radar_zoom: int,
        update_interval_minutes: int,
    ) -> None:
        """Initialize the coordinator."""
        self.client = client
        self.location_name = location_name
        self.radar_zoom = radar_zoom

        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN}_{location_name}",
            update_interval=timedelta(minutes=max(5, update_interval_minutes)),
        )

    async def _async_update_data(self) -> ImgwHomeData:
        """Fetch latest data from IMGW-PIB APIs."""
        try:
            return await self.client.async_fetch_all()
        except ImgwApiError as err:
            raise UpdateFailed(str(err)) from err
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(
                f"Nieoczekiwany błąd podczas pobierania danych IMGW-PIB: {err}"
            ) from err

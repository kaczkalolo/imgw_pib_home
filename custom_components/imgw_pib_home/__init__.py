"""The IMGW-PIB Home Weather & Radar integration."""

from __future__ import annotations

import logging

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ImgwHomeApiClient
from .const import (
    CONF_INCLUDE_FORECAST,
    CONF_INCLUDE_HYDRO,
    CONF_LOCATION_NAME,
    CONF_RADAR_ZOOM,
    CONF_TERYT,
    CONF_UPDATE_INTERVAL,
    DEFAULT_INCLUDE_FORECAST,
    DEFAULT_INCLUDE_HYDRO,
    DEFAULT_RADAR_ZOOM,
    DEFAULT_UPDATE_INTERVAL,
)
from .coordinator import (
    ImgwHomeConfigEntry,
    ImgwHomeCoordinator,
    ImgwHomeRuntimeData,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.WEATHER,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.CAMERA,
]


async def async_setup_entry(hass: HomeAssistant, entry: ImgwHomeConfigEntry) -> bool:
    """Set up IMGW-PIB Home from a config entry."""
    latitude: float = entry.data[CONF_LATITUDE]
    longitude: float = entry.data[CONF_LONGITUDE]
    location_name: str = entry.data.get(
        CONF_LOCATION_NAME, hass.config.location_name or "Dom"
    )

    teryt: str | None = entry.options.get(CONF_TERYT, entry.data.get(CONF_TERYT))
    include_hydro: bool = entry.options.get(
        CONF_INCLUDE_HYDRO,
        entry.data.get(CONF_INCLUDE_HYDRO, DEFAULT_INCLUDE_HYDRO),
    )
    include_forecast: bool = entry.options.get(
        CONF_INCLUDE_FORECAST,
        entry.data.get(CONF_INCLUDE_FORECAST, DEFAULT_INCLUDE_FORECAST),
    )
    radar_zoom: int = entry.options.get(
        CONF_RADAR_ZOOM,
        entry.data.get(CONF_RADAR_ZOOM, DEFAULT_RADAR_ZOOM),
    )
    update_interval_min: int = entry.options.get(
        CONF_UPDATE_INTERVAL,
        entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
    )

    session = async_get_clientsession(hass)
    client = ImgwHomeApiClient(
        session=session,
        latitude=latitude,
        longitude=longitude,
        teryt=teryt,
        include_hydro=include_hydro,
        include_forecast=include_forecast,
    )

    coordinator = ImgwHomeCoordinator(
        hass=hass,
        config_entry=entry,
        client=client,
        location_name=location_name,
        radar_zoom=radar_zoom,
        update_interval_minutes=update_interval_min,
    )

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = ImgwHomeRuntimeData(coordinator=coordinator)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: ImgwHomeConfigEntry
) -> None:
    """Reload integration when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: ImgwHomeConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

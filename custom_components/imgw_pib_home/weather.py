"""Weather platform for IMGW-PIB Home Weather & Radar (Main entity of the device)."""

from __future__ import annotations

from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.const import (
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ImgwHomeConfigEntry, ImgwHomeCoordinator
from .entity import ImgwHomeEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ImgwHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the main IMGW-PIB weather entity."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities([ImgwHomeWeatherEntity(coordinator)])


class ImgwHomeWeatherEntity(ImgwHomeEntity, WeatherEntity):
    """Main WeatherEntity of the Home IMGW-PIB device.

    With _attr_has_entity_name = True and _attr_name = None, Home Assistant
    treats this entity as the primary (main) entity of the device, inheriting
    the device's name directly (e.g., weather.home / weather.dom).
    """

    _attr_has_entity_name = True
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.METERS_PER_SECOND
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS

    def __init__(self, coordinator: ImgwHomeCoordinator) -> None:
        """Initialize the weather entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_weather"
        if coordinator.client.include_forecast:
            self._attr_supported_features = (
                WeatherEntityFeature.FORECAST_HOURLY
                | WeatherEntityFeature.FORECAST_DAILY
            )
        else:
            self._attr_supported_features = WeatherEntityFeature(0)

    @property
    def condition(self) -> str | None:
        """Return current weather condition."""
        data = self.coordinator.data
        if data.forecast and data.forecast.condition:
            return data.forecast.condition
        # Fallback heuristic from IMGW live measurements when forecast is disabled
        precip = (
            data.meteo.precipitation_10min
            if data.meteo and data.meteo.precipitation_10min is not None
            else (data.synop.precipitation_sum if data.synop else None)
        )
        temp = self.native_temperature
        if precip is not None and precip > 0:
            if temp is not None and temp <= 0.5:
                return "snowy"
            return "rainy"
        return "partlycloudy"

    @property
    def native_temperature(self) -> float | None:
        """Return current air temperature (nearest IMGW meteo, fallback synop)."""
        data = self.coordinator.data
        if data.meteo and data.meteo.temperature is not None:
            return data.meteo.temperature
        if data.synop and data.synop.temperature is not None:
            return data.synop.temperature
        return None

    @property
    def native_apparent_temperature(self) -> float | None:
        """Return apparent (feels-like) temperature."""
        data = self.coordinator.data
        if data.forecast and data.forecast.apparent_temperature is not None:
            return data.forecast.apparent_temperature
        return None

    @property
    def humidity(self) -> float | None:
        """Return current relative humidity (nearest IMGW meteo, fallback synop)."""
        data = self.coordinator.data
        if data.meteo and data.meteo.humidity is not None:
            return data.meteo.humidity
        if data.synop and data.synop.humidity is not None:
            return data.synop.humidity
        return None

    @property
    def native_pressure(self) -> float | None:
        """Return atmospheric pressure from nearest IMGW synoptic station."""
        data = self.coordinator.data
        if data.synop and data.synop.pressure is not None:
            return data.synop.pressure
        return None

    @property
    def native_wind_speed(self) -> float | None:
        """Return wind speed (nearest IMGW meteo, fallback synop)."""
        data = self.coordinator.data
        if data.meteo and data.meteo.wind_speed is not None:
            return data.meteo.wind_speed
        if data.synop and data.synop.wind_speed is not None:
            return data.synop.wind_speed
        return None

    @property
    def native_wind_gust_speed(self) -> float | None:
        """Return 10-min wind gust speed from nearest IMGW meteo station."""
        data = self.coordinator.data
        if data.meteo:
            return data.meteo.wind_gust_10min or data.meteo.wind_max
        return None

    @property
    def wind_bearing(self) -> float | None:
        """Return wind bearing in degrees."""
        data = self.coordinator.data
        if data.meteo and data.meteo.wind_direction is not None:
            return data.meteo.wind_direction
        if data.synop and data.synop.wind_direction is not None:
            return data.synop.wind_direction
        return None

    @property
    def cloud_coverage(self) -> float | None:
        """Return current cloud coverage percentage."""
        data = self.coordinator.data
        if data.forecast and data.forecast.cloud_coverage is not None:
            return data.forecast.cloud_coverage
        return None

    @property
    def uv_index(self) -> float | None:
        """Return current UV index."""
        data = self.coordinator.data
        if data.forecast and data.forecast.uv_index is not None:
            return data.forecast.uv_index
        return None

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Return helpful station metadata on the main weather entity."""
        data = self.coordinator.data
        attrs: dict[str, object] = {
            "latitude": data.latitude,
            "longitude": data.longitude,
        }
        if data.meteo:
            attrs["meteo_station"] = data.meteo.station_name
            attrs["meteo_station_distance_km"] = data.meteo.distance_km
        if data.synop:
            attrs["synop_station"] = data.synop.station_name
            attrs["synop_station_distance_km"] = data.synop.distance_km
        if data.warning_meteo.active:
            attrs["weather_warning"] = data.warning_meteo.event
            attrs["weather_warning_level"] = data.warning_meteo.level
        return attrs

    async def async_forecast_hourly(self) -> list[Forecast] | None:
        """Return hourly forecast for exact home coordinates."""
        data = self.coordinator.data
        if not data.forecast or not data.forecast.hourly:
            return None
        return [Forecast(**item) for item in data.forecast.hourly]

    async def async_forecast_daily(self) -> list[Forecast] | None:
        """Return daily forecast for exact home coordinates."""
        data = self.coordinator.data
        if not data.forecast or not data.forecast.daily:
            return None
        return [Forecast(**item) for item in data.forecast.daily]

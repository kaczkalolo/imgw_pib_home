"""Sensor platform exposing all IMGW-PIB public API measurements and warnings."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    DEGREE,
    EntityCategory,
    PERCENTAGE,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .api import ImgwHomeData
from .const import wind_degrees_to_name
from .coordinator import ImgwHomeConfigEntry, ImgwHomeCoordinator
from .entity import ImgwHomeEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ImgwHomeSensorDescription(SensorEntityDescription):
    """Describe an IMGW-PIB Home sensor."""

    value_fn: Callable[[ImgwHomeData], StateType]
    attrs_fn: Callable[[ImgwHomeData], dict[str, Any] | None] | None = None
    available_fn: Callable[[ImgwHomeData], bool] = lambda _: True


METEO_SENSORS: tuple[ImgwHomeSensorDescription, ...] = (
    ImgwHomeSensorDescription(
        key="meteo_temperature",
        translation_key="meteo_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.meteo.temperature if d.meteo else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.meteo.station_name,
                "kod_stacji": d.meteo.station_id,
                "odleglosc_km": d.meteo.distance_km,
                "czas_pomiaru": d.meteo.temperature_time,
            }
            if d.meteo
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="meteo_ground_temperature",
        translation_key="meteo_ground_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.meteo.ground_temperature if d.meteo else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.meteo.station_name,
                "czas_pomiaru": d.meteo.ground_temperature_time,
            }
            if d.meteo
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="meteo_humidity",
        translation_key="meteo_humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.meteo.humidity if d.meteo else None,
        attrs_fn=lambda d: (
            {"stacja": d.meteo.station_name, "czas_pomiaru": d.meteo.humidity_time}
            if d.meteo
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="meteo_wind_speed",
        translation_key="meteo_wind_speed",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.meteo.wind_speed if d.meteo else None,
        attrs_fn=lambda d: (
            {"stacja": d.meteo.station_name, "czas_pomiaru": d.meteo.wind_speed_time}
            if d.meteo
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="meteo_wind_max",
        translation_key="meteo_wind_max",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.meteo.wind_max if d.meteo else None,
        attrs_fn=lambda d: (
            {"stacja": d.meteo.station_name, "czas_pomiaru": d.meteo.wind_max_time}
            if d.meteo
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="meteo_wind_gust_10min",
        translation_key="meteo_wind_gust_10min",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.meteo.wind_gust_10min if d.meteo else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.meteo.station_name,
                "czas_pomiaru": d.meteo.wind_gust_10min_time,
            }
            if d.meteo
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="meteo_wind_direction",
        translation_key="meteo_wind_direction",
        device_class=SensorDeviceClass.WIND_DIRECTION,
        native_unit_of_measurement=DEGREE,
        state_class=SensorStateClass.MEASUREMENT_ANGLE,
        suggested_display_precision=0,
        value_fn=lambda d: d.meteo.wind_direction if d.meteo else None,
        attrs_fn=lambda d: (
            {
                "kierunek": wind_degrees_to_name(d.meteo.wind_direction),
                "stacja": d.meteo.station_name,
                "czas_pomiaru": d.meteo.wind_direction_time,
            }
            if d.meteo
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="meteo_precipitation_10min",
        translation_key="meteo_precipitation_10min",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.meteo.precipitation_10min if d.meteo else None,
        attrs_fn=lambda d: (
            {
                "stacja_opadowa": d.meteo.rain_station_name,
                "odleglosc_km": d.meteo.rain_station_distance_km,
                "czas_pomiaru": d.meteo.precipitation_10min_time,
            }
            if d.meteo
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="meteo_station_distance",
        translation_key="meteo_station_distance",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
        value_fn=lambda d: d.meteo.distance_km if d.meteo else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.meteo.station_name,
                "kod_stacji": d.meteo.station_id,
                "wysokosc_npm": d.meteo.elevation_m,
            }
            if d.meteo
            else None
        ),
    ),
)

SYNOP_SENSORS: tuple[ImgwHomeSensorDescription, ...] = (
    ImgwHomeSensorDescription(
        key="synop_pressure",
        translation_key="synop_pressure",
        device_class=SensorDeviceClass.ATMOSPHERIC_PRESSURE,
        native_unit_of_measurement=UnitOfPressure.HPA,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.synop.pressure if d.synop else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.synop.station_name,
                "id_stacji": d.synop.station_id,
                "odleglosc_km": d.synop.distance_km,
                "data_pomiaru": d.synop.measurement_date,
                "godzina_pomiaru": d.synop.measurement_hour,
            }
            if d.synop
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="synop_precipitation_sum",
        translation_key="synop_precipitation_sum",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=1,
        value_fn=lambda d: d.synop.precipitation_sum if d.synop else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.synop.station_name,
                "data_pomiaru": d.synop.measurement_date,
                "godzina_pomiaru": d.synop.measurement_hour,
            }
            if d.synop
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="synop_temperature",
        translation_key="synop_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.synop.temperature if d.synop else None,
        attrs_fn=lambda d: (
            {"stacja": d.synop.station_name, "odleglosc_km": d.synop.distance_km}
            if d.synop
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="synop_humidity",
        translation_key="synop_humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.synop.humidity if d.synop else None,
    ),
    ImgwHomeSensorDescription(
        key="synop_wind_speed",
        translation_key="synop_wind_speed",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.synop.wind_speed if d.synop else None,
    ),
    ImgwHomeSensorDescription(
        key="synop_wind_direction",
        translation_key="synop_wind_direction",
        device_class=SensorDeviceClass.WIND_DIRECTION,
        native_unit_of_measurement=DEGREE,
        state_class=SensorStateClass.MEASUREMENT_ANGLE,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.synop.wind_direction if d.synop else None,
        attrs_fn=lambda d: (
            {"kierunek": wind_degrees_to_name(d.synop.wind_direction)}
            if d.synop
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="synop_station_distance",
        translation_key="synop_station_distance",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
        value_fn=lambda d: d.synop.distance_km if d.synop else None,
        attrs_fn=lambda d: (
            {"stacja": d.synop.station_name, "id_stacji": d.synop.station_id}
            if d.synop
            else None
        ),
    ),
)

WARNING_METEO_SENSORS: tuple[ImgwHomeSensorDescription, ...] = (
    ImgwHomeSensorDescription(
        key="warning_meteo",
        translation_key="warning_meteo",
        value_fn=lambda d: d.warning_meteo.event,
        attrs_fn=lambda d: {
            "aktywne": d.warning_meteo.active,
            "stopien": d.warning_meteo.level,
            "prawdopodobienstwo": d.warning_meteo.probability,
            "obowiazuje_od": d.warning_meteo.valid_from,
            "obowiazuje_do": d.warning_meteo.valid_to,
            "tresc": d.warning_meteo.description,
            "komentarz": d.warning_meteo.comment,
            "biuro": d.warning_meteo.office,
            "teryt": d.teryt,
            "wojewodztwo": d.voivodeship,
            "wszystkie_ostrzezenia": d.warning_meteo.all_warnings,
        },
    ),
    ImgwHomeSensorDescription(
        key="warning_meteo_level",
        translation_key="warning_meteo_level",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.warning_meteo.level,
    ),
)

HYDRO_SENSORS: tuple[ImgwHomeSensorDescription, ...] = (
    ImgwHomeSensorDescription(
        key="hydro_water_level",
        translation_key="hydro_water_level",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.hydro.water_level if d.hydro else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.hydro.station_name,
                "id_stacji": d.hydro.station_id,
                "rzeka": d.hydro.river,
                "wojewodztwo": d.hydro.voivodeship,
                "odleglosc_km": d.hydro.distance_km,
                "stan_ostrzegawczy_cm": d.hydro.warning_level,
                "stan_alarmowy_cm": d.hydro.alarm_level,
                "status": d.hydro.level_status,
                "czas_pomiaru": d.hydro.water_level_time,
            }
            if d.hydro
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="hydro_water_level_status",
        translation_key="hydro_water_level_status",
        device_class=SensorDeviceClass.ENUM,
        options=["normal", "warning", "alarm", "unknown"],
        value_fn=lambda d: d.hydro.level_status if d.hydro else "unknown",
        attrs_fn=lambda d: (
            {
                "stacja": d.hydro.station_name,
                "rzeka": d.hydro.river,
                "stan_wody_cm": d.hydro.water_level,
                "stan_ostrzegawczy_cm": d.hydro.warning_level,
                "stan_alarmowy_cm": d.hydro.alarm_level,
            }
            if d.hydro
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="hydro_water_flow",
        translation_key="hydro_water_flow",
        native_unit_of_measurement=UnitOfVolumeFlowRate.CUBIC_METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda d: d.hydro.water_flow if d.hydro else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.hydro.station_name,
                "rzeka": d.hydro.river,
                "czas_pomiaru": d.hydro.water_flow_time,
            }
            if d.hydro
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="hydro_water_temperature",
        translation_key="hydro_water_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.hydro.water_temperature if d.hydro else None,
        attrs_fn=lambda d: (
            {
                "stacja": d.hydro.station_name,
                "rzeka": d.hydro.river,
                "czas_pomiaru": d.hydro.water_temperature_time,
            }
            if d.hydro
            else None
        ),
    ),
    ImgwHomeSensorDescription(
        key="hydro_ice_phenomenon",
        translation_key="hydro_ice_phenomenon",
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.hydro.ice_phenomenon if d.hydro else None,
    ),
    ImgwHomeSensorDescription(
        key="hydro_overgrowth_phenomenon",
        translation_key="hydro_overgrowth_phenomenon",
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.hydro.overgrowth_phenomenon if d.hydro else None,
    ),
    ImgwHomeSensorDescription(
        key="warning_hydro",
        translation_key="warning_hydro",
        value_fn=lambda d: d.warning_hydro.event,
        attrs_fn=lambda d: {
            "aktywne": d.warning_hydro.active,
            "stopien": d.warning_hydro.level,
            "prawdopodobienstwo": d.warning_hydro.probability,
            "obowiazuje_od": d.warning_hydro.valid_from,
            "obowiazuje_do": d.warning_hydro.valid_to,
            "przebieg": d.warning_hydro.description,
            "komentarz": d.warning_hydro.comment,
            "biuro": d.warning_hydro.office,
            "wojewodztwo": d.voivodeship,
            "wszystkie_ostrzezenia": d.warning_hydro.all_warnings,
        },
    ),
    ImgwHomeSensorDescription(
        key="warning_hydro_level",
        translation_key="warning_hydro_level",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.warning_hydro.level,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ImgwHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up all IMGW-PIB Home sensor entities."""
    coordinator = entry.runtime_data.coordinator
    descriptions: list[ImgwHomeSensorDescription] = [
        *METEO_SENSORS,
        *SYNOP_SENSORS,
        *WARNING_METEO_SENSORS,
    ]
    if coordinator.client.include_hydro:
        descriptions.extend(HYDRO_SENSORS)

    async_add_entities(
        ImgwHomeSensorEntity(coordinator, description) for description in descriptions
    )


class ImgwHomeSensorEntity(ImgwHomeEntity, SensorEntity):
    """Representation of an IMGW-PIB Home sensor."""

    entity_description: ImgwHomeSensorDescription

    def __init__(
        self,
        coordinator: ImgwHomeCoordinator,
        description: ImgwHomeSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = (
            f"{coordinator.config_entry.entry_id}_{description.key}"
        )

    @property
    def native_value(self) -> StateType:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return additional state attributes."""
        if self.entity_description.attrs_fn:
            return self.entity_description.attrs_fn(self.coordinator.data)
        return None

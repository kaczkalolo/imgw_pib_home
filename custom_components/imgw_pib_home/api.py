"""Async API client for IMGW-PIB public APIs, forecasts, and radar rendering."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
from io import BytesIO
import logging
import math
from typing import Any

from aiohttp import ClientError, ClientSession

from .const import (
    IMGW_BW_TILE_URL,
    IMGW_HYDRO_URL,
    IMGW_METEO_URL,
    IMGW_RADAR_CMAX_LIST_URL,
    IMGW_RADAR_LAT_MAX,
    IMGW_RADAR_LAT_MIN,
    IMGW_RADAR_LON_MAX,
    IMGW_RADAR_LON_MIN,
    IMGW_SYNOP_URL,
    IMGW_WARNINGS_HYDRO_URL,
    IMGW_WARNINGS_METEO_URL,
    MAX_RADAR_ZOOM,
    MIN_RADAR_ZOOM,
    NO_WARNING,
    NOMINATIM_REVERSE_URL,
    OPEN_METEO_URL,
    SYNOP_STATIONS_COORDS,
    VOIVODESHIP_TERYT_PREFIX,
    wmo_code_to_condition,
)

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = 20
USER_AGENT = "HomeAssistant-IMGW-PIB-Home/1.0"


class ImgwApiError(Exception):
    """Exception raised for IMGW API errors."""


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    radius = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _to_float(value: Any) -> float | None:
    """Safely convert API string/number to float."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def _to_int(value: Any) -> int | None:
    """Safely convert API string/number to int."""
    if value is None or value == "":
        return None
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return None


def _latlon_to_tile_float(lat: float, lon: float, zoom: int) -> tuple[float, float]:
    """Convert geographic lat/lon to fractional Slippy Map tile coordinates."""
    lat_rad = math.radians(lat)
    n = 2.0**zoom
    xtile = (lon + 180.0) / 360.0 * n
    ytile = (
        (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi)
        / 2.0
        * n
    )
    return xtile, ytile


@dataclass
class MeteoStationData:
    """Data from nearest IMGW automatic meteorological station."""

    station_id: str
    station_name: str
    distance_km: float
    lat: float
    lon: float
    elevation_m: float | None = None
    temperature: float | None = None
    temperature_time: str | None = None
    ground_temperature: float | None = None
    ground_temperature_time: str | None = None
    humidity: float | None = None
    humidity_time: str | None = None
    wind_speed: float | None = None
    wind_speed_time: str | None = None
    wind_max: float | None = None
    wind_max_time: str | None = None
    wind_gust_10min: float | None = None
    wind_gust_10min_time: str | None = None
    wind_direction: float | None = None
    wind_direction_time: str | None = None
    precipitation_10min: float | None = None
    precipitation_10min_time: str | None = None
    rain_station_name: str | None = None
    rain_station_distance_km: float | None = None


@dataclass
class SynopStationData:
    """Data from nearest IMGW synoptic station."""

    station_id: str
    station_name: str
    distance_km: float
    measurement_date: str | None = None
    measurement_hour: str | None = None
    temperature: float | None = None
    wind_speed: float | None = None
    wind_direction: float | None = None
    humidity: float | None = None
    precipitation_sum: float | None = None
    pressure: float | None = None


@dataclass
class HydroStationData:
    """Data from nearest IMGW hydrological station."""

    station_id: str
    station_name: str
    river: str | None
    voivodeship: str | None
    distance_km: float
    water_level: float | None = None
    water_level_time: str | None = None
    warning_level: float | None = None
    alarm_level: float | None = None
    water_flow: float | None = None
    water_flow_time: str | None = None
    water_temperature: float | None = None
    water_temperature_time: str | None = None
    ice_phenomenon: int | None = None
    overgrowth_phenomenon: int | None = None

    @property
    def level_status(self) -> str:
        """Return water level status relative to warning/alarm thresholds."""
        if self.water_level is None:
            return "unknown"
        if self.alarm_level is not None and self.water_level >= self.alarm_level:
            return "alarm"
        if self.warning_level is not None and self.water_level >= self.warning_level:
            return "warning"
        return "normal"


@dataclass
class WarningSummary:
    """Summary of active IMGW warnings for the configured location."""

    active: bool = False
    event: str = NO_WARNING
    level: int = 0
    probability: int | None = None
    valid_from: str | None = None
    valid_to: str | None = None
    description: str | None = None
    comment: str | None = None
    office: str | None = None
    all_warnings: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ForecastData:
    """Point forecast and current condition for exact (lat, lon)."""

    condition: str | None = None
    apparent_temperature: float | None = None
    cloud_coverage: float | None = None
    uv_index: float | None = None
    is_day: bool = True
    hourly: list[dict[str, Any]] = field(default_factory=list)
    daily: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ImgwHomeData:
    """Aggregated data returned by the coordinator."""

    latitude: float
    longitude: float
    teryt: str | None = None
    voivodeship: str | None = None
    county: str | None = None
    meteo: MeteoStationData | None = None
    synop: SynopStationData | None = None
    hydro: HydroStationData | None = None
    warning_meteo: WarningSummary = field(default_factory=WarningSummary)
    warning_hydro: WarningSummary = field(default_factory=WarningSummary)
    forecast: ForecastData | None = None
    last_updated: datetime = field(default_factory=lambda: datetime.now(UTC))


class ImgwHomeApiClient:
    """Client for IMGW-PIB public API, Open-Meteo forecasts, and radar maps."""

    def __init__(
        self,
        session: ClientSession,
        latitude: float,
        longitude: float,
        teryt: str | None = None,
        include_hydro: bool = True,
        include_forecast: bool = True,
    ) -> None:
        """Initialize the API client."""
        self._session = session
        self.latitude = latitude
        self.longitude = longitude
        self.teryt = teryt.strip() if teryt else None
        self.include_hydro = include_hydro
        self.include_forecast = include_forecast
        self._cached_voivodeship: str | None = None
        self._cached_county: str | None = None

    async def _get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        """Perform HTTP GET and parse JSON response."""
        headers = {"User-Agent": USER_AGENT}
        async with self._session.get(
            url, params=params, headers=headers, timeout=REQUEST_TIMEOUT
        ) as resp:
            resp.raise_for_status()
            return await resp.json(content_type=None)

    async def _get_bytes(self, url: str) -> bytes | None:
        """Perform HTTP GET and return raw bytes (or None on non-200)."""
        headers = {"User-Agent": USER_AGENT}
        try:
            async with self._session.get(
                url, headers=headers, timeout=REQUEST_TIMEOUT
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.read()
        except (ClientError, TimeoutError):
            return None

    async def async_reverse_geocode(self) -> tuple[str | None, str | None, str | None]:
        """Resolve (lat, lon) to (place_name, county, voivodeship) via Nominatim."""
        try:
            data = await self._get_json(
                NOMINATIM_REVERSE_URL,
                params={
                    "lat": f"{self.latitude:.6f}",
                    "lon": f"{self.longitude:.6f}",
                    "format": "json",
                    "accept-language": "pl",
                    "zoom": "10",
                },
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Reverse geocoding failed: %s", err)
            return None, None, None

        address = data.get("address", {}) if isinstance(data, dict) else {}
        place = (
            address.get("city")
            or address.get("town")
            or address.get("village")
            or address.get("municipality")
        )
        county = address.get("county")
        state = address.get("state")
        if state:
            state = state.lower().replace("województwo ", "").strip()
        return place, county, state

    async def async_fetch_all(self) -> ImgwHomeData:
        """Fetch all IMGW-PIB data and optional forecasts for (lat, lon)."""
        tasks: dict[str, Any] = {
            "meteo": self._get_json(IMGW_METEO_URL),
            "synop": self._get_json(IMGW_SYNOP_URL),
            "warnings_meteo": self._get_json(IMGW_WARNINGS_METEO_URL),
        }
        if self.include_hydro:
            tasks["hydro"] = self._get_json(IMGW_HYDRO_URL)
            tasks["warnings_hydro"] = self._get_json(IMGW_WARNINGS_HYDRO_URL)
        if self.include_forecast:
            tasks["forecast"] = self._async_fetch_open_meteo()

        keys = list(tasks.keys())
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        raw: dict[str, Any] = {}
        for key, res in zip(keys, results, strict=True):
            if isinstance(res, Exception):
                _LOGGER.warning("Error fetching IMGW/forecast '%s': %s", key, res)
                raw[key] = None
            else:
                raw[key] = res

        if raw.get("meteo") is None and raw.get("synop") is None:
            raise ImgwApiError(
                "Nie udało się pobrać danych ze stacji IMGW-PIB (meteo i synop)."
            )

        meteo_data = self._extract_nearest_meteo(raw.get("meteo"))
        synop_data = self._extract_nearest_synop(raw.get("synop"))
        hydro_data = (
            self._extract_nearest_hydro(raw.get("hydro"))
            if self.include_hydro
            else None
        )

        # Determine voivodeship (from nearest hydro station or Nominatim cache)
        voivodeship = (
            hydro_data.voivodeship.lower().strip()
            if hydro_data and hydro_data.voivodeship
            else self._cached_voivodeship
        )
        if not voivodeship:
            _, county, state = await self.async_reverse_geocode()
            self._cached_voivodeship = state
            self._cached_county = county
            voivodeship = state

        warning_meteo = self._extract_meteo_warnings(
            raw.get("warnings_meteo"), self.teryt, voivodeship
        )
        warning_hydro = (
            self._extract_hydro_warnings(raw.get("warnings_hydro"), voivodeship)
            if self.include_hydro
            else WarningSummary()
        )
        forecast_data = (
            self._parse_open_meteo(raw.get("forecast"))
            if self.include_forecast
            else None
        )

        return ImgwHomeData(
            latitude=self.latitude,
            longitude=self.longitude,
            teryt=self.teryt,
            voivodeship=voivodeship,
            county=self._cached_county,
            meteo=meteo_data,
            synop=synop_data,
            hydro=hydro_data,
            warning_meteo=warning_meteo,
            warning_hydro=warning_hydro,
            forecast=forecast_data,
            last_updated=datetime.now(UTC),
        )

    def _extract_nearest_meteo(
        self, stations: list[dict[str, Any]] | None
    ) -> MeteoStationData | None:
        """Find nearest full automatic meteo station and nearest rain gauge."""
        if not isinstance(stations, list) or not stations:
            return None

        best_full: tuple[float, dict[str, Any]] | None = None
        best_rain: tuple[float, dict[str, Any]] | None = None

        for st in stations:
            lat = _to_float(st.get("lat"))
            lon = _to_float(st.get("lon"))
            if lat is None or lon is None:
                continue
            dist = haversine_km(self.latitude, self.longitude, lat, lon)

            if st.get("temperatura_powietrza") is not None:
                if best_full is None or dist < best_full[0]:
                    best_full = (dist, st)

            if st.get("opad_10min") is not None:
                if best_rain is None or dist < best_rain[0]:
                    best_rain = (dist, st)

        chosen = best_full or best_rain
        if chosen is None:
            return None

        dist, st = chosen
        precip = _to_float(st.get("opad_10min"))
        precip_time = st.get("opad_10min_data")
        rain_name = st.get("nazwa_stacji")
        rain_dist = round(dist, 1)

        # If a dedicated rain gauge is significantly closer, use its 10-min precipitation
        if best_rain is not None and best_rain[0] < dist:
            rain_dist = round(best_rain[0], 1)
            rain_st = best_rain[1]
            precip = _to_float(rain_st.get("opad_10min"))
            precip_time = rain_st.get("opad_10min_data")
            rain_name = rain_st.get("nazwa_stacji")

        return MeteoStationData(
            station_id=str(st.get("kod_stacji", "")),
            station_name=str(st.get("nazwa_stacji", "")).title(),
            distance_km=round(dist, 1),
            lat=float(st["lat"]),
            lon=float(st["lon"]),
            elevation_m=_to_float(st.get("wysokosc_npm")),
            temperature=_to_float(st.get("temperatura_powietrza")),
            temperature_time=st.get("temperatura_powietrza_data"),
            ground_temperature=_to_float(st.get("temperatura_gruntu")),
            ground_temperature_time=st.get("temperatura_gruntu_data"),
            humidity=_to_float(st.get("wilgotnosc_wzgledna")),
            humidity_time=st.get("wilgotnosc_wzgledna_data"),
            wind_speed=_to_float(st.get("wiatr_srednia_predkosc")),
            wind_speed_time=st.get("wiatr_srednia_predkosc_data"),
            wind_max=_to_float(st.get("wiatr_predkosc_maksymalna")),
            wind_max_time=st.get("wiatr_predkosc_maksymalna_data"),
            wind_gust_10min=_to_float(st.get("wiatr_poryw_10min")),
            wind_gust_10min_time=st.get("wiatr_poryw_10min_data"),
            wind_direction=_to_float(st.get("wiatr_kierunek")),
            wind_direction_time=st.get("wiatr_kierunek_data"),
            precipitation_10min=precip,
            precipitation_10min_time=precip_time,
            rain_station_name=str(rain_name).title() if rain_name else None,
            rain_station_distance_km=rain_dist,
        )

    def _extract_nearest_synop(
        self, stations: list[dict[str, Any]] | None
    ) -> SynopStationData | None:
        """Find nearest synoptic station using official coordinates."""
        if not isinstance(stations, list) or not stations:
            return None

        best: tuple[float, dict[str, Any]] | None = None
        for st in stations:
            sid = str(st.get("id_stacji", ""))
            coords = SYNOP_STATIONS_COORDS.get(sid)
            if not coords:
                continue
            dist = haversine_km(self.latitude, self.longitude, coords[1], coords[2])
            if best is None or dist < best[0]:
                best = (dist, st)

        if best is None:
            return None

        dist, st = best
        return SynopStationData(
            station_id=str(st.get("id_stacji", "")),
            station_name=str(st.get("stacja", "")),
            distance_km=round(dist, 1),
            measurement_date=st.get("data_pomiaru"),
            measurement_hour=st.get("godzina_pomiaru"),
            temperature=_to_float(st.get("temperatura")),
            wind_speed=_to_float(st.get("predkosc_wiatru")),
            wind_direction=_to_float(st.get("kierunek_wiatru")),
            humidity=_to_float(st.get("wilgotnosc_wzgledna")),
            precipitation_sum=_to_float(st.get("suma_opadu")),
            pressure=_to_float(st.get("cisnienie")),
        )

    def _extract_nearest_hydro(
        self, stations: list[dict[str, Any]] | None
    ) -> HydroStationData | None:
        """Find nearest hydrological station with valid water level."""
        if not isinstance(stations, list) or not stations:
            return None

        best: tuple[float, dict[str, Any]] | None = None
        for st in stations:
            lat = _to_float(st.get("lat"))
            lon = _to_float(st.get("lon"))
            if lat is None or lon is None or st.get("stan_wody") is None:
                continue
            dist = haversine_km(self.latitude, self.longitude, lat, lon)
            if best is None or dist < best[0]:
                best = (dist, st)

        if best is None:
            return None

        dist, st = best
        return HydroStationData(
            station_id=str(st.get("id_stacji", "")),
            station_name=str(st.get("stacja", "")),
            river=st.get("rzeka"),
            voivodeship=st.get("wojewodztwo"),
            distance_km=round(dist, 1),
            water_level=_to_float(st.get("stan_wody")),
            water_level_time=st.get("stan_wody_data_pomiaru"),
            warning_level=_to_float(st.get("stan_ostrzegawczy")),
            alarm_level=_to_float(st.get("stan_alarmowy")),
            water_flow=_to_float(st.get("przeplyw")),
            water_flow_time=st.get("przeplyw_data"),
            water_temperature=_to_float(st.get("temperatura_wody")),
            water_temperature_time=st.get("temperatura_wody_data_pomiaru"),
            ice_phenomenon=_to_int(st.get("zjawisko_lodowe")),
            overgrowth_phenomenon=_to_int(st.get("zjawisko_zarastania")),
        )

    def _extract_meteo_warnings(
        self,
        warnings: list[dict[str, Any]] | None,
        teryt: str | None,
        voivodeship: str | None,
    ) -> WarningSummary:
        """Filter meteorological warnings by 4-digit TERYT or 2-digit voivodeship prefix."""
        if not isinstance(warnings, list) or not warnings:
            return WarningSummary()

        prefix = None
        if teryt and len(teryt) >= 4:
            prefix = teryt[:4]
        elif voivodeship:
            prefix = VOIVODESHIP_TERYT_PREFIX.get(voivodeship.lower().strip())

        matched: list[dict[str, Any]] = []
        for warn in warnings:
            if not isinstance(warn, dict):
                continue
            teryts = warn.get("teryt") or []
            if not isinstance(teryts, list):
                continue
            if prefix is None:
                continue
            if any(str(t).startswith(prefix) for t in teryts):
                matched.append(warn)

        if not matched:
            return WarningSummary()

        # Pick highest severity warning as primary
        matched.sort(key=lambda w: _to_int(w.get("stopien")) or 0, reverse=True)
        top = matched[0]
        return WarningSummary(
            active=True,
            event=str(top.get("nazwa_zdarzenia") or "Ostrzeżenie meteo"),
            level=max(0, _to_int(top.get("stopien")) or 0),
            probability=_to_int(top.get("prawdopodobienstwo")),
            valid_from=top.get("obowiazuje_od"),
            valid_to=top.get("obowiazuje_do"),
            description=top.get("tresc"),
            comment=top.get("komentarz"),
            office=top.get("biuro"),
            all_warnings=[
                {
                    "zdarzenie": w.get("nazwa_zdarzenia"),
                    "stopien": _to_int(w.get("stopien")),
                    "prawdopodobienstwo": _to_int(w.get("prawdopodobienstwo")),
                    "od": w.get("obowiazuje_od"),
                    "do": w.get("obowiazuje_do"),
                    "tresc": w.get("tresc"),
                }
                for w in matched
            ],
        )

    def _extract_hydro_warnings(
        self,
        warnings: list[dict[str, Any]] | None,
        voivodeship: str | None,
    ) -> WarningSummary:
        """Filter hydrological warnings by voivodeship."""
        if not isinstance(warnings, list) or not warnings or not voivodeship:
            return WarningSummary()

        voiv_norm = voivodeship.lower().strip()
        matched: list[dict[str, Any]] = []
        for warn in warnings:
            if not isinstance(warn, dict):
                continue
            areas = warn.get("obszary") or []
            if any(
                isinstance(a, dict)
                and str(a.get("wojewodztwo", "")).lower().strip() == voiv_norm
                for a in areas
            ):
                matched.append(warn)

        if not matched:
            return WarningSummary()

        matched.sort(
            key=lambda w: _to_int(w.get("stopień") or w.get("stopien")) or 0,
            reverse=True,
        )
        top = matched[0]
        raw_level = _to_int(top.get("stopień") or top.get("stopien"))
        # IMGW uses -1 for hydrological drought (susza hydrologiczna)
        level = 1 if raw_level == -1 else max(0, raw_level or 0)
        return WarningSummary(
            active=True,
            event=str(top.get("zdarzenie") or "Ostrzeżenie hydrologiczne"),
            level=level,
            probability=_to_int(top.get("prawdopodobienstwo")),
            valid_from=top.get("data_od"),
            valid_to=top.get("data_do"),
            description=top.get("przebieg"),
            comment=top.get("komentarz"),
            office=top.get("biuro"),
            all_warnings=[
                {
                    "zdarzenie": w.get("zdarzenie"),
                    "stopien": _to_int(w.get("stopień") or w.get("stopien")),
                    "prawdopodobienstwo": _to_int(w.get("prawdopodobienstwo")),
                    "od": w.get("data_od"),
                    "do": w.get("data_do"),
                    "przebieg": w.get("przebieg"),
                }
                for w in matched
            ],
        )

    async def _async_fetch_open_meteo(self) -> dict[str, Any]:
        """Fetch exact point forecast from Open-Meteo (ICON/ECMWF blend for Poland)."""
        params = {
            "latitude": f"{self.latitude:.6f}",
            "longitude": f"{self.longitude:.6f}",
            "current": (
                "weather_code,apparent_temperature,cloud_cover,is_day,uv_index"
            ),
            "hourly": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "precipitation,weather_code,pressure_msl,cloud_cover,"
                "wind_speed_10m,wind_direction_10m,wind_gusts_10m,is_day"
            ),
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_sum,precipitation_probability_max,"
                "wind_speed_10m_max,wind_gusts_10m_max,wind_direction_10m_dominant,"
                "uv_index_max"
            ),
            "wind_speed_unit": "ms",
            "timezone": "auto",
            "forecast_days": "7",
        }
        return await self._get_json(OPEN_METEO_URL, params=params)

    def _parse_open_meteo(self, data: dict[str, Any] | None) -> ForecastData | None:
        """Parse Open-Meteo response into ForecastData."""
        if not isinstance(data, dict):
            return None

        current = data.get("current") or {}
        is_day = bool(current.get("is_day", 1))
        condition = wmo_code_to_condition(current.get("weather_code"), is_day=is_day)

        hourly_list: list[dict[str, Any]] = []
        hourly = data.get("hourly") or {}
        h_times = hourly.get("time") or []
        for idx, ts in enumerate(h_times[:48]):
            h_is_day = bool((hourly.get("is_day") or [1] * len(h_times))[idx])
            wmo = (hourly.get("weather_code") or [None] * len(h_times))[idx]
            hourly_list.append(
                {
                    "datetime": ts,
                    "condition": wmo_code_to_condition(wmo, is_day=h_is_day),
                    "native_temperature": _safe_idx(hourly.get("temperature_2m"), idx),
                    "native_apparent_temperature": _safe_idx(
                        hourly.get("apparent_temperature"), idx
                    ),
                    "humidity": _safe_idx(hourly.get("relative_humidity_2m"), idx),
                    "native_pressure": _safe_idx(hourly.get("pressure_msl"), idx),
                    "native_precipitation": _safe_idx(hourly.get("precipitation"), idx),
                    "cloud_coverage": _safe_idx(hourly.get("cloud_cover"), idx),
                    "native_wind_speed": _safe_idx(hourly.get("wind_speed_10m"), idx),
                    "native_wind_gust_speed": _safe_idx(
                        hourly.get("wind_gusts_10m"), idx
                    ),
                    "wind_bearing": _safe_idx(hourly.get("wind_direction_10m"), idx),
                }
            )

        daily_list: list[dict[str, Any]] = []
        daily = data.get("daily") or {}
        d_times = daily.get("time") or []
        for idx, ts in enumerate(d_times):
            wmo = (daily.get("weather_code") or [None] * len(d_times))[idx]
            daily_list.append(
                {
                    "datetime": ts,
                    "condition": wmo_code_to_condition(wmo, is_day=True),
                    "native_temperature": _safe_idx(
                        daily.get("temperature_2m_max"), idx
                    ),
                    "native_templow": _safe_idx(daily.get("temperature_2m_min"), idx),
                    "native_precipitation": _safe_idx(
                        daily.get("precipitation_sum"), idx
                    ),
                    "precipitation_probability": _safe_idx(
                        daily.get("precipitation_probability_max"), idx
                    ),
                    "native_wind_speed": _safe_idx(
                        daily.get("wind_speed_10m_max"), idx
                    ),
                    "native_wind_gust_speed": _safe_idx(
                        daily.get("wind_gusts_10m_max"), idx
                    ),
                    "wind_bearing": _safe_idx(
                        daily.get("wind_direction_10m_dominant"), idx
                    ),
                    "uv_index": _safe_idx(daily.get("uv_index_max"), idx),
                }
            )

        return ForecastData(
            condition=condition,
            apparent_temperature=_to_float(current.get("apparent_temperature")),
            cloud_coverage=_to_float(current.get("cloud_cover")),
            uv_index=_to_float(current.get("uv_index")),
            is_day=is_day,
            hourly=hourly_list,
            daily=daily_list,
        )

    async def async_fetch_radar_map(self, zoom: int = 8) -> bytes | None:
        """Fetch official IMGW BW basemap + POLRAD CMAX radar PNG centered on Home."""
        zoom = max(MIN_RADAR_ZOOM, min(MAX_RADAR_ZOOM, int(zoom)))
        cmax_url: str | None = None
        radar_time_str = ""

        try:
            meta = await self._get_json(IMGW_RADAR_CMAX_LIST_URL)
            if isinstance(meta, dict):
                items = (meta.get("cmax") or {}).get("list") or []
                if items:
                    latest = items[-1]
                    raw_url = latest.get("url")
                    if raw_url:
                        cmax_url = str(raw_url).replace("http://", "https://")
                    ts = latest.get("date")
                    if ts:
                        dt = datetime.fromtimestamp(int(ts), tz=UTC)
                        radar_time_str = dt.strftime("%Y-%m-%d %H:%M UTC")
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not fetch IMGW CMAX radar metadata: %s", err)

        fx, fy = _latlon_to_tile_float(self.latitude, self.longitude, zoom)
        cx, cy = int(fx), int(fy)

        # Fetch 3x3 grid of IMGW black-and-white basemap tiles centered on Home
        offsets = [
            (-1, -1), (0, -1), (1, -1),
            (-1, 0), (0, 0), (1, 0),
            (-1, 1), (0, 1), (1, 1),
        ]
        subdomains = ("a", "b", "c")
        base_tasks = [
            self._get_bytes(
                IMGW_BW_TILE_URL.format(
                    s=subdomains[idx % len(subdomains)],
                    z=zoom,
                    x=cx + dx,
                    y=cy + dy,
                )
            )
            for idx, (dx, dy) in enumerate(offsets)
        ]
        cmax_task = (
            self._get_bytes(cmax_url) if cmax_url else asyncio.sleep(0, result=None)
        )

        base_tiles, cmax_bytes = await asyncio.gather(
            asyncio.gather(*base_tasks),
            cmax_task,
        )

        # Exact pixel offset of Home inside the 768x768 (3x3 * 256) canvas
        home_px_x = int((1.0 + (fx - cx)) * 256)
        home_px_y = int((1.0 + (fy - cy)) * 256)

        return await asyncio.to_thread(
            _compose_imgw_cmax_png,
            list(base_tiles),
            cmax_bytes,
            offsets,
            cx,
            cy,
            zoom,
            (home_px_x, home_px_y),
            f"IMGW-PIB Radar CMAX | {radar_time_str or 'live'}",
        )


def _safe_idx(seq: list[Any] | None, idx: int) -> Any:
    """Safely index a list."""
    if not seq or idx >= len(seq):
        return None
    return seq[idx]


def _compose_imgw_cmax_png(
    base_tiles: list[bytes | None],
    cmax_bytes: bytes | None,
    offsets: list[tuple[int, int]],
    cx: int,
    cy: int,
    zoom: int,
    home_xy: tuple[int, int],
    label: str,
) -> bytes | None:
    """Composite 3x3 IMGW BW basemap + EPSG:3857 POLRAD CMAX radar PNG."""
    try:
        from PIL import Image, ImageDraw  # noqa: PLC0415
    except ImportError:
        _LOGGER.warning("Pillow (PIL) is not installed; cannot render radar map")
        return None

    canvas = Image.new("RGBA", (768, 768), (242, 244, 247, 255))

    for (dx, dy), base_bytes in zip(offsets, base_tiles, strict=True):
        if base_bytes:
            try:
                tile_img = Image.open(BytesIO(base_bytes)).convert("RGBA")
                canvas.paste(tile_img, ((dx + 1) * 256, (dy + 1) * 256))
            except Exception:  # noqa: BLE001
                pass

    if cmax_bytes:
        try:
            rad_img = Image.open(BytesIO(cmax_bytes)).convert("RGBA")
            rad_w, rad_h = rad_img.size

            # Map IMGW EPSG:3857 radar bounds to Web Mercator world pixel coordinates
            rad_x_min, rad_y_max = _latlon_to_tile_float(
                IMGW_RADAR_LAT_MIN, IMGW_RADAR_LON_MIN, zoom
            )
            rad_x_max, rad_y_min = _latlon_to_tile_float(
                IMGW_RADAR_LAT_MAX, IMGW_RADAR_LON_MAX, zoom
            )
            rad_px_x0 = rad_x_min * 256.0
            rad_px_x1 = rad_x_max * 256.0
            rad_px_y0 = rad_y_min * 256.0
            rad_px_y1 = rad_y_max * 256.0

            canvas_px_x0 = (cx - 1) * 256.0
            canvas_px_x1 = (cx + 2) * 256.0
            canvas_px_y0 = (cy - 1) * 256.0
            canvas_px_y1 = (cy + 2) * 256.0

            u0 = (canvas_px_x0 - rad_px_x0) / (rad_px_x1 - rad_px_x0) * rad_w
            u1 = (canvas_px_x1 - rad_px_x0) / (rad_px_x1 - rad_px_x0) * rad_w
            v0 = (canvas_px_y0 - rad_px_y0) / (rad_px_y1 - rad_px_y0) * rad_h
            v1 = (canvas_px_y1 - rad_px_y0) / (rad_px_y1 - rad_px_y0) * rad_h

            # Keep sharp radar pixels (matching meteo.imgw.pl/dyn lyr_noresampling)
            projected = rad_img.transform(
                (768, 768),
                Image.Transform.EXTENT,
                (u0, v0, u1, v1),
                resample=Image.Resampling.NEAREST,
            )
            r, g, b, a = projected.split()
            a = a.point(lambda v: int(v * 0.80))
            projected = Image.merge("RGBA", (r, g, b, a))
            canvas.alpha_composite(projected)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Failed to composite IMGW CMAX radar overlay: %s", err)

    draw = ImageDraw.Draw(canvas, "RGBA")
    hx, hy = home_xy
    draw.ellipse(
        (hx - 14, hy - 14, hx + 14, hy + 14),
        fill=(220, 38, 38, 55),
        outline=(220, 38, 38, 230),
        width=2,
    )
    draw.ellipse((hx - 7, hy - 7, hx + 7, hy + 7), fill=(255, 255, 255, 255))
    draw.ellipse((hx - 5, hy - 5, hx + 5, hy + 5), fill=(220, 38, 38, 255))

    # Bottom status bar (ASCII only for PIL default font compatibility)
    draw.rectangle((0, 740, 768, 768), fill=(15, 23, 42, 200))
    draw.text((12, 748), label, fill=(255, 255, 255, 245))

    out = BytesIO()
    canvas.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()

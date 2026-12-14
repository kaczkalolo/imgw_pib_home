"""Live verification script for IMGW-PIB Home API client & radar renderer."""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path
import sys
import types

# Load const.py and api.py directly without requiring homeassistant installed
BASE = Path(__file__).resolve().parent.parent / "custom_components" / "imgw_pib_home"

pkg = types.ModuleType("imgw_pib_home")
pkg.__path__ = [str(BASE)]
sys.modules["imgw_pib_home"] = pkg

for mod_name in ("const", "api"):
    spec = importlib.util.spec_from_file_location(
        f"imgw_pib_home.{mod_name}", BASE / f"{mod_name}.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"imgw_pib_home.{mod_name}"] = mod
    spec.loader.exec_module(mod)

from aiohttp import ClientSession  # noqa: E402
from imgw_pib_home.api import ImgwHomeApiClient  # noqa: E402


async def main() -> None:
    """Run live API test for user's coordinates (50.401527, 21.826477)."""
    lat, lon = 50.401527, 21.826477
    async with ClientSession() as session:
        client = ImgwHomeApiClient(
            session=session,
            latitude=lat,
            longitude=lon,
            include_hydro=True,
            include_forecast=True,
        )
        data = await client.async_fetch_all()
        print("=== IMGW-PIB Live Data Verification ===")
        print(f"Coords: ({data.latitude}, {data.longitude}), Voivodeship: {data.voivodeship}")
        if data.meteo:
            print(
                f"METEO: {data.meteo.station_name} ({data.meteo.distance_km} km) | "
                f"T={data.meteo.temperature}°C, T_grunt={data.meteo.ground_temperature}°C, "
                f"H={data.meteo.humidity}%, W={data.meteo.wind_speed} m/s, "
                f"Poryw={data.meteo.wind_gust_10min} m/s, Opad10m={data.meteo.precipitation_10min} mm "
                f"(deszczomierz: {data.meteo.rain_station_name}, {data.meteo.rain_station_distance_km} km)"
            )
        if data.synop:
            print(
                f"SYNOP: {data.synop.station_name} ({data.synop.distance_km} km) | "
                f"P={data.synop.pressure} hPa, T={data.synop.temperature}°C, "
                f"Opad_doba={data.synop.precipitation_sum} mm"
            )
        if data.hydro:
            print(
                f"HYDRO: {data.hydro.station_name} / {data.hydro.river} ({data.hydro.distance_km} km) | "
                f"Stan={data.hydro.water_level} cm ({data.hydro.level_status}), "
                f"Przeplyw={data.hydro.water_flow} m3/s"
            )
        print(
            f"WARN METEO: active={data.warning_meteo.active}, event={data.warning_meteo.event}, level={data.warning_meteo.level}"
        )
        print(
            f"WARN HYDRO: active={data.warning_hydro.active}, event={data.warning_hydro.event}, level={data.warning_hydro.level}"
        )
        if data.forecast:
            print(
                f"FORECAST: condition={data.forecast.condition}, feels_like={data.forecast.apparent_temperature}°C, "
                f"clouds={data.forecast.cloud_coverage}%, hourly={len(data.forecast.hourly)}, daily={len(data.forecast.daily)}"
            )

        radar_png = await client.async_fetch_radar_map(zoom=7)
        synop_png = await client.async_fetch_synoptic_map()
        print(
            f"RADAR PNG: {len(radar_png) if radar_png else 0} bytes, magic={radar_png[:8] if radar_png else None}"
        )
        print(
            f"SYNOPTIC MAP PNG: {len(synop_png) if synop_png else 0} bytes, magic={synop_png[:8] if synop_png else None}"
        )


if __name__ == "__main__":
    asyncio.run(main())

"""Constants for the IMGW-PIB Home Weather & Radar integration."""

from __future__ import annotations

import bisect
from datetime import timedelta

DOMAIN = "imgw_pib_home"

ATTRIBUTION = "Dane dostarczone przez IMGW-PIB (danepubliczne.imgw.pl)"
CONFIGURATION_URL = "https://meteo.imgw.pl/pogoda?lat={latitude}&lon={longitude}"

# Config keys
CONF_LOCATION_NAME = "location_name"
CONF_TERYT = "teryt"
CONF_INCLUDE_HYDRO = "include_hydro"
CONF_INCLUDE_FORECAST = "include_forecast"
CONF_RADAR_ZOOM = "radar_zoom"
CONF_UPDATE_INTERVAL = "update_interval"

# Defaults
DEFAULT_INCLUDE_HYDRO = True
DEFAULT_INCLUDE_FORECAST = True
DEFAULT_RADAR_ZOOM = 8
DEFAULT_UPDATE_INTERVAL = 10  # minutes

MIN_RADAR_ZOOM = 5
MAX_RADAR_ZOOM = 10

DEFAULT_SCAN_INTERVAL = timedelta(minutes=DEFAULT_UPDATE_INTERVAL)
RADAR_CACHE_SECONDS = 300

# Public IMGW-PIB API endpoints (https://danepubliczne.imgw.pl/pl/apiinfo)
IMGW_SYNOP_URL = "https://danepubliczne.imgw.pl/api/data/synop"
IMGW_METEO_URL = "https://danepubliczne.imgw.pl/api/data/meteo"
IMGW_HYDRO_URL = "https://danepubliczne.imgw.pl/api/data/hydro"
IMGW_WARNINGS_METEO_URL = "https://danepubliczne.imgw.pl/api/data/warningsmeteo"
IMGW_WARNINGS_HYDRO_URL = "https://danepubliczne.imgw.pl/api/data/warningshydro"

# Official IMGW-PIB dynamic map basemap (BW) & POLRAD CMAX radar overlay (EPSG:3857)
IMGW_RADAR_CMAX_LIST_URL = "https://meteo.imgw.pl/api/radars/v1/list/cmax"
IMGW_BW_TILE_URL = "https://osm{s}.imgw.pl/bw/{z}/{x}/{y}.png"
# Exact bounds from meteo.imgw.pl/dyn/js/config.js: [[south, west], [north, east]]
IMGW_RADAR_LAT_MIN = 48.1334
IMGW_RADAR_LON_MIN = 11.8129
IMGW_RADAR_LAT_MAX = 56.1865
IMGW_RADAR_LON_MAX = 25.1576

# Public Open-Meteo (for exact lat/lon forecast & condition icon)
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Nominatim reverse geocoding (for auto-detecting powiat / województwo)
NOMINATIM_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"

NO_WARNING = "Brak"

# Coordinates (lat, lon) for all 62 IMGW-PIB synoptic stations
SYNOP_STATIONS_COORDS: dict[str, tuple[str, float, float]] = {
    "12001": ("Platforma Petrobaltic", 55.4833, 18.1833),
    "12100": ("Kołobrzeg", 54.1583, 15.3889),
    "12105": ("Koszalin", 54.2044, 16.1553),
    "12115": ("Ustka", 54.5883, 16.8542),
    "12120": ("Łeba", 54.7536, 17.5347),
    "12125": ("Lębork", 54.5531, 17.7569),
    "12135": ("Hel", 54.6036, 18.8119),
    "12155": ("Gdańsk", 54.3997, 18.6978),
    "12160": ("Elbląg", 54.1619, 19.4314),
    "12185": ("Kętrzyn", 54.0672, 21.3667),
    "12195": ("Suwałki", 54.1308, 22.9489),
    "12200": ("Świnoujście", 53.9233, 14.2422),
    "12205": ("Szczecin", 53.3953, 14.6228),
    "12210": ("Resko", 53.7636, 15.3933),
    "12215": ("Szczecinek", 53.7178, 16.7467),
    "12230": ("Piła", 53.1306, 16.7472),
    "12235": ("Chojnice", 53.7153, 17.5325),
    "12250": ("Toruń", 53.0419, 18.5956),
    "12270": ("Mława", 53.1042, 20.3611),
    "12272": ("Olsztyn", 53.7686, 20.4214),
    "12280": ("Mikołajki", 53.7892, 21.5897),
    "12285": ("Ostrołęka", 53.0658, 21.5339),
    "12295": ("Białystok", 53.1072, 23.1622),
    "12300": ("Gorzów", 52.7411, 15.2772),
    "12310": ("Słubice", 52.3486, 14.6197),
    "12330": ("Poznań", 52.4167, 16.8347),
    "12345": ("Koło", 52.2000, 18.6667),
    "12360": ("Płock", 52.5883, 19.7258),
    "12375": ("Warszawa", 52.1628, 20.9611),
    "12385": ("Siedlce", 52.1811, 22.2447),
    "12399": ("Terespol", 52.0786, 23.6219),
    "12400": ("Zielona Góra", 51.9300, 15.5247),
    "12415": ("Legnica", 51.1925, 16.2078),
    "12418": ("Leszno", 51.8356, 16.5347),
    "12424": ("Wrocław", 51.1136, 16.8817),
    "12435": ("Kalisz", 51.7811, 18.0808),
    "12455": ("Wieluń", 51.2103, 18.5567),
    "12465": ("Łódź", 51.7183, 19.3872),
    "12469": ("Sulejów", 51.3533, 19.8664),
    "12488": ("Kozienice", 51.5647, 21.5436),
    "12495": ("Lublin", 51.2167, 22.4000),
    "12497": ("Włodawa", 51.5533, 23.5294),
    "12500": ("Jelenia Góra", 50.9003, 15.7889),
    "12510": ("Śnieżka", 50.7364, 15.7397),
    "12520": ("Kłodzko", 50.4369, 16.6142),
    "12530": ("Opole", 50.6269, 17.9689),
    "12540": ("Racibórz", 50.0611, 18.1908),
    "12550": ("Częstochowa", 50.8119, 19.0917),
    "12560": ("Katowice", 50.2406, 19.0328),
    "12566": ("Kraków", 50.0778, 19.7950),
    "12570": ("Kielce", 50.8106, 20.6922),
    "12575": ("Tarnów", 50.0256, 20.9419),
    "12580": ("Rzeszów", 50.1108, 22.0422),
    "12585": ("Sandomierz", 50.6967, 21.7158),
    "12595": ("Zamość", 50.6983, 23.2056),
    "12600": ("Bielsko-Biała", 49.8075, 19.0006),
    "12625": ("Zakopane", 49.2939, 19.9603),
    "12650": ("Kasprowy Wierch", 49.2325, 19.9819),
    "12660": ("Nowy Sącz", 49.6272, 20.6886),
    "12670": ("Krosno", 49.7067, 21.7692),
    "12690": ("Lesko", 49.4664, 22.3417),
    "12695": ("Przemyśl", 49.8042, 22.7719),
}

# Mapping of Polish voivodeship names (normalized lowercase) to 2-digit TERYT prefix
VOIVODESHIP_TERYT_PREFIX: dict[str, str] = {
    "dolnośląskie": "02",
    "kujawsko-pomorskie": "04",
    "lubelskie": "06",
    "lubuskie": "08",
    "łódzkie": "10",
    "małopolskie": "12",
    "mazowieckie": "14",
    "opolskie": "16",
    "podkarpackie": "18",
    "podlaskie": "20",
    "pomorskie": "22",
    "śląskie": "24",
    "świętokrzyskie": "26",
    "warmińsko-mazurskie": "28",
    "wielkopolskie": "30",
    "zachodniopomorskie": "32",
}

# WMO weather interpretation codes -> Home Assistant weather conditions
WMO_CODE_TO_HA_CONDITION: dict[int, str] = {
    0: "sunny",
    1: "partlycloudy",
    2: "partlycloudy",
    3: "cloudy",
    45: "fog",
    48: "fog",
    51: "rainy",
    53: "rainy",
    55: "rainy",
    56: "snowy-rainy",
    57: "snowy-rainy",
    61: "rainy",
    63: "rainy",
    65: "pouring",
    66: "snowy-rainy",
    67: "snowy-rainy",
    71: "snowy",
    73: "snowy",
    75: "snowy",
    77: "snowy",
    80: "rainy",
    81: "rainy",
    82: "pouring",
    85: "snowy",
    86: "snowy",
    95: "lightning-rainy",
    96: "hail",
    99: "hail",
}

_WIND_DEGREES = [
    0.0,
    11.25,
    33.75,
    56.25,
    78.75,
    101.25,
    123.75,
    146.25,
    168.75,
    191.25,
    213.75,
    236.25,
    258.75,
    281.25,
    303.75,
    326.25,
    348.75,
]
_WIND_NAMES = [
    "N",
    "NNE",
    "NE",
    "ENE",
    "E",
    "ESE",
    "SE",
    "SSE",
    "S",
    "SSW",
    "SW",
    "WSW",
    "W",
    "WNW",
    "NW",
    "NNW",
    "N",
]


def wind_degrees_to_name(degrees: float | None) -> str | None:
    """Convert wind direction in degrees to compass direction."""
    if degrees is None:
        return None
    normalized = degrees % 360
    idx = bisect.bisect_right(_WIND_DEGREES, normalized)
    return _WIND_NAMES[idx - 1] if idx > 0 else "N"


def wmo_code_to_condition(code: int | None, is_day: bool = True) -> str | None:
    """Convert WMO weather code to Home Assistant weather condition."""
    if code is None:
        return None
    cond = WMO_CODE_TO_HA_CONDITION.get(int(code))
    if cond == "sunny" and not is_day:
        return "clear-night"
    return cond

"""Live weather and elevation snapshot from Open-Meteo."""
from datetime import datetime, timezone
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from backend.services.provider_errors import ProviderUnavailable


def collect(location):
    lat = float(location["latitude"])
    lon = float(location["longitude"])
    params = urlencode({
        "latitude": lat, "longitude": lon, "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m,uv_index",
        "daily": "sunrise,sunset", "timezone": "auto", "forecast_days": 1,
    })
    try:
        request = Request(f"https://api.open-meteo.com/v1/forecast?{params}", headers={"User-Agent": "ORBITAL-Student-Project/1.0"})
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        elevation_request = Request(f"https://api.open-meteo.com/v1/elevation?{urlencode({'latitude': lat, 'longitude': lon})}", headers={"User-Agent": "ORBITAL-Student-Project/1.0"})
        with urlopen(elevation_request, timeout=10) as response:
            elevation = json.loads(response.read().decode("utf-8"))["elevation"][0]
        current = data["current"]
    except Exception as error:
        raise ProviderUnavailable("Live weather is temporarily unavailable. Try again in a moment.") from error
    code = current.get("weather_code")
    conditions = weather_description(code)
    return {
        "temperature": current["temperature_2m"], "humidity": current["relative_humidity_2m"],
        "wind_speed": current["wind_speed_10m"], "elevation": round(elevation),
        "terrain": "Unknown", "atmosphere": "Unknown", "conditions": conditions,
        "apparent_temperature": current.get("apparent_temperature"), "precipitation": current.get("precipitation"),
        "cloud_cover": current.get("cloud_cover"), "pressure": current.get("pressure_msl"),
        "wind_direction": current.get("wind_direction_10m"), "wind_gusts": current.get("wind_gusts_10m"),
        "uv_index": current.get("uv_index"), "sunrise": data.get("daily", {}).get("sunrise", [None])[0],
        "sunset": data.get("daily", {}).get("sunset", [None])[0],
        "source_status": "PARTIAL", "source": "Open-Meteo",
        "field_status": {
            "temperature": "LIVE", "humidity": "LIVE", "wind_speed": "LIVE",
            "elevation": "LIVE", "terrain": "UNAVAILABLE", "atmosphere": "UNKNOWN",
        },
        "field_sources": {
            "weather": "Open-Meteo", "elevation": "Open-Meteo Elevation API / Copernicus DEM",
            "terrain": "No terrain provider configured", "atmosphere": "No category mapping configured",
        },
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "weather_time": data.get("current", {}).get("time"),
        "units": {"temperature": "°C", "humidity": "%", "wind_speed": "km/h", "elevation": "m", "precipitation": "mm", "pressure": "hPa", "wind_direction": "°", "wind_gusts": "km/h", "uv_index": ""},
        "disclaimer": "Live model weather snapshot; values describe the selected area's forecast grid cell and may differ from on-site conditions. Terrain and atmospheric categories are unavailable and remain Unknown.",
    }


def weather_description(code):
    descriptions = {0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Rime fog", 51: "Light drizzle", 53: "Drizzle", 55: "Dense drizzle", 56: "Freezing drizzle", 57: "Heavy freezing drizzle", 61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Heavy freezing rain", 71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains", 80: "Rain showers", 81: "Heavy showers", 82: "Violent showers", 85: "Snow showers", 86: "Heavy snow showers", 95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Severe thunderstorm with hail"}
    return descriptions.get(code, "Unknown")

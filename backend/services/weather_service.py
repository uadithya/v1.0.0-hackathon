import httpx
from typing import Optional
from .. import services
from . import cache_service

WEATHER_CODE_MAP = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Icy fog", 51: "Light drizzle", 53: "Moderate drizzle",
    55: "Heavy drizzle", 61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail",
}

CROP_WEATHER_ALERTS = {
    "wheat": {
        "heavy_rain": "Delay harvest — risk of grain damage",
        "high_temp": "Heat stress risk — irrigate if possible",
        "frost": "Frost warning — protect young crop",
    },
    "rice": {
        "heavy_rain": "Fungal disease risk — apply preventive fungicide",
        "drought": "Water stress — ensure paddy fields flooded",
    },
    "tomato": {
        "heavy_rain": "Fungal/blight risk — apply copper fungicide",
        "high_temp": "Flower drop risk above 35°C",
    },
    "onion": {
        "heavy_rain": "Purple blotch risk — improve drainage",
        "low_humidity": "Bulb cracking risk — maintain irrigation",
    },
    "cotton": {
        "heavy_rain": "Boll rot risk — monitor moisture",
        "high_temp": "Pest pressure increases above 38°C",
    },
    "tur_dal": {
        "drought": "Drought stress — critical at flowering stage",
        "heavy_rain": "Wilt disease risk in waterlogged fields",
    },
}


def _get_alerts(crop: str, temp_max: float, precipitation: float) -> list:
    alerts = []
    crop_rules = CROP_WEATHER_ALERTS.get(crop, {})
    if precipitation > 20:
        alert = crop_rules.get("heavy_rain", "Heavy rain — monitor field drainage")
        alerts.append(alert)
    if temp_max > 38:
        alert = crop_rules.get("high_temp", f"High heat ({temp_max}°C) — consider irrigation")
        alerts.append(alert)
    if temp_max < 5:
        alert = crop_rules.get("frost", "Frost risk — protect sensitive crops")
        alerts.append(alert)
    if precipitation < 1 and temp_max > 35:
        alert = crop_rules.get("drought", "Drought stress conditions")
        alerts.append(alert)
    return alerts if alerts else ["No significant weather risk today"]


async def get_forecast(lat: float, lon: float, district_name: str, crop: str = "general") -> dict:
    cache_key = f"weather:{lat:.2f}:{lon:.2f}"
    cached = cache_service.get(cache_key)
    if cached:
        return cached

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weathercode",
        "forecast_days": 3,
        "timezone": "Asia/Kolkata",
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        raw = resp.json()

    daily = raw.get("daily", {})
    forecast = []
    for i in range(len(daily.get("time", []))):
        wcode = daily["weathercode"][i]
        temp_max = daily["temperature_2m_max"][i]
        precip = daily["precipitation_sum"][i]
        forecast.append({
            "date": daily["time"][i],
            "temp_max": temp_max,
            "temp_min": daily["temperature_2m_min"][i],
            "precipitation_mm": precip,
            "weather_code": wcode,
            "description": WEATHER_CODE_MAP.get(wcode, "Unknown"),
            "crop_alerts": _get_alerts(crop, temp_max, precip),
        })

    result = {"district": district_name, "forecast": forecast}
    cache_service.set(cache_key, result, ttl_seconds=3600)
    return result

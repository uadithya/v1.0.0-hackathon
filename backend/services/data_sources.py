"""
MandiBuddy — Data Source Adapters
===================================
Central registry of all external data sources.
Each adapter has two modes:
  - LIVE  : hits the real government/external API
  - SEEDED: reads from the local SQLite database (always works)

Toggle per-source via environment variables:
  USE_LIVE_MANDI_PRICES = true/false   (default: false — Agmarknet can be slow)
  USE_LIVE_WEATHER      = true         (default: true  — Open-Meteo is free + fast)
  USE_LIVE_FPO          = false        (default: false — NABARD API requires registration)

Swap any source from seeded → live without touching business logic.
"""

import os
import httpx
from sqlalchemy.orm import Session
from . import cache_service

# ─────────────────────────────────────────────
# API Base URLs (all public / free tier)
# ─────────────────────────────────────────────

AGMARKNET_API = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
AGMARKNET_API_KEY = os.getenv("AGMARKNET_API_KEY", "")  # Free key at data.gov.in

OPEN_METEO_API = "https://api.open-meteo.com/v1/forecast"  # No key required

CACP_MSP_URL = "https://cacp.dacnet.nic.in"  # Static — seeded annually from CACP PDF

NABARD_FPO_API = "https://www.nabard.org/api/fpo"  # Requires NABARD registration
NABARD_FPO_API_KEY = os.getenv("NABARD_FPO_API_KEY", "")

# ─────────────────────────────────────────────
# Feature flags (set in .env to flip live/seeded)
# ─────────────────────────────────────────────

USE_LIVE_MANDI = os.getenv("USE_LIVE_MANDI_PRICES", "false").lower() == "true"
USE_LIVE_WEATHER = os.getenv("USE_LIVE_WEATHER", "true").lower() == "true"
USE_LIVE_FPO = os.getenv("USE_LIVE_FPO", "false").lower() == "true"


# ─────────────────────────────────────────────
# 1. MANDI PRICES  — Agmarknet (data.gov.in)
# ─────────────────────────────────────────────
# Live  : data.gov.in Agmarknet API — 200+ commodities, 3000+ mandis, daily
# Seeded: 30 days × 10 crops × 15 districts in mandi_prices table
# Swap  : set USE_LIVE_MANDI_PRICES=true in .env

async def get_mandi_price(crop: str, district: str, db: Session) -> dict | None:
    if USE_LIVE_MANDI and AGMARKNET_API_KEY:
        return await _fetch_agmarknet_live(crop, district)
    return _fetch_mandi_from_db(crop, district, db)


async def _fetch_agmarknet_live(crop: str, district: str) -> dict | None:
    cache_key = f"agmarknet:{crop}:{district}"
    cached = cache_service.get(cache_key)
    if cached:
        return cached

    params = {
        "api-key": AGMARKNET_API_KEY,
        "format": "json",
        "filters[commodity]": crop.replace("_", " ").title(),
        "filters[district]": district.title(),
        "limit": 1,
        "sort[arrival_date]": "desc",
    }
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(AGMARKNET_API, params=params)
        resp.raise_for_status()
        data = resp.json()

    if not data.get("records"):
        return None

    record = data["records"][0]
    result = {
        "crop": crop,
        "district": district,
        "modal_price": float(record.get("modal_price", 0)),
        "min_price": float(record.get("min_price", 0)),
        "max_price": float(record.get("max_price", 0)),
        "date": record.get("arrival_date", ""),
        "source": "agmarknet_live",
    }
    cache_service.set(cache_key, result, ttl_seconds=900)  # 15-min TTL
    return result


def _fetch_mandi_from_db(crop: str, district: str, db: Session) -> dict | None:
    from ..models import MandiPrice, Crop, District
    crop_obj = db.query(Crop).filter(Crop.name_en == crop).first()
    district_obj = db.query(District).filter(District.name == district).first()
    if not crop_obj or not district_obj:
        return None
    latest = (
        db.query(MandiPrice)
        .filter(MandiPrice.crop_id == crop_obj.id, MandiPrice.district_id == district_obj.id)
        .order_by(MandiPrice.date.desc())
        .first()
    )
    if not latest:
        return None
    return {
        "crop": crop,
        "district": district,
        "modal_price": latest.modal_price,
        "min_price": latest.min_price,
        "max_price": latest.max_price,
        "msp": latest.msp,
        "date": latest.date,
        "source": "seeded_db",
    }


# ─────────────────────────────────────────────
# 2. WEATHER  — Open-Meteo
# ─────────────────────────────────────────────
# Live  : Open-Meteo free API — no key, no rate limit, 7-day forecast
# Seeded: N/A — always use live (it's truly free)
# Swap  : set USE_LIVE_WEATHER=false to disable (for offline dev only)

async def get_weather(lat: float, lon: float, district: str, crop: str = "general") -> dict:
    if not USE_LIVE_WEATHER:
        return _get_mock_weather(district)

    cache_key = f"weather:{lat:.2f}:{lon:.2f}"
    cached = cache_service.get(cache_key)
    if cached:
        return cached

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weathercode",
        "forecast_days": 3,
        "timezone": "Asia/Kolkata",
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(OPEN_METEO_API, params=params)
        resp.raise_for_status()
        raw = resp.json()

    from .weather_service import WEATHER_CODE_MAP, _get_alerts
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

    result = {"district": district, "forecast": forecast, "source": "open_meteo_live"}
    cache_service.set(cache_key, result, ttl_seconds=3600)  # 1-hr TTL
    return result


def _get_mock_weather(district: str) -> dict:
    return {
        "district": district,
        "forecast": [
            {"date": "2026-06-17", "temp_max": 34, "temp_min": 24,
             "precipitation_mm": 0, "weather_code": 1, "description": "Mainly clear",
             "crop_alerts": ["No significant weather risk today"]},
        ],
        "source": "mock",
    }


# ─────────────────────────────────────────────
# 3. MSP DATA  — CACP (static annual seed)
# ─────────────────────────────────────────────
# Live  : N/A — CACP publishes PDF annually, no public API exists
# Seeded: Static dict from CACP's published MSP 2024-25 table
# Swap  : Update this dict once a year when CACP releases new MSPs

MSP_2024_25 = {
    "wheat":     2275,
    "rice":      2300,
    "tur_dal":   7550,
    "moong_dal": 8682,
    "urad_dal":  7400,
    "soybean":   4892,
    "cotton":    7121,
    "sunflower": 7280,
    "groundnut": 6783,
    "maize":     2225,
    "jowar":     3371,
    "bajra":     2625,
    "ragi":      3846,
    "mustard":   5950,
    "safflower": 5800,
    # Horticulture crops — no MSP (government policy)
    "tomato":    None,
    "onion":     None,
    "potato":    None,
    "chilli":    None,
}

def get_msp(crop: str) -> float | None:
    return MSP_2024_25.get(crop.lower())


# ─────────────────────────────────────────────
# 4. FPO DIRECTORY  — NABARD
# ─────────────────────────────────────────────
# Live  : NABARD FPO API (requires registration at nabard.org)
# Seeded: 10 FPOs seeded in fpos table with Haversine nearest-3 query
# Swap  : set USE_LIVE_FPO=true and add NABARD_FPO_API_KEY in .env

async def get_nearest_fpos(district_lat: float, district_lon: float, district: str, db: Session) -> list:
    if USE_LIVE_FPO and NABARD_FPO_API_KEY:
        return await _fetch_nabard_fpos(district_lat, district_lon)
    return _fetch_fpos_from_db(district_lat, district_lon, district, db)


async def _fetch_nabard_fpos(lat: float, lon: float) -> list:
    params = {"lat": lat, "lon": lon, "radius_km": 200, "limit": 3}
    headers = {"Authorization": f"Bearer {NABARD_FPO_API_KEY}"}
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(NABARD_FPO_API, params=params, headers=headers)
        resp.raise_for_status()
        return resp.json().get("fpos", [])


def _fetch_fpos_from_db(lat: float, lon: float, district: str, db: Session) -> list:
    import math
    from ..models import FPO, District as DistrictModel

    def haversine(lat1, lon1, lat2, lon2):
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    all_fpos = db.query(FPO).all()
    ranked = sorted(all_fpos, key=lambda f: haversine(lat, lon, f.lat, f.lon))[:3]
    result = []
    for fpo in ranked:
        d = db.query(DistrictModel).filter(DistrictModel.id == fpo.district_id).first()
        result.append({
            "id": fpo.id,
            "name": fpo.name,
            "district": d.name if d else district,
            "contact": fpo.contact,
            "commodity_focus": fpo.commodity_focus,
            "distance_km": round(haversine(lat, lon, fpo.lat, fpo.lon), 1),
            "source": "seeded_db",
        })
    return result


# ─────────────────────────────────────────────
# 5. PRICE PREDICTION  — Local ML (no external API)
# ─────────────────────────────────────────────
# Uses NumPy linear regression on 30-day seeded historical data.
# No external API — runs entirely in backend container.
# Upgrade path: replace with Prophet/ARIMA or AWS Forecast post-hackathon.

def get_price_prediction(crop: str, district: str, db: Session) -> dict:
    from .prediction_service import predict_prices
    return predict_prices(crop, district, db)


# ─────────────────────────────────────────────
# 6. SCHEME ELIGIBILITY  — Rule Engine (no external API)
# ─────────────────────────────────────────────
# Deterministic rule-based engine. No external API.
# Rules sourced from official PM-Kisan and PMFBY guidelines.
# Upgrade path: integrate DigiLocker API for land record verification.

ELIGIBILITY_RULES = {
    "pm_kisan": {
        "description": "PM-Kisan Samman Nidhi — ₹6,000/year for small/marginal farmers",
        "max_land_hectares": 2.0,
        "url": "https://pmkisan.gov.in",
        "amount": "₹6,000/year in 3 instalments of ₹2,000",
    },
    "pmfby": {
        "description": "Pradhan Mantri Fasal Bima Yojana — Crop insurance scheme",
        "max_land_hectares": 50.0,
        "url": "https://pmfby.gov.in",
        "premium_kharif": "2% of sum insured",
        "premium_rabi": "1.5% of sum insured",
    },
}

def check_scheme_eligibility(scheme: str, land_hectares: float) -> tuple[bool, str]:
    rule = ELIGIBILITY_RULES.get(scheme)
    if not rule:
        return False, "Unknown scheme"
    if land_hectares <= 0:
        return False, "No agricultural land on record"
    if land_hectares > rule["max_land_hectares"]:
        return False, f"{scheme.upper()} is for farmers with up to {rule['max_land_hectares']} hectares. Your holding: {land_hectares} ha"
    guidance = f"Eligible. Apply at {rule['url']} or nearest CSC. {rule.get('amount', rule.get('premium_kharif', ''))}"
    return True, guidance


# ─────────────────────────────────────────────
# 7. NLU / AI  — AWS Bedrock (Claude)
# ─────────────────────────────────────────────
# Live  : AWS Bedrock with Claude — intent classification + multilingual response
# Seeded: Keyword-match fallback (works without credentials)
# Swap  : Add AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY to .env

def classify_query(message: str) -> dict:
    from .bedrock_service import classify_intent
    return classify_intent(message)

def generate_advisory(data: dict, language: str, intent: str) -> str:
    from .bedrock_service import generate_response
    return generate_response(data, language, intent)


# ─────────────────────────────────────────────
# Status report — useful for /health or admin
# ─────────────────────────────────────────────

def get_source_status() -> dict:
    from .bedrock_service import USE_AI
    return {
        "mandi_prices":   "agmarknet_live" if (USE_LIVE_MANDI and AGMARKNET_API_KEY) else "seeded_db",
        "weather":        "open_meteo_live" if USE_LIVE_WEATHER else "mock",
        "msp":            "static_cacp_2024_25",
        "fpo":            "nabard_live" if (USE_LIVE_FPO and NABARD_FPO_API_KEY) else "seeded_db",
        "prediction":     "numpy_linear_regression",
        "eligibility":    "rule_engine",
        "nlu":            "bedrock_claude" if USE_AI else "keyword_fallback",
    }

"""
MandiBuddy — AI Service (Google Gemini Flash)
Intent classification + multilingual response generation.
Falls back to keyword matching if GEMINI_API_KEY is not set.
"""

import os
import json
import re
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

USE_AI = bool(GEMINI_API_KEY)

if USE_AI:
    genai.configure(api_key=GEMINI_API_KEY)
    _model = genai.GenerativeModel(GEMINI_MODEL)

# ─── Keyword Fallback ──────────────────────────────────────────────────────────

CROP_KEYWORDS = {
    "tomato":  ["tomato", "tamatar", "tamata", "टमाटर", "टोमॅटो"],
    "onion":   ["onion", "pyaz", "kanda", "प्याज", "कांदा", "ఉల్లిపాయ"],
    "potato":  ["potato", "aloo", "batata", "आलू", "बटाटा"],
    "wheat":   ["wheat", "gehun", "गेहूं", "गहू", "ਕਣਕ"],
    "rice":    ["rice", "chawal", "dhan", "चावल", "తాండూళ్"],
    "tur_dal": ["tur", "arhar", "toor", "tuvar", "तुअर", "तूर", "కందులు"],
    "soybean": ["soybean", "soya", "सोयाबीन"],
    "cotton":  ["cotton", "kapas", "कपास", "కాటన్", "ਕਪਾਹ"],
    "maize":   ["maize", "corn", "makka", "मक्का", "మొక్కజొన్న", "ਮੱਕੀ"],
    "chilli":  ["chilli", "chili", "mirch", "mirchi", "मिर्च", "మిర్చి"],
}

DISTRICT_LIST = [
    "nashik", "pune", "aurangabad", "nagpur", "latur",
    "delhi", "ludhiana", "amritsar", "hyderabad", "warangal",
    "kurnool", "chennai", "coimbatore", "bengaluru", "bangalore", "indore",
]
DISTRICT_NORMALIZE = {"bangalore": "bengaluru"}


def _keyword_classify(message: str) -> dict:
    msg = message.lower()

    price_kw       = ["price", "rate", "bhav", "keemat", "daam", "भाव", "कीमत", "दाम", "mandi"]
    weather_kw     = ["weather", "rain", "forecast", "mausam", "मौसम", "बारिश", "हवामान"]
    eligibility_kw = ["eligibility", "scheme", "kisan", "insurance", "pmfby", "pm-kisan", "yojana", "योजना"]
    fpo_kw         = ["fpo", "cooperative", "society", "sangathan", "samiti"]
    predict_kw     = ["predict", "forecast", "trend", "future", "next week", "आगे", "भविष्य"]

    intent = "general"
    if any(k in msg for k in price_kw):
        intent = "price_query"
    elif any(k in msg for k in weather_kw):
        intent = "weather_query"
    elif any(k in msg for k in eligibility_kw):
        intent = "eligibility_query"
    elif any(k in msg for k in fpo_kw):
        intent = "fpo_query"
    elif any(k in msg for k in predict_kw):
        intent = "prediction_query"

    crop = next((c for c, kws in CROP_KEYWORDS.items() if any(k in msg for k in kws)), None)

    district = None
    for d in DISTRICT_LIST:
        if d in msg:
            district = DISTRICT_NORMALIZE.get(d, d)
            break

    hindi   = bool(re.search(r"[ऀ-ॿ]", message))
    telugu  = bool(re.search(r"[ఀ-౿]", message))
    punjabi = bool(re.search(r"[਀-੿]", message))
    marathi_words = ["काय", "आहे", "मला", "कांदा", "भाव"]

    lang = "en"
    if punjabi:
        lang = "pa"
    elif telugu:
        lang = "te"
    elif any(w in message for w in marathi_words):
        lang = "mr"
    elif hindi:
        lang = "hi"

    return {"intent": intent, "crop": crop, "district": district, "language": lang}


# ─── Gemini: Intent Classification ────────────────────────────────────────────

def _gemini_classify(message: str) -> dict:
    prompt = f"""You are an agricultural assistant for Indian farmers.
Analyze this query and return ONLY a JSON object with these fields:
- intent: one of [price_query, weather_query, eligibility_query, fpo_query, prediction_query, general]
- crop: crop name in English (tomato/onion/potato/wheat/rice/tur_dal/soybean/cotton/maize/chilli) or null
- district: Indian district name in English or null
- language: detected language code (en/hi/mr/te/pa)

Query: "{message}"

Return ONLY valid JSON, no explanation."""

    response = _model.generate_content(prompt)
    text = response.text.strip()
    match = re.search(r"\{.*?\}", text, re.DOTALL)
    if match:
        return json.loads(match.group())
    return json.loads(text)


def classify_intent(message: str) -> dict:
    if not USE_AI:
        return _keyword_classify(message)
    try:
        return _gemini_classify(message)
    except Exception:
        return _keyword_classify(message)


# ─── Gemini: Multilingual Response Generation ─────────────────────────────────

def _gemini_response(data: dict, language: str, intent: str) -> str:
    lang_map = {
        "hi": "Hindi (Devanagari script)",
        "mr": "Marathi (Devanagari script)",
        "te": "Telugu (Telugu script)",
        "pa": "Punjabi (Gurmukhi script)",
        "en": "English",
    }
    lang_name = lang_map.get(language, "English")

    prompt = f"""You are MandiBuddy, a friendly agricultural assistant for Indian farmers.
Generate a helpful advisory response in {lang_name} based on this data:
{json.dumps(data, ensure_ascii=False, indent=2)}

Rules:
- Write ONLY in {lang_name}
- Be concise (2-3 sentences max)
- Use simple language a farmer understands
- Include the key numbers (price, temperature, eligibility status)
- Be actionable — tell the farmer what to do"""

    response = _model.generate_content(prompt)
    return response.text.strip()


def _fallback_response(data: dict, intent: str) -> str:
    if intent == "price_query":
        p = data.get("price", {})
        msg = f"Today's {p.get('crop','').title()} price in {p.get('district','').title()}: ₹{p.get('modal_price','N/A')}/quintal."
        if p.get("msp"):
            status = "⚠ BELOW MSP" if p.get("below_msp") else "above MSP"
            msg += f" MSP: ₹{p['msp']}/qtl ({p.get('msp_gap_pct', 0):+.1f}% — {status})."
        return msg
    elif intent == "weather_query":
        w = data.get("weather", {})
        f = w.get("forecast", [{}])[0]
        alerts = ", ".join(f.get("crop_alerts", ["No alerts"]))
        return f"Weather in {w.get('district','').title()}: {f.get('description','—')}, {f.get('temp_max','—')}°C max. Advisory: {alerts}."
    elif intent == "eligibility_query":
        schemes = data.get("eligibility", {}).get("schemes", [])
        parts = [f"{s['scheme']}: {'✓ Eligible' if s['eligible'] else '✗ Not eligible'}" for s in schemes]
        return "Scheme eligibility — " + " | ".join(parts) if parts else "Eligibility checked."
    elif intent == "prediction_query":
        p = data.get("prediction", {})
        arrow = "↑" if p.get("trend") == "rising" else "↓" if p.get("trend") == "falling" else "→"
        return f"7-day outlook for {p.get('crop','').title()} in {p.get('district','').title()}: {arrow} {p.get('trend','stable')} trend. {p.get('explanation','')}"
    elif intent == "fpo_query":
        fpos = data.get("fpos", {}).get("fpos", [])
        if fpos:
            f = fpos[0]
            return f"Nearest FPO: {f['name']} ({f['distance_km']} km away). Contact: {f['contact']}. Focus: {f['commodity_focus']}."
    return "Your query has been processed. Check the details below."


def generate_response(data: dict, language: str, intent: str) -> str:
    if USE_AI:
        try:
            return _gemini_response(data, language, intent)
        except Exception:
            pass
    return _fallback_response(data, intent)

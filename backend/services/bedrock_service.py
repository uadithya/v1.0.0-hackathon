import os
import json
import re
import boto3
from dotenv import load_dotenv

load_dotenv()

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "dummy_key")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "dummy_secret")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")

USE_AI = AWS_ACCESS_KEY_ID not in ("dummy_key", "", None)

CROP_KEYWORDS = {
    "tomato": ["tomato", "tamatar", "tamata", "टमाटर", "टोमॅटो"],
    "onion": ["onion", "pyaz", "kanda", "प्याज", "कांदा", "ఉల్లిపాయ"],
    "potato": ["potato", "aloo", "batata", "आलू", "बटाटा"],
    "wheat": ["wheat", "gehun", "gehu", "गेहूं", "गहू", "ਕਣਕ"],
    "rice": ["rice", "chawal", "dhan", "चावल", "तांदूळ", "వరి"],
    "tur_dal": ["tur", "arhar", "toor", "tuvar", "तुअर", "तूर", "కందులు"],
    "soybean": ["soybean", "soya", "सोयाबीन"],
    "cotton": ["cotton", "kapas", "कपास", "कापूस", "పత్తి"],
    "maize": ["maize", "corn", "makka", "मक्का", "మొక్కజొన్న"],
    "chilli": ["chilli", "chili", "mirch", "mirchi", "मिर्च", "मिरची", "మిర్చి"],
}

DISTRICT_KEYWORDS = [
    "nashik", "pune", "aurangabad", "nagpur", "latur",
    "delhi", "ludhiana", "amritsar", "hyderabad", "warangal",
    "kurnool", "chennai", "coimbatore", "bengaluru", "bangalore", "indore",
    "नासिक", "पुणे", "औरंगाबाद", "नागपुर",
]

DISTRICT_NORMALIZE = {"bangalore": "bengaluru", "नासिक": "nashik", "पुणे": "pune"}


def _keyword_classify(message: str) -> dict:
    msg = message.lower()
    price_kw = ["price", "rate", "bhav", "keemat", "daam", "भाव", "कीमत", "दाम", "mandi"]
    weather_kw = ["weather", "rain", "forecast", "mausam", "मौसम", "बारिश", "हवामान"]
    eligibility_kw = ["eligibility", "scheme", "kisan", "insurance", "pmfby", "pm-kisan", "yojana", "योजना"]
    fpo_kw = ["fpo", "cooperative", "society", "sangathan", "samiti"]
    predict_kw = ["predict", "forecast", "trend", "future", "next week", "आगे", "भविष्य"]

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

    crop = None
    for crop_name, keywords in CROP_KEYWORDS.items():
        if any(k in msg for k in keywords):
            crop = crop_name
            break

    district = None
    for d in DISTRICT_KEYWORDS:
        if d in msg:
            district = DISTRICT_NORMALIZE.get(d, d)
            break

    hindi_chars = bool(re.search(r"[ऀ-ॿ]", message))
    marathi_words = ["काय", "आहे", "मला", "कांदा"]
    telugu_chars = bool(re.search(r"[ఀ-౿]", message))
    punjabi_chars = bool(re.search(r"[਀-੿]", message))

    lang = "en"
    if punjabi_chars:
        lang = "pa"
    elif telugu_chars:
        lang = "te"
    elif any(w in message for w in marathi_words):
        lang = "mr"
    elif hindi_chars:
        lang = "hi"

    return {"intent": intent, "crop": crop, "district": district, "language": lang}


def _bedrock_classify(message: str) -> dict:
    client = boto3.client(
        service_name="bedrock-runtime",
        region_name=AWS_REGION,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    )
    prompt = f"""You are an agricultural assistant for Indian farmers. Analyze this query and return JSON only.
Extract: intent (price_query/weather_query/eligibility_query/fpo_query/prediction_query/general), crop (English name or null), district (English name or null), language (en/hi/mr/te/pa).
Query: "{message}"
JSON:"""
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 256,
        "messages": [{"role": "user", "content": prompt}],
    })
    resp = client.invoke_model(modelId=BEDROCK_MODEL_ID, body=body)
    text = json.loads(resp["body"].read())["content"][0]["text"]
    match = re.search(r"\{.*?\}", text, re.DOTALL)
    return json.loads(match.group()) if match else _keyword_classify(message)


def classify_intent(message: str) -> dict:
    if not USE_AI:
        return _keyword_classify(message)
    try:
        return _bedrock_classify(message)
    except Exception:
        return _keyword_classify(message)


def _bedrock_response(data: dict, language: str, intent: str) -> str:
    client = boto3.client(
        service_name="bedrock-runtime",
        region_name=AWS_REGION,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    )
    lang_map = {"hi": "Hindi", "mr": "Marathi", "te": "Telugu", "pa": "Punjabi", "en": "English"}
    lang_name = lang_map.get(language, "English")
    prompt = f"""You are MandiBuddy, an agricultural assistant for Indian farmers.
Generate a friendly, concise advisory response in {lang_name} based on this data: {json.dumps(data, ensure_ascii=False)}.
Be direct and actionable. Use simple language a farmer understands. Max 3 sentences."""
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 512,
        "messages": [{"role": "user", "content": prompt}],
    })
    resp = client.invoke_model(modelId=BEDROCK_MODEL_ID, body=body)
    return json.loads(resp["body"].read())["content"][0]["text"]


def generate_response(data: dict, language: str, intent: str) -> str:
    if USE_AI:
        try:
            return _bedrock_response(data, language, intent)
        except Exception:
            pass
    return _format_fallback(data, intent)


def _format_fallback(data: dict, intent: str) -> str:
    if intent == "price_query":
        p = data.get("price", {})
        crop = p.get("crop", "Crop")
        district = p.get("district", "District")
        price = p.get("modal_price", "N/A")
        msp = p.get("msp")
        gap = p.get("msp_gap_pct")
        msg = f"Today's {crop} price in {district}: ₹{price}/quintal."
        if msp:
            status = "BELOW MSP" if p.get("below_msp") else "above MSP"
            msg += f" MSP is ₹{msp}/quintal ({gap:+.1f}% — {status})."
        return msg
    elif intent == "weather_query":
        w = data.get("weather", {})
        district = w.get("district", "your district")
        forecasts = w.get("forecast", [])
        if forecasts:
            today = forecasts[0]
            return f"Weather in {district}: {today.get('description','—')}, {today.get('temp_max','—')}°C max. Alerts: {', '.join(today.get('crop_alerts', ['None']))}."
        return f"Weather data for {district} loaded."
    elif intent == "eligibility_query":
        e = data.get("eligibility", {})
        schemes = e.get("schemes", [])
        results = []
        for s in schemes:
            status = "Eligible" if s.get("eligible") else "Not eligible"
            results.append(f"{s['scheme']}: {status}")
        return "Scheme eligibility: " + ". ".join(results) if results else "Eligibility checked."
    return "Your query has been processed. Check the details below."

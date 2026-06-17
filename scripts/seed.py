#!/usr/bin/env python3
"""
MandiBuddy Database Seed Script
Run: cd backend && python ../scripts/seed.py
Recreates and seeds the entire database from scratch.
"""
import sys
import os
import random
from datetime import datetime, timedelta

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, ROOT)

from dotenv import load_dotenv
load_dotenv(os.path.join(ROOT, 'backend', '.env'))

from backend.database import engine, SessionLocal, Base
from backend.models import District, Crop, Farmer, MandiPrice, FPO, QueryLog, AlertSubscription

Base.metadata.create_all(bind=engine)
db = SessionLocal()

# Idempotent — skip if already seeded
if db.query(District).count() > 0:
    print("Database already seeded, skipping.")
    db.close()
    sys.exit(0)

print("Seeding districts...")
DISTRICTS = [
    ("nashik", "Maharashtra", 19.9975, 73.7898),
    ("pune", "Maharashtra", 18.5204, 73.8567),
    ("aurangabad", "Maharashtra", 19.8762, 75.3433),
    ("nagpur", "Maharashtra", 21.1458, 79.0882),
    ("latur", "Maharashtra", 18.4088, 76.5604),
    ("delhi", "Delhi", 28.6139, 77.2090),
    ("ludhiana", "Punjab", 30.9010, 75.8573),
    ("amritsar", "Punjab", 31.6340, 74.8723),
    ("hyderabad", "Telangana", 17.3850, 78.4867),
    ("warangal", "Telangana", 17.9784, 79.5941),
    ("kurnool", "Andhra Pradesh", 15.8281, 78.0373),
    ("chennai", "Tamil Nadu", 13.0827, 80.2707),
    ("coimbatore", "Tamil Nadu", 11.0168, 76.9558),
    ("bengaluru", "Karnataka", 12.9716, 77.5946),
    ("indore", "Madhya Pradesh", 22.7196, 75.8577),
]
district_objs = {}
for name, state, lat, lon in DISTRICTS:
    d = District(name=name, state=state, lat=lat, lon=lon)
    db.add(d)
    db.flush()
    district_objs[name] = d

print("Seeding crops...")
CROPS = [
    ("tomato", "टमाटर", "टोमॅटो", "టమాట", "ਟਮਾਟਰ", "vegetable"),
    ("onion", "प्याज", "कांदा", "ఉల్లిపాయ", "ਪਿਆਜ਼", "vegetable"),
    ("potato", "आलू", "बटाटा", "బంగాళదుంప", "ਆਲੂ", "vegetable"),
    ("wheat", "गेहूं", "गहू", "గోధుమ", "ਕਣਕ", "cereal"),
    ("rice", "चावल", "तांदूळ", "వరి", "ਚੌਲ", "cereal"),
    ("tur_dal", "तुअर दाल", "तूर डाळ", "కందులు", "ਤੂਰ ਦਾਲ", "pulse"),
    ("soybean", "सोयाबीन", "सोयाबीन", "సోయాబీన్", "ਸੋਇਆਬੀਨ", "oilseed"),
    ("cotton", "कपास", "कापूस", "పత్తి", "ਕਪਾਹ", "fiber"),
    ("maize", "मक्का", "मका", "మొక్కజొన్న", "ਮੱਕੀ", "cereal"),
    ("chilli", "मिर्च", "मिरची", "మిర్చి", "ਮਿਰਚ", "spice"),
]
crop_objs = {}
for name_en, hi, mr, te, pa, cat in CROPS:
    c = Crop(name_en=name_en, name_hi=hi, name_mr=mr, name_te=te, name_pa=pa, category=cat)
    db.add(c)
    db.flush()
    crop_objs[name_en] = c

# MSP 2024-25 (Rs/quintal) - None for horticulture
MSP = {
    "wheat": 2275, "rice": 2300, "tur_dal": 7550,
    "soybean": 4892, "cotton": 7121, "maize": 2225,
    "tomato": None, "onion": None, "potato": None, "chilli": None,
}

# Base prices per crop-district (modal, Rs/quintal)
BASE_PRICES = {
    ("tomato", "nashik"): 1450, ("tomato", "pune"): 1600, ("tomato", "hyderabad"): 1200,
    ("tomato", "bengaluru"): 1350, ("tomato", "delhi"): 1800, ("tomato", "chennai"): 1100,
    ("onion", "nashik"): 1200, ("onion", "pune"): 1350, ("onion", "delhi"): 1600,
    ("onion", "hyderabad"): 950, ("onion", "bengaluru"): 1050, ("onion", "indore"): 900,
    ("potato", "delhi"): 750, ("potato", "indore"): 680, ("potato", "pune"): 800,
    ("potato", "bengaluru"): 900, ("potato", "aurangabad"): 720, ("potato", "ludhiana"): 650,
    ("wheat", "ludhiana"): 2350, ("wheat", "amritsar"): 2300, ("wheat", "delhi"): 2200,
    ("wheat", "indore"): 2180, ("wheat", "nagpur"): 2100, ("wheat", "pune"): 2250,
    ("rice", "warangal"): 2150, ("rice", "chennai"): 2300, ("rice", "coimbatore"): 2200,
    ("rice", "hyderabad"): 2050, ("rice", "bengaluru"): 2400, ("rice", "latur"): 1950,
    ("tur_dal", "latur"): 7200, ("tur_dal", "nagpur"): 7400, ("tur_dal", "aurangabad"): 7100,
    ("tur_dal", "hyderabad"): 7600, ("tur_dal", "kurnool"): 7300, ("tur_dal", "indore"): 6900,
    ("soybean", "indore"): 4800, ("soybean", "nagpur"): 4950, ("soybean", "latur"): 4700,
    ("soybean", "aurangabad"): 4600, ("soybean", "pune"): 5100, ("soybean", "hyderabad"): 4550,
    ("cotton", "nagpur"): 6800, ("cotton", "aurangabad"): 6500, ("cotton", "latur"): 6600,
    ("cotton", "hyderabad"): 7000, ("cotton", "kurnool"): 6900, ("cotton", "indore"): 6750,
    ("maize", "warangal"): 1950, ("maize", "hyderabad"): 2050, ("maize", "kurnool"): 1900,
    ("maize", "bengaluru"): 2100, ("maize", "coimbatore"): 2000, ("maize", "indore"): 2150,
    ("chilli", "kurnool"): 9500, ("chilli", "hyderabad"): 10200, ("chilli", "warangal"): 9800,
    ("chilli", "indore"): 8500, ("chilli", "nagpur"): 9000, ("chilli", "pune"): 11000,
}

print("Seeding 30 days of mandi prices...")
today = datetime.now().date()
for crop_name, crop_obj in crop_objs.items():
    for district_name, district_obj in district_objs.items():
        base = BASE_PRICES.get((crop_name, district_name))
        if not base:
            base = MSP.get(crop_name, 2000) * random.uniform(0.85, 1.15) if MSP.get(crop_name) else 1500
        msp = MSP.get(crop_name)
        trend = random.choice([-1, -1, 0, 0, 0, 1, 1])
        price = base
        for day_offset in range(30):
            date = (today - timedelta(days=29 - day_offset)).isoformat()
            variation = random.uniform(-0.08, 0.08)
            price = max(100, price * (1 + variation) + trend * random.uniform(0, 10))
            modal = round(price, 2)
            spread = modal * random.uniform(0.08, 0.18)
            mp = MandiPrice(
                crop_id=crop_obj.id,
                district_id=district_obj.id,
                modal_price=modal,
                min_price=round(modal - spread, 2),
                max_price=round(modal + spread, 2),
                msp=msp,
                date=date,
                source="seeded",
            )
            db.add(mp)

print("Seeding FPOs...")
FPOS = [
    ("Nashik Grapes & Vegetables FPO", "nashik", 20.012, 73.812, "+91-9876543210", "tomato, onion, grapes"),
    ("Vidarbha Cotton Growers FPO", "nagpur", 21.155, 79.095, "+91-9876543211", "cotton, soybean"),
    ("Punjab Wheat & Paddy FPO", "ludhiana", 30.912, 75.865, "+91-9876543212", "wheat, rice, maize"),
    ("Telangana Rice Farmers FPO", "warangal", 17.988, 79.605, "+91-9876543213", "rice, maize, tur_dal"),
    ("Maharashtra Soybean FPO", "latur", 18.418, 76.572, "+91-9876543214", "soybean, tur_dal, cotton"),
    ("Deccan Agri Cooperative FPO", "hyderabad", 17.395, 78.497, "+91-9876543215", "chilli, cotton, maize"),
    ("Karnataka Horticulture FPO", "bengaluru", 12.982, 77.602, "+91-9876543216", "tomato, onion, potato"),
    ("MP Soybean Producers FPO", "indore", 22.732, 75.868, "+91-9876543217", "soybean, wheat, cotton"),
    ("AP Chilli Growers FPO", "kurnool", 15.838, 78.047, "+91-9876543218", "chilli, rice, cotton"),
    ("Delhi NCR Vegetables FPO", "delhi", 28.625, 77.219, "+91-9876543219", "tomato, potato, onion"),
]
for name, district_name, lat, lon, contact, focus in FPOS:
    fpo = FPO(
        name=name,
        district_id=district_objs[district_name].id,
        lat=lat, lon=lon,
        contact=contact,
        commodity_focus=focus,
    )
    db.add(fpo)

print("Seeding demo farmers...")
DEMO_FARMERS = [
    ("Ramesh Patil", "+91-9111111111", "nashik", 1.5, "mr"),
    ("Sukhdev Singh", "+91-9222222222", "ludhiana", 3.0, "pa"),
    ("Lakshmi Devi", "+91-9333333333", "warangal", 0.8, "te"),
    ("Mohan Sharma", "+91-9444444444", "indore", 2.2, "hi"),
    ("Priya Naidu", "+91-9555555555", "kurnool", 1.2, "te"),
]
farmer_objs = []
for name, phone, district_name, land, lang in DEMO_FARMERS:
    f = Farmer(name=name, phone=phone, district_id=district_objs[district_name].id, land_hectares=land, language=lang)
    db.add(f)
    db.flush()
    farmer_objs.append(f)

print("Seeding demo query logs...")
SAMPLE_QUERIES = [
    ("tomato price nashik", "price_query", "tomato", "nashik"),
    ("wheat rate ludhiana", "price_query", "wheat", "ludhiana"),
    ("weather pune", "weather_query", None, "pune"),
    ("PM-Kisan eligibility", "eligibility_query", None, None),
    ("FPO near hyderabad", "fpo_query", None, "hyderabad"),
    ("cotton price nagpur", "price_query", "cotton", "nagpur"),
    ("tur dal bhav latur", "price_query", "tur_dal", "latur"),
    ("मौसम नासिक", "weather_query", None, "nashik"),
    ("टमाटर भाव नासिक", "price_query", "tomato", "nashik"),
    ("onion price nashik next week", "prediction_query", "onion", "nashik"),
]
for i, (query, intent, crop_name, dist_name) in enumerate(SAMPLE_QUERIES):
    crop_id = crop_objs[crop_name].id if crop_name and crop_name in crop_objs else None
    dist_id = district_objs[dist_name].id if dist_name and dist_name in district_objs else None
    log = QueryLog(
        farmer_id=farmer_objs[i % len(farmer_objs)].id,
        raw_query=query,
        intent=intent,
        crop_id=crop_id,
        district_id=dist_id,
        response_ms=random.randint(120, 450),
        channel="web",
    )
    db.add(log)

db.commit()
db.close()
print("Database seeded successfully!")
print(f"  {len(DISTRICTS)} districts")
print(f"  {len(CROPS)} crops")
print(f"  {len(CROPS) * len(DISTRICTS) * 30} price records")
print(f"  {len(FPOS)} FPOs")
print(f"  {len(DEMO_FARMERS)} demo farmers")
print(f"  {len(SAMPLE_QUERIES)} sample query logs")

# MandiBuddy 🌾

**Farm Market Intelligence OS — Built for 600 Million Indian Farmers**

> Build Blitz 2026 | Codebenders AI | Team Submission

## Live URLs

| Service | URL |
|---------|-----|
| Frontend | https://mandibuddy.vercel.app |
| Backend API | https://mandibuddy-api.railway.app |
| API Docs | https://mandibuddy-api.railway.app/docs |

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React + TypeScript                    │
│         WhatsApp-style Chat UI  |  Admin Dashboard      │
│              Vercel (CDN deployed)                      │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP / REST
┌─────────────────────▼───────────────────────────────────┐
│                  FastAPI (Python)                        │
│   POST /query  →  NLU  →  Services  →  Response        │
│              Railway (Docker deployed)                  │
└────┬──────────┬──────────┬──────────────────────────────┘
     │          │          │
  SQLite    Open-Meteo  Google Gemini
  (SQLAlchemy) (Weather)  (2.5-flash NLU)
     │
  Seed Data (30 days × 10 crops × 15 districts)
```

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS |
| Backend | FastAPI (Python 3.11) |
| Database | SQLite / PostgreSQL (SQLAlchemy ORM) |
| Intelligence | Google Gemini 2.5 Flash + keyword fallback |
| Weather | Open-Meteo API (free, no key) |
| Prediction | NumPy linear regression |
| Charts | Recharts |
| Deployment | Vercel (FE) + Railway (BE) |

## Quick Start

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate  # venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env   # add your GEMINI_API_KEY (free at aistudio.google.com)
python ../scripts/seed.py   # seed full database (one command)
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
echo "VITE_API_URL=http://localhost:8000" > .env
npm run dev
```

Open http://localhost:5173

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /farmer/register | Register farmer with district, land, language |
| GET | /price/{crop}/{district} | Modal price, MSP gap %, 7-day trend |
| GET | /weather/{district} | 3-day forecast with crop-specific alerts |
| GET | /predict/{crop}/{district} | 7-day price trend with explanation |
| GET | /eligibility/{farmer_id} | PM-Kisan & PMFBY eligibility check |
| GET | /fpo/{district} | 3 nearest FPOs with contact info |
| POST | /alert/subscribe | Subscribe to price threshold alerts |
| POST | /query | NLU intent router — main farmer endpoint |
| GET | /admin/dashboard | Analytics: queries, prices, scheme uptake |
| GET | /health | Health check |

### Example Queries

```bash
# Price check
curl http://localhost:8000/price/tomato/nashik

# Weather advisory
curl http://localhost:8000/weather/nashik?crop=tomato

# Natural language query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"message": "tomato price nashik", "language": "en"}'

# Hindi query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"message": "टमाटर का भाव नासिक में क्या है", "language": "hi"}'
```

## Database Schema

See [scripts/schema.sql](scripts/schema.sql) for full schema.

Key tables: `farmers`, `crops`, `districts`, `mandi_prices`, `fpos`, `alert_subscriptions`, `query_logs`, `scheme_eligibility`

## Seed Data

```bash
python scripts/seed.py
# Seeds: 15 districts, 10 crops, 4,500 price records (30 days),
#        10 FPOs, 5 demo farmers, 10 sample query logs
```

## Features

- **Mandi Price Intelligence** — Real-time modal prices with MSP gap alerts
- **Weather Advisory** — 3-day forecast with crop-specific risk alerts via Open-Meteo
- **Price Prediction** — 7-day trend using linear regression on 30-day historical data
- **Scheme Eligibility** — PM-Kisan & PMFBY rule-based eligibility engine
- **FPO Directory** — 3 nearest FPOs via Haversine distance
- **Proactive Alerts** — Price threshold subscription engine
- **Admin Dashboard** — Live analytics: query logs, price trends, scheme uptake
- **Multilingual** — Hindi, Marathi, Telugu, Punjabi, English via Google Gemini 2.5 Flash
- **Adapter Pattern** — All 7 data sources in one registry; flip env flag to switch seeded → live API

## Google Gemini Setup

Add to `backend/.env`:
```
GEMINI_API_KEY=your_key_here   # free at aistudio.google.com
GEMINI_MODEL=gemini-2.5-flash
```

Without credentials, the platform uses keyword-based NLU (fully functional for all queries).

---
*Built at Build Blitz 2026 | Codebenders AI | June 17, 2026*

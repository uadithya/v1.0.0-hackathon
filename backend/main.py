from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv(dotenv_path=Path(__file__).parent / ".env")

from .database import engine, Base
from .routers import farmers, prices, weather, prediction, eligibility, fpo, alerts, query, admin

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="MandiBuddy API",
    description="Farm Market Intelligence Platform — Build Blitz 2026",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(farmers.router, prefix="", tags=["Farmers"])
app.include_router(prices.router, prefix="", tags=["Prices"])
app.include_router(weather.router, prefix="", tags=["Weather"])
app.include_router(prediction.router, prefix="", tags=["Prediction"])
app.include_router(eligibility.router, prefix="", tags=["Eligibility"])
app.include_router(fpo.router, prefix="", tags=["FPO"])
app.include_router(alerts.router, prefix="", tags=["Alerts"])
app.include_router(query.router, prefix="", tags=["Query"])
app.include_router(admin.router, prefix="", tags=["Admin"])


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "MandiBuddy API", "version": "1.0.0"}


@app.get("/health/sources", tags=["Health"])
def data_source_status():
    from .services.data_sources import get_source_status
    return {
        "status": "ok",
        "data_sources": get_source_status(),
        "note": "Set USE_LIVE_* env vars to switch any source from seeded to live API",
    }

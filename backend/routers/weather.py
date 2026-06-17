from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import District
from ..services import weather_service

router = APIRouter()

@router.get("/weather/{district}")
async def get_weather(district: str, crop: str = Query(default="general"), db: Session = Depends(get_db)):
    district_obj = db.query(District).filter(District.name == district.lower()).first()
    if not district_obj:
        raise HTTPException(status_code=404, detail=f"District '{district}' not found")
    forecast = await weather_service.get_forecast(district_obj.lat, district_obj.lon, district_obj.name, crop)
    return forecast

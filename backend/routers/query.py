import time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from ..models import QueryLog, Farmer, Crop, District, MandiPrice
from ..services import bedrock_service, weather_service, prediction_service

router = APIRouter()

class QueryRequest(BaseModel):
    farmer_id: Optional[int] = None
    message: str
    language: Optional[str] = "en"

@router.post("/query")
async def handle_query(req: QueryRequest, db: Session = Depends(get_db)):
    start_ms = time.time()
    classified = bedrock_service.classify_intent(req.message)
    intent = classified.get("intent", "general")
    crop_name = classified.get("crop")
    district_name = classified.get("district")
    detected_lang = classified.get("language", req.language or "en")
    language = req.language if req.language != "en" else detected_lang

    response_data = {}
    crop_id = None
    district_id = None

    if crop_name:
        crop_obj = db.query(Crop).filter(Crop.name_en == crop_name).first()
        if crop_obj:
            crop_id = crop_obj.id

    if district_name:
        district_obj = db.query(District).filter(District.name == district_name.lower()).first()
        if district_obj:
            district_id = district_obj.id

    if intent == "price_query" and crop_id and district_id:
        latest = (
            db.query(MandiPrice)
            .filter(MandiPrice.crop_id == crop_id, MandiPrice.district_id == district_id)
            .order_by(MandiPrice.date.desc())
            .first()
        )
        if latest:
            msp_gap = None
            if latest.msp:
                msp_gap = round(((latest.modal_price - latest.msp) / latest.msp) * 100, 2)
            response_data["price"] = {
                "crop": crop_name,
                "district": district_name,
                "modal_price": latest.modal_price,
                "msp": latest.msp,
                "msp_gap_pct": msp_gap,
                "below_msp": (latest.modal_price < latest.msp) if latest.msp else False,
                "date": latest.date,
            }

    elif intent == "weather_query" and district_id:
        district_obj = db.query(District).filter(District.id == district_id).first()
        if district_obj:
            forecast = await weather_service.get_forecast(district_obj.lat, district_obj.lon, district_obj.name, crop_name or "general")
            response_data["weather"] = forecast

    elif intent == "eligibility_query" and req.farmer_id:
        from ..routers.eligibility import check_pm_kisan, check_pmfby
        farmer = db.query(Farmer).filter(Farmer.id == req.farmer_id).first()
        if farmer:
            pk_ok, pk_reason = check_pm_kisan(farmer.land_hectares or 0)
            pmfby_ok, pmfby_reason = check_pmfby(farmer.land_hectares or 0)
            response_data["eligibility"] = {
                "schemes": [
                    {"scheme": "PM-Kisan", "eligible": pk_ok, "reason": pk_reason},
                    {"scheme": "PMFBY", "eligible": pmfby_ok, "reason": pmfby_reason},
                ]
            }

    elif intent == "prediction_query" and crop_name and district_name:
        pred = prediction_service.predict_prices(crop_name, district_name.lower(), db)
        response_data["prediction"] = pred

    response_text = bedrock_service.generate_response(response_data, language, intent)
    elapsed_ms = int((time.time() - start_ms) * 1000)

    log = QueryLog(
        farmer_id=req.farmer_id,
        raw_query=req.message,
        intent=intent,
        crop_id=crop_id,
        district_id=district_id,
        response_ms=elapsed_ms,
        channel="web",
    )
    db.add(log)
    db.commit()

    return {
        "intent": intent,
        "crop": crop_name,
        "district": district_name,
        "language": language,
        "response_text": response_text,
        "data": response_data,
        "response_ms": elapsed_ms,
    }

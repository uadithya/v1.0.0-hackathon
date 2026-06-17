from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import prediction_service

router = APIRouter()

@router.get("/predict/{crop}/{district}")
def predict_price(crop: str, district: str, db: Session = Depends(get_db)):
    result = prediction_service.predict_prices(crop.lower(), district.lower(), db)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import MandiPrice, Crop, District

router = APIRouter()

@router.get("/price/{crop}/{district}")
def get_price(crop: str, district: str, db: Session = Depends(get_db)):
    crop_obj = db.query(Crop).filter(Crop.name_en == crop.lower()).first()
    if not crop_obj:
        raise HTTPException(status_code=404, detail=f"Crop '{crop}' not found")
    district_obj = db.query(District).filter(District.name == district.lower()).first()
    if not district_obj:
        raise HTTPException(status_code=404, detail=f"District '{district}' not found")

    latest = (
        db.query(MandiPrice)
        .filter(MandiPrice.crop_id == crop_obj.id, MandiPrice.district_id == district_obj.id)
        .order_by(MandiPrice.date.desc())
        .first()
    )
    if not latest:
        raise HTTPException(status_code=404, detail="No price data available")

    trend = (
        db.query(MandiPrice.modal_price)
        .filter(MandiPrice.crop_id == crop_obj.id, MandiPrice.district_id == district_obj.id)
        .order_by(MandiPrice.date.desc())
        .limit(7)
        .all()
    )
    trend_prices = [t[0] for t in reversed(trend)]

    msp_gap = None
    below_msp = False
    if latest.msp:
        msp_gap = round(((latest.modal_price - latest.msp) / latest.msp) * 100, 2)
        below_msp = latest.modal_price < latest.msp

    return {
        "crop": crop.lower(),
        "crop_names": {"en": crop_obj.name_en, "hi": crop_obj.name_hi, "mr": crop_obj.name_mr, "te": crop_obj.name_te, "pa": crop_obj.name_pa},
        "district": district.lower(),
        "modal_price": latest.modal_price,
        "min_price": latest.min_price,
        "max_price": latest.max_price,
        "msp": latest.msp,
        "msp_gap_pct": msp_gap,
        "below_msp": below_msp,
        "date": latest.date,
        "trend_7day": trend_prices,
        "source": latest.source,
    }

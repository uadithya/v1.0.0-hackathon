from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from ..database import get_db
from ..models import AlertSubscription, Farmer, Crop

router = APIRouter()

class AlertSubscribe(BaseModel):
    farmer_id: int
    crop: str
    threshold_pct: float
    direction: str

@router.post("/alert/subscribe")
def subscribe_alert(data: AlertSubscribe, db: Session = Depends(get_db)):
    if data.direction not in ("above", "below"):
        raise HTTPException(status_code=400, detail="direction must be 'above' or 'below'")
    farmer = db.query(Farmer).filter(Farmer.id == data.farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    crop = db.query(Crop).filter(Crop.name_en == data.crop.lower()).first()
    if not crop:
        raise HTTPException(status_code=404, detail=f"Crop '{data.crop}' not found")
    sub = AlertSubscription(
        farmer_id=data.farmer_id,
        crop_id=crop.id,
        threshold_pct=data.threshold_pct,
        direction=data.direction,
        active=True,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return {
        "id": sub.id,
        "farmer_id": sub.farmer_id,
        "crop": data.crop,
        "threshold_pct": sub.threshold_pct,
        "direction": sub.direction,
        "active": sub.active,
        "message": f"Alert set: notify when {data.crop} price goes {data.direction} {data.threshold_pct}%",
    }

@router.get("/alert/subscriptions/{farmer_id}")
def get_subscriptions(farmer_id: int, db: Session = Depends(get_db)):
    subs = db.query(AlertSubscription).filter(AlertSubscription.farmer_id == farmer_id, AlertSubscription.active == True).all()
    return {"farmer_id": farmer_id, "subscriptions": [{"id": s.id, "crop_id": s.crop_id, "threshold_pct": s.threshold_pct, "direction": s.direction} for s in subs]}

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Farmer, District, SchemeEligibility

router = APIRouter()

def check_pm_kisan(land_hectares: float) -> tuple:
    if land_hectares <= 0:
        return False, "No agricultural land on record"
    if land_hectares > 2:
        return False, "PM-Kisan is for small/marginal farmers with up to 2 hectares land"
    return True, "Eligible for PM-Kisan: ₹6,000/year in 3 instalments of ₹2,000 each. Apply at pmkisan.gov.in or nearest CSC."

def check_pmfby(land_hectares: float) -> tuple:
    if land_hectares <= 0:
        return False, "No agricultural land on record"
    if land_hectares > 50:
        return False, "Land holding exceeds PMFBY coverage limits"
    return True, "Eligible for PMFBY crop insurance. Premium: 1.5-2% for Rabi crops, 2% for Kharif. Apply at nearest bank or CSC before crop season."

@router.get("/eligibility/{farmer_id}")
def get_eligibility(farmer_id: int, db: Session = Depends(get_db)):
    farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    pm_kisan_ok, pm_kisan_reason = check_pm_kisan(farmer.land_hectares or 0)
    pmfby_ok, pmfby_reason = check_pmfby(farmer.land_hectares or 0)

    for scheme, eligible, reason in [("pm_kisan", pm_kisan_ok, pm_kisan_reason), ("pmfby", pmfby_ok, pmfby_reason)]:
        record = SchemeEligibility(farmer_id=farmer.id, scheme=scheme, eligible=eligible, reason=reason)
        db.add(record)
    db.commit()

    return {
        "farmer_id": farmer_id,
        "farmer_name": farmer.name,
        "land_hectares": farmer.land_hectares,
        "schemes": [
            {"scheme": "PM-Kisan", "eligible": pm_kisan_ok, "reason": pm_kisan_reason},
            {"scheme": "PMFBY", "eligible": pmfby_ok, "reason": pmfby_reason},
        ],
    }

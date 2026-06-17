from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from ..models import Farmer, District

router = APIRouter()

class FarmerCreate(BaseModel):
    name: str
    phone: str
    district: str
    land_hectares: float
    language: Optional[str] = "en"

@router.post("/farmer/register")
def register_farmer(data: FarmerCreate, db: Session = Depends(get_db)):
    existing = db.query(Farmer).filter(Farmer.phone == data.phone).first()
    if existing:
        district = db.query(District).filter(District.id == existing.district_id).first()
        return {
            "id": existing.id,
            "name": existing.name,
            "phone": existing.phone,
            "district": district.name if district else None,
            "land_hectares": existing.land_hectares,
            "language": existing.language,
            "message": "Farmer already registered",
        }
    district = db.query(District).filter(District.name == data.district.lower()).first()
    if not district:
        raise HTTPException(status_code=404, detail=f"District '{data.district}' not found")
    farmer = Farmer(
        name=data.name,
        phone=data.phone,
        district_id=district.id,
        land_hectares=data.land_hectares,
        language=data.language,
    )
    db.add(farmer)
    db.commit()
    db.refresh(farmer)
    return {
        "id": farmer.id,
        "name": farmer.name,
        "phone": farmer.phone,
        "district": district.name,
        "land_hectares": farmer.land_hectares,
        "language": farmer.language,
        "message": "Registration successful",
    }

@router.get("/farmer/{farmer_id}")
def get_farmer(farmer_id: int, db: Session = Depends(get_db)):
    farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    district = db.query(District).filter(District.id == farmer.district_id).first()
    return {
        "id": farmer.id,
        "name": farmer.name,
        "phone": farmer.phone,
        "district": district.name if district else None,
        "land_hectares": farmer.land_hectares,
        "language": farmer.language,
    }

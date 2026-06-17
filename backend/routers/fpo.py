import math
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import FPO, District

router = APIRouter()

def haversine(lat1, lon1, lat2, lon2) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

@router.get("/fpo/{district}")
def get_fpos(district: str, db: Session = Depends(get_db)):
    district_obj = db.query(District).filter(District.name == district.lower()).first()
    if not district_obj:
        raise HTTPException(status_code=404, detail=f"District '{district}' not found")
    all_fpos = db.query(FPO).all()
    if not all_fpos:
        raise HTTPException(status_code=404, detail="No FPOs found")
    fpos_with_dist = []
    for fpo in all_fpos:
        dist_km = haversine(district_obj.lat, district_obj.lon, fpo.lat, fpo.lon)
        fpos_with_dist.append((dist_km, fpo))
    fpos_with_dist.sort(key=lambda x: x[0])
    nearest = fpos_with_dist[:3]
    return {
        "district": district,
        "fpos": [
            {
                "id": fpo.id,
                "name": fpo.name,
                "district": db.query(District).filter(District.id == fpo.district_id).first().name,
                "contact": fpo.contact,
                "commodity_focus": fpo.commodity_focus,
                "distance_km": round(dist_km, 1),
            }
            for dist_km, fpo in nearest
        ],
    }

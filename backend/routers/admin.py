from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from ..database import get_db
from ..models import Farmer, QueryLog, SchemeEligibility, AlertSubscription, MandiPrice, Crop, District

router = APIRouter()

@router.get("/admin/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    total_farmers = db.query(func.count(Farmer.id)).scalar()
    total_queries = db.query(func.count(QueryLog.id)).scalar()

    queries_by_district = (
        db.query(District.name, func.count(QueryLog.id).label("count"))
        .join(QueryLog, QueryLog.district_id == District.id)
        .group_by(District.name)
        .order_by(desc("count"))
        .limit(10)
        .all()
    )

    scheme_uptake_raw = (
        db.query(SchemeEligibility.scheme, SchemeEligibility.eligible)
        .all()
    )
    scheme_map: dict = {}
    for row in scheme_uptake_raw:
        s = row.scheme
        if s not in scheme_map:
            scheme_map[s] = {"total": 0, "eligible": 0}
        scheme_map[s]["total"] += 1
        if row.eligible:
            scheme_map[s]["eligible"] += 1
    scheme_uptake = [(k, v["total"], v["eligible"]) for k, v in scheme_map.items()]

    recent_queries = (
        db.query(QueryLog)
        .order_by(desc(QueryLog.created_at))
        .limit(10)
        .all()
    )

    active_alerts = db.query(func.count(AlertSubscription.id)).filter(AlertSubscription.active == True).scalar()

    price_trends = (
        db.query(Crop.name_en, District.name, MandiPrice.modal_price, MandiPrice.date)
        .join(MandiPrice, MandiPrice.crop_id == Crop.id)
        .join(District, MandiPrice.district_id == District.id)
        .filter(Crop.name_en == "tomato", District.name == "nashik")
        .order_by(MandiPrice.date.desc())
        .limit(30)
        .all()
    )

    return {
        "total_farmers": total_farmers,
        "total_queries": total_queries,
        "active_alerts": active_alerts,
        "queries_by_district": [{"district": r[0], "count": r[1]} for r in queries_by_district],
        "scheme_uptake": [{"scheme": r[0], "total": r[1], "eligible": int(r[2] or 0)} for r in scheme_uptake],
        "recent_queries": [
            {"id": q.id, "raw_query": q.raw_query, "intent": q.intent, "channel": q.channel, "created_at": str(q.created_at)}
            for q in recent_queries
        ],
        "price_trends": [{"crop": r[0], "district": r[1], "price": r[2], "date": r[3]} for r in reversed(price_trends)],
    }

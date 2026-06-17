import numpy as np
from sqlalchemy.orm import Session
from ..models import MandiPrice, Crop, District


def predict_prices(crop_name: str, district_name: str, db: Session, days: int = 7) -> dict:
    crop = db.query(Crop).filter(Crop.name_en == crop_name).first()
    district = db.query(District).filter(District.name == district_name).first()

    if not crop or not district:
        return {"error": "Crop or district not found"}

    prices = (
        db.query(MandiPrice)
        .filter(MandiPrice.crop_id == crop.id, MandiPrice.district_id == district.id)
        .order_by(MandiPrice.date)
        .all()
    )

    if len(prices) < 5:
        return {"error": "Insufficient historical data for prediction"}

    historical = [p.modal_price for p in prices]
    dates = [p.date for p in prices]

    x = np.arange(len(historical))
    y = np.array(historical)
    coeffs = np.polyfit(x, y, 1)
    slope = float(coeffs[0])

    future_x = np.arange(len(historical), len(historical) + days)
    predictions = np.polyval(coeffs, future_x).tolist()
    predictions = [max(0, round(p, 2)) for p in predictions]

    trend = "rising" if slope > 5 else "falling" if slope < -5 else "stable"
    confidence = min(95, max(50, 80 - abs(slope) * 0.5))

    if trend == "rising":
        explanation = f"{crop_name.title()} prices in {district_name.title()} show an upward trend of ₹{abs(slope):.0f}/quintal per day. Consider holding stock if storage is available."
    elif trend == "falling":
        explanation = f"{crop_name.title()} prices in {district_name.title()} are declining by ₹{abs(slope):.0f}/quintal per day. Sell soon to avoid further losses."
    else:
        explanation = f"{crop_name.title()} prices in {district_name.title()} are stable. Good time for regular market activity."

    return {
        "crop": crop_name,
        "district": district_name,
        "historical_prices": historical[-7:],
        "predicted_prices": predictions,
        "trend": trend,
        "slope_per_day": round(slope, 2),
        "confidence_pct": round(confidence, 1),
        "explanation": explanation,
        "days_predicted": days,
    }

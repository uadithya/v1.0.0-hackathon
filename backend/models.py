from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class District(Base):
    __tablename__ = "districts"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    state = Column(String(100))
    lat = Column(Float)
    lon = Column(Float)
    farmers = relationship("Farmer", back_populates="district")
    mandi_prices = relationship("MandiPrice", back_populates="district")
    fpos = relationship("FPO", back_populates="district")


class Crop(Base):
    __tablename__ = "crops"
    id = Column(Integer, primary_key=True, index=True)
    name_en = Column(String(50), unique=True, nullable=False, index=True)
    name_hi = Column(String(100))
    name_mr = Column(String(100))
    name_te = Column(String(100))
    name_pa = Column(String(100))
    category = Column(String(50))
    mandi_prices = relationship("MandiPrice", back_populates="crop")


class Farmer(Base):
    __tablename__ = "farmers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20), unique=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"))
    land_hectares = Column(Float)
    language = Column(String(5), default="en")
    created_at = Column(DateTime, server_default=func.now())
    district = relationship("District", back_populates="farmers")
    query_logs = relationship("QueryLog", back_populates="farmer")
    alert_subscriptions = relationship("AlertSubscription", back_populates="farmer")
    scheme_eligibilities = relationship("SchemeEligibility", back_populates="farmer")


class MandiPrice(Base):
    __tablename__ = "mandi_prices"
    id = Column(Integer, primary_key=True, index=True)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False, index=True)
    modal_price = Column(Float, nullable=False)
    min_price = Column(Float)
    max_price = Column(Float)
    msp = Column(Float)
    date = Column(String(10), nullable=False, index=True)
    source = Column(String(50), default="seeded")
    crop = relationship("Crop", back_populates="mandi_prices")
    district = relationship("District", back_populates="mandi_prices")


class WeatherCache(Base):
    __tablename__ = "weather_cache"
    id = Column(Integer, primary_key=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    forecast_json = Column(Text)
    fetched_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime)


class FPO(Base):
    __tablename__ = "fpos"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False)
    lat = Column(Float)
    lon = Column(Float)
    contact = Column(String(50))
    commodity_focus = Column(String(200))
    district = relationship("District", back_populates="fpos")


class AlertSubscription(Base):
    __tablename__ = "alert_subscriptions"
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False)
    threshold_pct = Column(Float, nullable=False)
    direction = Column(String(10), nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    farmer = relationship("Farmer", back_populates="alert_subscriptions")


class QueryLog(Base):
    __tablename__ = "query_logs"
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"))
    raw_query = Column(Text)
    intent = Column(String(50))
    crop_id = Column(Integer, ForeignKey("crops.id"))
    district_id = Column(Integer, ForeignKey("districts.id"))
    response_ms = Column(Integer)
    channel = Column(String(20), default="web")
    created_at = Column(DateTime, server_default=func.now())
    farmer = relationship("Farmer", back_populates="query_logs")


class SchemeEligibility(Base):
    __tablename__ = "scheme_eligibility"
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    scheme = Column(String(50), nullable=False)
    eligible = Column(Boolean, nullable=False)
    checked_at = Column(DateTime, server_default=func.now())
    reason = Column(Text)
    farmer = relationship("Farmer", back_populates="scheme_eligibilities")

-- MandiBuddy Database Schema
-- Run: python scripts/seed.py to recreate and seed

CREATE TABLE IF NOT EXISTS districts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    state TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_districts_name ON districts(name);

CREATE TABLE IF NOT EXISTS crops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name_en TEXT NOT NULL UNIQUE,
    name_hi TEXT,
    name_mr TEXT,
    name_te TEXT,
    name_pa TEXT,
    category TEXT
);

CREATE INDEX IF NOT EXISTS idx_crops_name_en ON crops(name_en);

CREATE TABLE IF NOT EXISTS farmers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    district_id INTEGER REFERENCES districts(id),
    land_hectares REAL,
    language TEXT DEFAULT 'en',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_farmers_phone ON farmers(phone);

CREATE TABLE IF NOT EXISTS mandi_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    crop_id INTEGER NOT NULL REFERENCES crops(id),
    district_id INTEGER NOT NULL REFERENCES districts(id),
    modal_price REAL NOT NULL,
    min_price REAL,
    max_price REAL,
    msp REAL,
    date TEXT NOT NULL,
    source TEXT DEFAULT 'seeded'
);

CREATE INDEX IF NOT EXISTS idx_prices_crop_district ON mandi_prices(crop_id, district_id);
CREATE INDEX IF NOT EXISTS idx_prices_date ON mandi_prices(date);

CREATE TABLE IF NOT EXISTS weather_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    district_id INTEGER NOT NULL REFERENCES districts(id),
    forecast_json TEXT,
    fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME
);

CREATE TABLE IF NOT EXISTS fpos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    district_id INTEGER NOT NULL REFERENCES districts(id),
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    contact TEXT,
    commodity_focus TEXT
);

CREATE TABLE IF NOT EXISTS alert_subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id),
    crop_id INTEGER NOT NULL REFERENCES crops(id),
    threshold_pct REAL NOT NULL,
    direction TEXT NOT NULL CHECK(direction IN ('above','below')),
    active INTEGER DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS query_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER REFERENCES farmers(id),
    raw_query TEXT,
    intent TEXT,
    crop_id INTEGER REFERENCES crops(id),
    district_id INTEGER REFERENCES districts(id),
    response_ms INTEGER,
    channel TEXT DEFAULT 'web',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_query_logs_farmer ON query_logs(farmer_id);
CREATE INDEX IF NOT EXISTS idx_query_logs_created ON query_logs(created_at);

CREATE TABLE IF NOT EXISTS scheme_eligibility (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id),
    scheme TEXT NOT NULL,
    eligible INTEGER NOT NULL,
    checked_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reason TEXT
);

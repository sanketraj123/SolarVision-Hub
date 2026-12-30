CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    currency_unit TEXT NOT NULL DEFAULT 'INR (₹)',
    area_unit TEXT NOT NULL DEFAULT 'Square metres (m²)',
    energy_unit TEXT NOT NULL DEFAULT 'kWh',
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    latitude DOUBLE PRECISION NULL,
    longitude DOUBLE PRECISION NULL,
    roof_area_m2 DOUBLE PRECISION NOT NULL,
    usable_area_m2 DOUBLE PRECISION NOT NULL,
    system_size_kwp DOUBLE PRECISION NOT NULL,
    panel_count INTEGER NOT NULL,
    annual_energy_kwh DOUBLE PRECISION NOT NULL,
    annual_savings_inr DOUBLE PRECISION NOT NULL,
    installation_cost_inr DOUBLE PRECISION NOT NULL,
    payback_years DOUBLE PRECISION NOT NULL,
    co2_avoided_kg DOUBLE PRECISION NOT NULL,
    solar_status TEXT NOT NULL,
    live_solar INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_projects_user_created ON projects(user_id, created_at DESC);

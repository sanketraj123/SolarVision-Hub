import sqlite3
from contextlib import contextmanager
from typing import Any, Iterator

from config import DATABASE_URL, DB_PATH, PG_SCHEMA_PATH, SCHEMA_PATH


_db_initialized = False

FALLBACK_SQLITE_SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    latitude REAL NULL,
    longitude REAL NULL,
    roof_area_m2 REAL NOT NULL,
    usable_area_m2 REAL NOT NULL,
    system_size_kwp REAL NOT NULL,
    panel_count INTEGER NOT NULL,
    annual_energy_kwh REAL NOT NULL,
    annual_savings_inr REAL NOT NULL,
    installation_cost_inr REAL NOT NULL,
    payback_years REAL NOT NULL,
    co2_avoided_kg REAL NOT NULL,
    solar_status TEXT NOT NULL,
    live_solar INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_projects_user_created ON projects(user_id, created_at DESC);
"""

FALLBACK_PG_SCHEMA = """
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
"""


def _use_postgres() -> bool:
    return bool(DATABASE_URL)


class _DBWrapper:
    """Unified SQLite / PostgreSQL connection interface using '?' placeholders."""

    def __init__(self, conn: Any, is_postgres: bool) -> None:
        self._conn = conn
        self.is_postgres = is_postgres

    def _prepare_sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.is_postgres else sql

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> Any:
        return self._conn.execute(self._prepare_sql(sql), params)

    def insert_returning_id(self, sql: str, params: tuple[Any, ...] = ()) -> int:
        prepared = self._prepare_sql(sql)
        if self.is_postgres:
            row = self._conn.execute(f"{prepared.rstrip().rstrip(';')} RETURNING id", params).fetchone()
            return int(row["id"])
        cursor = self._conn.execute(prepared, params)
        return int(cursor.lastrowid)

    def commit(self) -> None:
        self._conn.commit()


def init_db(force: bool = False) -> None:
    """Apply the relational SQL schema for PostgreSQL (if configured) or SQLite."""
    global _db_initialized
    if _db_initialized and not force:
        return

    if _use_postgres():
        import psycopg

        schema_sql = (
            PG_SCHEMA_PATH.read_text(encoding="utf-8")
            if PG_SCHEMA_PATH.exists()
            else FALLBACK_PG_SCHEMA
        )
        with psycopg.connect(DATABASE_URL) as conn:
            conn.execute(schema_sql)
            conn.commit()
    else:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        schema_sql = (
            SCHEMA_PATH.read_text(encoding="utf-8")
            if SCHEMA_PATH.exists()
            else FALLBACK_SQLITE_SCHEMA
        )
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.executescript(schema_sql)
            conn.commit()

    _db_initialized = True


@contextmanager
def get_db() -> Iterator[_DBWrapper]:
    """Yield a database connection inside a committed/rolled-back transaction."""
    init_db()

    if _use_postgres():
        import psycopg
        from psycopg.rows import dict_row

        conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        wrapper = _DBWrapper(conn, is_postgres=True)
    else:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        wrapper = _DBWrapper(conn, is_postgres=False)

    try:
        yield wrapper
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_db_health() -> bool:
    """Verify database connectivity."""
    try:
        with get_db() as conn:
            conn.execute("SELECT 1").fetchone()
        return True
    except Exception:
        return False

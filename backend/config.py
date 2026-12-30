import os
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
DATABASE_DIR = PROJECT_ROOT / "database"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
IS_VERCEL = bool(os.getenv("VERCEL"))
DEFAULT_DB_PATH = (
    Path("/tmp/solarvision.db") if IS_VERCEL else (DATABASE_DIR / "solarvision.db")
)
DB_PATH = Path(os.getenv("SOLARVISION_DB_PATH", str(DEFAULT_DB_PATH)))
SCHEMA_PATH = DATABASE_DIR / "schema.sql"
PG_SCHEMA_PATH = DATABASE_DIR / "schema_pg.sql"

SESSION_TTL_HOURS = 24 * 7
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 300

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_URLS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)
NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/climatology/point"
HTTP_USER_AGENT = "SolarVision/1.0"

# Engineering assumptions matching SolarVision feasibility model
USABLE_ROOF_FACTOR = 0.80
PV_DENSITY_KWP_PER_M2 = 0.15
PANEL_WATTAGE_W = 550
PERFORMANCE_RATIO = 0.80
ELECTRICITY_RATE_INR_PER_KWH = 8.0
INSTALLATION_COST_INR_PER_KWP = 55000.0
GRID_EMISSION_FACTOR_KG_PER_KWH = 0.82
FALLBACK_DAILY_IRRADIANCE = 4.2

NUGEN_API_KEY = os.getenv("NUGEN_API_KEY", "").strip()
NUGEN_API_URL = os.getenv(
    "NUGEN_API_URL", "https://api.nugen.in/api/v3/inference/chat/completions"
).strip()
NUGEN_MODEL = os.getenv("NUGEN_MODEL", "nugen-flash-instruct").strip()

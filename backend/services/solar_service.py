import math
from datetime import datetime, timezone
from typing import Any

import httpx

from config import (
    ELECTRICITY_RATE_INR_PER_KWH,
    FALLBACK_DAILY_IRRADIANCE,
    GRID_EMISSION_FACTOR_KG_PER_KWH,
    HTTP_USER_AGENT,
    INSTALLATION_COST_INR_PER_KWP,
    NASA_POWER_URL,
    PANEL_WATTAGE_W,
    PERFORMANCE_RATIO,
    PV_DENSITY_KWP_PER_M2,
    USABLE_ROOF_FACTOR,
)


async def fetch_solar_resource(lat: float, lon: float) -> dict[str, Any]:
    params = {
        "parameters": "ALLSKY_SFC_SW_DWN",
        "community": "RE",
        "longitude": lon,
        "latitude": lat,
        "format": "JSON",
    }
    headers = {"User-Agent": HTTP_USER_AGENT, "Accept": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(NASA_POWER_URL, params=params, headers=headers)
        if response.status_code != 200:
            raise ValueError("NASA POWER unavailable")

        payload = response.json()
        param_data = (
            payload.get("properties", {})
            .get("parameter", {})
            .get("ALLSKY_SFC_SW_DWN")
        )
        if not isinstance(param_data, dict):
            raise ValueError("No solar data")

        ann = param_data.get("ANN")
        if isinstance(ann, (int, float)) and math.isfinite(ann) and ann > 0:
            daily = float(ann)
        else:
            monthly = [
                float(val)
                for month, val in param_data.items()
                if month != "ANN"
                and isinstance(val, (int, float))
                and math.isfinite(val)
                and val >= 0
            ]
            if not monthly:
                raise ValueError("Invalid solar data")
            daily = sum(monthly) / len(monthly)

        return {
            "daily": daily,
            "label": "NASA POWER climatology (average daily solar irradiance)",
            "live": True,
        }
    except (httpx.HTTPError, ValueError, TypeError):
        return {
            "daily": FALLBACK_DAILY_IRRADIANCE,
            "label": f"Engineering fallback: {FALLBACK_DAILY_IRRADIANCE} kWh/m²/day (assumed)",
            "live": False,
        }


async def run_solar_analysis(
    name: str,
    location: str,
    latitude: float,
    longitude: float,
    roof_area_m2: float,
    panel_wattage_w: int = PANEL_WATTAGE_W,
    electricity_rate_inr: float = ELECTRICITY_RATE_INR_PER_KWH,
) -> dict[str, Any]:
    solar = await fetch_solar_resource(latitude, longitude)

    usable = roof_area_m2 * USABLE_ROOF_FACTOR
    estimated_kwp = usable * PV_DENSITY_KWP_PER_M2
    panels = math.floor((estimated_kwp * 1000) / panel_wattage_w)
    kwp = panels * (panel_wattage_w / 1000.0)

    annual = kwp * solar["daily"] * 365.0 * PERFORMANCE_RATIO
    savings = annual * electricity_rate_inr
    cost = kwp * INSTALLATION_COST_INR_PER_KWP
    payback = (cost / savings) if savings else 0.0
    co2 = annual * GRID_EMISSION_FACTOR_KG_PER_KWH

    return {
        "name": name,
        "location": location,
        "latitude": latitude,
        "longitude": longitude,
        "roof": round(roof_area_m2, 2),
        "usable": round(usable, 2),
        "kwp": round(kwp, 2),
        "panels": panels,
        "annual": round(annual, 2),
        "savings": round(savings, 2),
        "cost": round(cost, 2),
        "payback": round(payback, 2),
        "co2": round(co2, 2),
        "dailyIrradiance": round(solar["daily"], 2),
        "solarStatus": solar["label"],
        "liveSolar": solar["live"],
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }

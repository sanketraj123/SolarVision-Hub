from fastapi import APIRouter, Query

from models.schemas import AnalyzeRequest, LocationRequest
from services.location_service import (
    fetch_building_footprints,
    geocode_location,
    suggest_locations,
)
from services.solar_service import run_solar_analysis


router = APIRouter(prefix="/api", tags=["analyze"])


@router.post("/location")
async def search_location(payload: LocationRequest) -> dict:
    return await geocode_location(payload.location)


@router.get("/location/suggest")
async def location_suggestions(q: str = Query(..., min_length=2, max_length=200)) -> dict:
    return {"suggestions": await suggest_locations(q)}


@router.get("/buildings")
async def get_buildings(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius: int = Query(default=1000, ge=200, le=2500),
) -> dict:
    return await fetch_building_footprints(lat, lon, radius=radius)


@router.post("/analyze")
async def analyze_rooftop(payload: AnalyzeRequest) -> dict:
    return await run_solar_analysis(
        name=payload.name,
        location=payload.location,
        latitude=payload.latitude,
        longitude=payload.longitude,
        roof_area_m2=payload.roof_area_m2,
        panel_wattage_w=payload.panel_wattage_w,
        electricity_rate_inr=payload.electricity_rate_inr,
    )

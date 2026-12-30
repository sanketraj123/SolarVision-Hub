from typing import Any

import httpx
from fastapi import HTTPException, status

from config import HTTP_USER_AGENT, NOMINATIM_URL, OVERPASS_URLS


async def geocode_location(location: str) -> dict[str, Any]:
    query = location.strip()
    if not query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Location query cannot be empty.",
        )

    params = {"q": query, "format": "jsonv2", "limit": 1}
    headers = {"User-Agent": HTTP_USER_AGENT, "Accept": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(NOMINATIM_URL, params=params, headers=headers)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Location service unavailable: {exc}",
        ) from exc

    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Location service returned HTTP {response.status_code}",
        )

    data = response.json()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Location not found",
        )

    top = data[0]
    return {
        "location": query,
        "latitude": float(top["lat"]),
        "longitude": float(top["lon"]),
        "display_name": top["display_name"],
    }


async def suggest_locations(query: str, limit: int = 5) -> list[dict[str, Any]]:
    cleaned = query.strip()
    if len(cleaned) < 2:
        return []

    params = {"q": cleaned, "format": "jsonv2", "limit": limit}
    headers = {"User-Agent": HTTP_USER_AGENT, "Accept": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(NOMINATIM_URL, params=params, headers=headers)
        if response.status_code != 200:
            return []
        data = response.json()
        return [
            {
                "display_name": item["display_name"],
                "latitude": float(item["lat"]),
                "longitude": float(item["lon"]),
            }
            for item in data
            if "lat" in item and "lon" in item and "display_name" in item
        ]
    except (httpx.HTTPError, ValueError, KeyError):
        return []


async def fetch_building_footprints(lat: float, lon: float, radius: int = 1000) -> dict[str, Any]:
    query = f'[out:json][timeout:20];way["building"](around:{radius},{lat},{lon});out geom;'
    headers = {"User-Agent": HTTP_USER_AGENT, "Accept": "application/json"}

    async with httpx.AsyncClient(timeout=18.0) as client:
        for overpass_url in OVERPASS_URLS:
            try:
                response = await client.get(
                    overpass_url, params={"data": query}, headers=headers
                )
                if response.status_code != 200:
                    continue
                payload = response.json()
            except (httpx.HTTPError, ValueError):
                continue

            buildings: list[dict[str, Any]] = []
            for element in payload.get("elements", []):
                geom = element.get("geometry")
                if not geom or len(geom) < 3:
                    continue
                tags = element.get("tags") or {}
                name = tags.get("name") or "OpenStreetMap Building"
                buildings.append(
                    {
                        "id": element.get("id"),
                        "name": name,
                        "points": [[pt["lat"], pt["lon"]] for pt in geom],
                    }
                )

            return {
                "available": True,
                "count": len(buildings),
                "buildings": buildings,
            }

    return {
        "available": False,
        "count": 0,
        "buildings": [],
        "message": "Building service unavailable. Satellite map remains active; draw a rooftop manually.",
    }

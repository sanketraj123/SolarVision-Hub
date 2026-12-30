from datetime import datetime, timezone
from typing import Any

from database.db import get_db
from models.schemas import ProjectCreateRequest


def _serialize_project(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "location": row["location"],
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "roof": row["roof_area_m2"],
        "usable": row["usable_area_m2"],
        "kwp": row["system_size_kwp"],
        "panels": row["panel_count"],
        "annual": row["annual_energy_kwh"],
        "savings": row["annual_savings_inr"],
        "cost": row["installation_cost_inr"],
        "payback": row["payback_years"],
        "co2": row["co2_avoided_kg"],
        "solarStatus": row["solar_status"],
        "liveSolar": bool(row["live_solar"]),
        "createdAt": row["created_at"],
    }


def list_projects_with_summary(user_id: int) -> dict[str, Any]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM projects
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()

        agg = conn.execute(
            """
            SELECT
                COUNT(*) AS total_projects,
                COALESCE(SUM(system_size_kwp), 0.0) AS total_capacity_kwp,
                COALESCE(SUM(annual_savings_inr), 0.0) AS total_annual_savings_inr
            FROM projects
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

    projects = [_serialize_project(row) for row in rows]
    return {
        "projects": projects,
        "summary": {
            "totalProjects": int(agg["total_projects"]),
            "analyzedRooftops": int(agg["total_projects"]),
            "totalCapacityKwp": round(float(agg["total_capacity_kwp"]), 1),
            "totalAnnualSavingsInr": round(float(agg["total_annual_savings_inr"]), 2),
        },
    }


def create_project(user_id: int, payload: ProjectCreateRequest) -> dict[str, Any]:
    created_at = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        project_id = conn.insert_returning_id(
            """
            INSERT INTO projects (
                user_id,
                name,
                location,
                latitude,
                longitude,
                roof_area_m2,
                usable_area_m2,
                system_size_kwp,
                panel_count,
                annual_energy_kwh,
                annual_savings_inr,
                installation_cost_inr,
                payback_years,
                co2_avoided_kg,
                solar_status,
                live_solar,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                payload.name.strip(),
                payload.location.strip(),
                payload.latitude,
                payload.longitude,
                payload.roof,
                payload.usable,
                payload.kwp,
                payload.panels,
                payload.annual,
                payload.savings,
                payload.cost,
                payload.payback,
                payload.co2,
                payload.solarStatus.strip(),
                1 if payload.liveSolar else 0,
                created_at,
            ),
        )
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()

    return _serialize_project(row)

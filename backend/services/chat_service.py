from typing import Any

import httpx

from config import NUGEN_API_KEY, NUGEN_API_URL, NUGEN_MODEL


def _format_inr(amount: float) -> str:
    return f"₹{round(amount):,}"


def _build_local_solar_answer(message: str, context: dict[str, Any]) -> str:
    q = message.lower()
    has_analysis = bool(context.get("hasAnalysis"))

    if not has_analysis:
        location = context.get("location") or "your target site"
        return (
            f"No rooftop analysis is active yet for {location}. "
            "Select an OpenStreetMap building footprint or draw a polygon/rectangle on the satellite map, "
            "then click Run Solar Analysis. Once calculated, I can explain your system size (kWp), "
            "550 W panel count, annual kWh yield, ₹8/kWh savings, ₹55,000/kWp capex, payback period, and CO₂ impact."
        )

    project_name = context.get("projectName", "your rooftop")
    location = context.get("location", "the selected location")
    roof_area = float(context.get("roofAreaM2", 0) or 0)
    usable_area = float(context.get("usableAreaM2", 0) or 0)
    kwp = float(context.get("systemSizeKwp", 0) or 0)
    panels = int(context.get("panelCount", 0) or 0)
    annual_kwh = float(context.get("annualEnergyKwh", 0) or 0)
    annual_savings = float(context.get("annualSavingsInr", 0) or 0)
    install_cost = float(context.get("installationCostInr", 0) or 0)
    payback = float(context.get("paybackYears", 0) or 0)
    co2_kg = float(context.get("co2AvoidedKg", 0) or 0)
    solar_source = context.get("solarResourceSource", "NASA POWER / engineering model")

    if any(word in q for word in ("payback", "roi", "cost", "price", "budget", "saving", "money", "tariff")):
        return (
            f"For {project_name} ({location}), a {kwp:.1f} kWp system ({panels} × 550 W panels) has an estimated "
            f"installed cost of {_format_inr(install_cost)} (at ₹55,000/kWp). Generating ~{annual_kwh:,.0f} kWh/year "
            f"at ₹8/kWh yields ~{_format_inr(annual_savings)}/year in savings, giving a simple payback of {payback:.1f} years. "
            "If your actual grid tariff is higher or central/state rooftop subsidies apply, payback can improve further."
        )

    if any(word in q for word in ("panel", "size", "kw", "kwp", "area", "roof", "capacity", "usable")):
        return (
            f"Out of {roof_area:.1f} m² measured roof area on {project_name}, the screening model reserves 80% "
            f"({usable_area:.1f} m²) as usable area to allow for walkways, parapet setbacks, and obstructions. "
            f"At 0.15 kWp/m², that fits {panels} complete 550 W modules for a {kwp:.1f} kWp array."
        )

    if any(word in q for word in ("co2", "carbon", "environment", "emission", "green")):
        return (
            f"Your {kwp:.1f} kWp array is projected to generate {annual_kwh:,.0f} kWh/year, avoiding roughly "
            f"{co2_kg / 1000:.2f} tonnes ({co2_kg:,.0f} kg) of CO₂ annually using a grid emission factor of 0.82 kg CO₂/kWh."
        )

    if any(word in q for word in ("shade", "shadow", "tilt", "angle", "direction", "orientation", "survey", "accuracy", "assumption")):
        return (
            f"This feasibility estimate uses {solar_source} and an 80% performance ratio (0.80 PR). "
            "Before installation, a site engineer should verify roof structural load, nearby parapet/tree shading, "
            "optimal south-facing tilt (~latitude angle in India), and local DISCOM net-metering limits."
        )

    return (
        f"Summary for {project_name} ({location}): {roof_area:.1f} m² roof ({usable_area:.1f} m² usable) supports "
        f"{kwp:.1f} kWp ({panels} panels), producing ~{annual_kwh:,.0f} kWh/year, ~{_format_inr(annual_savings)}/year savings, "
        f"~{payback:.1f}-year payback (est. cost {_format_inr(install_cost)}), and {(co2_kg / 1000):.1f} t/yr CO₂ avoided "
        f"({solar_source}). Ask me about payback, panel sizing, shading, or assumptions."
    )


async def generate_chat_reply(message: str, context: dict[str, Any]) -> str:
    if NUGEN_API_KEY:
        system_prompt = (
            "You are the SolarVision Assistant, a concise, accurate rooftop solar feasibility advisor. "
            "Use the provided JSON analysis context verbatim when discussing the user's rooftop. "
            "Keep answers screening-level, clear, and practical."
        )
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(
                    NUGEN_API_URL,
                    headers={
                        "Authorization": f"Bearer {NUGEN_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": NUGEN_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {
                                "role": "user",
                                "content": f"Analysis context: {context}\n\nUser question: {message}",
                            },
                        ],
                        "temperature": 0.3,
                    },
                )
            if response.status_code == 200:
                data = response.json()
                content = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if content:
                    return content
        except (httpx.HTTPError, ValueError, KeyError, IndexError):
            pass

    return _build_local_solar_answer(message, context)

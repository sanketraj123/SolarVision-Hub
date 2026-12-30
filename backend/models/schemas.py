from typing import Any, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    currency_unit: str = Field(default="INR (₹)", max_length=40)
    area_unit: str = Field(default="Square metres (m²)", max_length=40)
    energy_unit: str = Field(default="kWh", max_length=40)


class LocationRequest(BaseModel):
    location: str = Field(..., min_length=1, max_length=300)


class AnalyzeRequest(BaseModel):
    name: str = Field(default="Selected Rooftop", min_length=1, max_length=200)
    location: str = Field(..., min_length=1, max_length=300)
    latitude: float
    longitude: float
    roof_area_m2: float = Field(..., ge=10.0)
    panel_wattage_w: int = Field(default=550, ge=300, le=800)
    electricity_rate_inr: float = Field(default=8.0, gt=0.0, le=50.0)


class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    location: str = Field(..., min_length=1, max_length=300)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    roof: float = Field(..., ge=10.0)
    usable: float = Field(..., ge=0.0)
    kwp: float = Field(..., ge=0.0)
    panels: int = Field(..., ge=0)
    annual: float = Field(..., ge=0.0)
    savings: float = Field(..., ge=0.0)
    cost: float = Field(..., ge=0.0)
    payback: float = Field(..., ge=0.0)
    co2: float = Field(..., ge=0.0)
    solarStatus: str = Field(..., min_length=1, max_length=300)
    liveSolar: bool = False


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    context: dict[str, Any] = Field(default_factory=dict)

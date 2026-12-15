"""Request and response shapes. snake_case on the wire."""

from __future__ import annotations

from datetime import date as Date
from typing import Literal

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    features: dict[str, float | bool | None] = Field(
        description="One value per feature the loaded model expects (see GET /model). "
        "null is allowed and treated as missing."
    )


class ContributionOut(BaseModel):
    feature: str
    description: str
    value: float | None
    median: float
    contribution: float
    """Percentage points this feature moved the probability, versus its training median."""
    direction: Literal["raises", "lowers"]


class PredictResponse(BaseModel):
    probability: float = Field(ge=0.0, le=100.0)
    contributions: list[ContributionOut]
    model: str
    model_trained_at: str
    data_source: str


class FeatureOut(BaseModel):
    name: str
    description: str
    median: float


class ModelResponse(BaseModel):
    name: str
    trained_at: str
    data_source: str
    label: str
    features: list[FeatureOut]
    metrics: dict


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model_loaded: bool
    model: str | None = None
    model_trained_at: str | None = None
    data_source: str | None = None
    features: int | None = None
    districts: int
    detail: str | None = None


class ForecastRequest(BaseModel):
    province: str = Field(description="Province id as the dashboard sends it: punjab, sindh, kp, balochistan, ajk, gb, ict")
    district: str
    horizon: Literal["24h", "3d", "7d"]
    heavy_rain_now: bool = False
    date: Date | None = Field(default=None, description="Defaults to today in Pakistan")


class FactorOut(BaseModel):
    text: str
    direction: Literal["raises", "lowers"]
    weight: float
    points: float
    """Percentage points this factor moved the chance, versus a typical value."""


class RainDay(BaseModel):
    day: str
    mm: float
    ahead: bool
    source: Literal["recorded", "weather", "typical"] = "typical"
    """recorded: CHIRPS satellite rainfall · weather: Open-Meteo observations or forecast · typical: seasonal average"""


class FloodMonth(BaseModel):
    month: str
    pct: float | None


class ForecastResponse(BaseModel):
    level: Literal["Low", "Medium", "High", "Severe"]
    probability: float = Field(ge=0.0, le=100.0)
    kind: Literal["river", "flash"]
    horizon_probabilities: dict[str, float]
    factors: list[FactorOut]
    rainfall: list[RainDay]
    flood_months: list[FloodMonth]
    notes: list[str]
    date: str
    districts: list[str]
    model: str
    model_trained_at: str
    data_source: str

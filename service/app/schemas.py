"""Request and response shapes. snake_case on the wire."""

from __future__ import annotations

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


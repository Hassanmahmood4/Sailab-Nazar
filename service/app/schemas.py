"""Request and response shapes.

The response contract is fixed by the frontend — see the Backend section of
the repository README and ``lib/predict.ts``. Field names are snake_case on
the wire and converted once, in ``normalise()`` on the TypeScript side.

Two rules the frontend depends on:

- ``probability`` is 0–100. The level (Low/Medium/High/Severe) is derived
  there, in ``lib/risk.ts``, so the two sides cannot disagree on thresholds.
- ``factors`` are user-facing sentences, at most four, highest weight first.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Horizon = Literal["24h", "3d", "7d"]


class PredictRequest(BaseModel):
    province: str = Field(min_length=1, description="Province slug, e.g. 'sindh'.")
    district: str = Field(min_length=1, description="District name as listed in coverage.")
    horizon: Horizon = "3d"
    heavy_rain_now: bool = False


class FactorOut(BaseModel):
    text: str
    direction: Literal["raises", "lowers"]
    weight: float = Field(ge=0.0, le=1.0)


class RainfallDayOut(BaseModel):
    day: str
    mm: float
    forecast: bool


class PredictResponse(BaseModel):
    probability: float = Field(ge=0.0, le=100.0)
    river_stage_m: float
    flood_stage_m: float
    factors: list[FactorOut]
    rainfall: list[RainfallDayOut]
    issued_at: str

    observations: Literal["simulated", "live"]
    """Where the readings behind this forecast came from. The interface
    says so out loud when they are not live."""

    model_trained_at: str
    horizon: Horizon


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model_loaded: bool
    model_trained_at: str | None = None
    data_source: str | None = None
    districts: int
    detail: str | None = None


class RecordedFloodOut(BaseModel):
    """One season this district is on record as having flooded."""

    year: int
    event: str
    deaths: int
    people_affected: int
    flood_type: str
    source: str


class HistoryResponse(BaseModel):
    """Seasonal likelihood from observations — not the daily forecast.

    ``typical_season_pct`` and ``wettest_season_pct`` are the modelled
    chance that this district records a *major, reportable* flood across a
    whole monsoon, evaluated on two seasons it actually had: its median
    monsoon, and its wettest since 1981. They answer a different question
    from ``PredictResponse.probability`` and must be labelled as such
    wherever both appear.
    """

    district: str
    seasons_on_record: int
    recorded_floods: list[RecordedFloodOut]
    typical_season_pct: float = Field(ge=0.0, le=100.0)
    wettest_season_pct: float = Field(ge=0.0, le=100.0)
    typical_monsoon_mm: float
    wettest_monsoon_mm: float
    wettest_max_3d_mm: float
    wettest_year: int
    basis: str
    trained_at: str
    rows: int
    positives: int

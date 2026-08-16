"""Sailab Nazar prediction service.

    uvicorn app.main:app --reload --port 8010

Endpoints:

    GET  /health      model state, district count, where readings come from
    GET  /districts   the coverage table the model was trained against
    GET  /metrics     held-out test metrics for the loaded model
    POST /predict     the forecast the dashboard renders

The dashboard calls ``/predict`` straight from the browser, so CORS has to
allow the frontend origin. Set ``ALLOWED_ORIGINS`` in production; it
defaults to localhost for development.
"""

from __future__ import annotations

import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import districts as coverage
from . import history as seasonal
from .explain import Context, contributions, to_factors
from .features import build_row
from .model import ModelUnavailable, load
from .providers import SimulatedObservations
from .schemas import (
    HealthResponse,
    HistoryResponse,
    PredictRequest,
    PredictResponse,
)

METRICS_PATH = Path(__file__).resolve().parents[1] / "artifacts" / "metrics.json"

ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
).split(",")

app = FastAPI(
    title="Sailab Nazar prediction service",
    version="1.0.0",
    summary="District flood risk for Pakistan, at 24-hour, 3-day, and weekly horizons.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

observations = SimulatedObservations()


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Never fails. A service that cannot load its model still says so."""
    try:
        bundle = load()
    except ModelUnavailable as exc:
        return HealthResponse(
            status="degraded",
            model_loaded=False,
            districts=len(coverage.all_districts()),
            detail=str(exc),
        )

    return HealthResponse(
        status="ok",
        model_loaded=True,
        model_trained_at=bundle.trained_at,
        data_source=bundle.data_source,
        districts=len(coverage.all_districts()),
    )


@app.get("/districts")
def list_districts() -> dict:
    """The coverage table, exported from lib/geography.ts."""
    return {
        "provinces": coverage.provinces(),
        "districts": [
            {
                "province": d.province,
                "name": d.name,
                "lat": d.lat,
                "lng": d.lng,
                "river": d.river,
                "exposure": d.exposure,
            }
            for d in coverage.all_districts()
        ],
    }


@app.get("/metrics")
def metrics() -> dict:
    """Held-out performance of the loaded model, as written by training."""
    if not METRICS_PATH.exists():
        raise HTTPException(status_code=503, detail="No metrics written yet. Train the model.")
    return json.loads(METRICS_PATH.read_text())


@app.get("/history/{province}/{district}", response_model=HistoryResponse)
def history(province: str, district: str) -> HistoryResponse:
    """Seasonal flood likelihood for one district, from the observed record.

    Separate from /predict on purpose. This one is trained on real NDMA and
    PDNA damage reporting and answers a whole-season question; /predict runs
    the simulated daily hydrology. Mixing them into a single number would
    hide which half of the answer has observations behind it.
    """
    place = coverage.find(province, district)
    if place is None:
        raise HTTPException(status_code=404, detail=f"No coverage for {district}.")

    try:
        return HistoryResponse(**seasonal.summary(place.name))
    except seasonal.HistoryUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest) -> PredictResponse:
    district = coverage.find(request.province, request.district)
    if district is None:
        # The frontend turns 404 into "no model coverage for that district"
        # and suggests a neighbour, so this status is load-bearing.
        raise HTTPException(
            status_code=404,
            detail=f"No coverage for {request.district} in {request.province}.",
        )

    try:
        bundle = load()
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    today = date.today()
    try:
        observation = observations.observe(district, request.horizon, today)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    row = build_row(
        stage_m=observation.stage_m,
        flood_stage_m=observation.flood_stage_m,
        stage_3d_ago_m=observation.stage_3d_ago_m,
        rain_district_7d_mm=observation.rain_district_7d_mm,
        rain_upstream_7d_mm=observation.rain_upstream_7d_mm,
        rain_forecast_mm=observation.rain_forecast_mm,
        soil_saturation=observation.soil_saturation,
        exposure=district.exposure,
        horizon=request.horizon,
        season_weight=observation.season_weight,
        heavy_rain_now=request.heavy_rain_now,
    )

    probability, per_feature = contributions(bundle.model, row, bundle.medians)
    factors = to_factors(
        per_feature,
        row,
        bundle.medians,
        Context(district=district, observation=observation, horizon=request.horizon),
    )

    # Isotonic calibration saturates: it will happily return exactly 0.0 or
    # 1.0 for rows outside the range it was fitted on. No flood forecast is
    # entitled to that claim, so the ends are clipped rather than printed.
    percent = min(99.0, max(0.4, probability * 100.0))

    return PredictResponse(
        probability=round(percent, 1),
        river_stage_m=observation.stage_m,
        flood_stage_m=observation.flood_stage_m,
        factors=[
            {"text": f.text, "direction": f.direction, "weight": f.weight} for f in factors
        ],
        rainfall=[
            {"day": d.day, "mm": d.mm, "forecast": d.forecast} for d in observation.rainfall
        ],
        issued_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        observations=observation.source,
        model_trained_at=bundle.trained_at,
        horizon=request.horizon,
    )

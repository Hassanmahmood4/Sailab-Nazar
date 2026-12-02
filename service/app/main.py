"""Sailab Nazar prediction service.

    uvicorn app.main:app --reload --port 8010

Endpoints:

    GET  /health      model state; never fails
    GET  /model       the feature list the loaded model expects
    GET  /metrics     held-out test metrics written by training
    GET  /districts   the district coverage table
    POST /predict     score one row of features
    POST /forecast    the dashboard's question: province, district, date, window, heavy rain

The model is trained outside this repository (Colab / notebook) and copied
in as ``artifacts/model.joblib``; see ``app/model.py`` for its format.
Nothing here is specific to a dataset.
"""

from __future__ import annotations

import json
import math
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import districts as coverage
from . import forecast as fc
from .model import ModelUnavailable, load
from .schemas import (
    ForecastRequest,
    ForecastResponse,
    HealthResponse,
    ModelResponse,
    PredictRequest,
    PredictResponse,
)

PAKISTAN = timezone(timedelta(hours=5))

METRICS_PATH = Path(__file__).resolve().parents[1] / "artifacts" / "metrics.json"

ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
).split(",")

app = FastAPI(
    title="Sailab Nazar prediction service",
    version="2.0.0",
    summary="Serves a flood-risk model trained in a notebook.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def bundle_or_503():
    try:
        return load()
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    districts = len(coverage.all_districts())
    try:
        bundle = load()
    except ModelUnavailable as exc:
        return HealthResponse(
            status="degraded", model_loaded=False, districts=districts, detail=str(exc)
        )
    return HealthResponse(
        status="ok",
        model_loaded=True,
        model=bundle.name,
        model_trained_at=bundle.trained_at,
        data_source=bundle.data_source,
        features=len(bundle.features),
        districts=districts,
    )


@app.get("/model", response_model=ModelResponse)
def model_info() -> ModelResponse:
    bundle = bundle_or_503()
    return ModelResponse(
        name=bundle.name,
        trained_at=bundle.trained_at,
        data_source=bundle.data_source,
        label=bundle.label,
        features=[
            {"name": f.name, "description": f.description, "median": bundle.medians[f.name]}
            for f in bundle.features
        ],
        metrics=bundle.metrics,
    )


@app.get("/metrics")
def metrics() -> dict:
    """Held-out metrics: artifacts/metrics.json if present, else the bundle's own."""
    if METRICS_PATH.exists():
        return json.loads(METRICS_PATH.read_text())
    bundle = bundle_or_503()
    if not bundle.metrics:
        raise HTTPException(status_code=404, detail="The loaded model carries no metrics.")
    return bundle.metrics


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


@app.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest) -> PredictResponse:
    bundle = bundle_or_503()

    expected = set(bundle.feature_names)
    given = set(request.features)
    missing, unknown = sorted(expected - given), sorted(given - expected)
    if missing or unknown:
        raise HTTPException(
            status_code=422,
            detail={"missing_features": missing, "unknown_features": unknown},
        )

    values = {
        n: math.nan if request.features[n] is None else float(request.features[n])
        for n in bundle.feature_names
    }
    probability, per_feature = bundle.contributions(values)

    descriptions = {f.name: f.description for f in bundle.features}
    contributions = sorted(
        (
            {
                "feature": n,
                "description": descriptions[n],
                "value": None if math.isnan(values[n]) else values[n],
                "median": bundle.medians[n],
                "contribution": round(c * 100.0, 2),
                "direction": "raises" if c >= 0 else "lowers",
            }
            for n, c in per_feature.items()
        ),
        key=lambda r: abs(r["contribution"]),
        reverse=True,
    )

    return PredictResponse(
        probability=round(probability * 100.0, 2),
        contributions=contributions,
        model=bundle.name,
        model_trained_at=bundle.trained_at,
        data_source=bundle.data_source,
    )


@app.post("/forecast", response_model=ForecastResponse)
def forecast(request: ForecastRequest) -> ForecastResponse:
    bundle = bundle_or_503()
    when = request.date or datetime.now(PAKISTAN).date()
    try:
        result = fc.forecast(
            bundle, request.province, request.district, request.horizon, request.heavy_rain_now, when
        )
    except fc.UnknownDistrict as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except fc.NotAFloodModel as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ForecastResponse(
        **result,
        model=bundle.name,
        model_trained_at=bundle.trained_at,
        data_source=bundle.data_source,
    )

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

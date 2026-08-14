"""Contract tests.

These check the promises the frontend actually depends on, not the model's
accuracy — that lives in artifacts/metrics.json and is measured on held-out
years by ``training/train.py``.

    python -m pytest service/tests -q
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import history as seasonal
from app.districts import all_districts, find
from app.explain import MAX_FACTORS, TEMPLATES, Context, contributions, to_factors
from app.features import FEATURES, build_row
from app.main import app
from app.model import load
from app.providers import SimulatedObservations

client = TestClient(app)


def payload(**overrides) -> dict:
    return {
        "province": "sindh",
        "district": "Dadu",
        "horizon": "3d",
        "heavy_rain_now": False,
        **overrides,
    }


def test_health_reports_a_loaded_model() -> None:
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["districts"] == len(all_districts())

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


def test_bundle_features_match_the_code() -> None:
    """The one silent failure worth a test of its own: a stale bundle would
    score columns in the wrong order and never raise."""
    assert tuple(load().features) == FEATURES


def test_predict_returns_the_documented_shape() -> None:
    body = client.post("/predict", json=payload()).json()

    assert 0.0 <= body["probability"] <= 100.0
    assert body["flood_stage_m"] > 0
    assert body["observations"] in {"simulated", "live"}
    assert 1 <= len(body["factors"]) <= MAX_FACTORS

    weights = [f["weight"] for f in body["factors"]]
    assert weights == sorted(weights, reverse=True), "factors must be heaviest first"
    assert all(0.0 <= w <= 1.0 for w in weights)
    assert all(f["direction"] in {"raises", "lowers"} for f in body["factors"])
    assert all(f["text"][0].isupper() or f["text"][0].isdigit() for f in body["factors"])


@pytest.mark.parametrize("horizon,observed,forecast", [("24h", 7, 1), ("3d", 7, 3), ("7d", 7, 7)])
def test_rainfall_series_covers_the_week_then_the_horizon(
    horizon: str, observed: int, forecast: int
) -> None:
    body = client.post("/predict", json=payload(horizon=horizon)).json()
    days = body["rainfall"]

    assert len(days) == observed + forecast
    assert [d["forecast"] for d in days] == [False] * observed + [True] * forecast
    assert [d["day"] for d in days] == sorted(d["day"] for d in days), "oldest first"
    assert all(d["mm"] >= 0 for d in days)


def test_unknown_district_is_404_not_500() -> None:
    """The dashboard turns 404 into a specific message and suggests a
    neighbouring district, so the status code is load-bearing."""
    assert client.post("/predict", json=payload(district="Atlantis")).status_code == 404


def test_unknown_horizon_is_rejected() -> None:
    assert client.post("/predict", json=payload(horizon="fortnight")).status_code == 422


def test_probability_never_claims_certainty() -> None:
    """Isotonic calibration saturates at exactly 0 and 1. No forecast should."""
    for province, district in [("punjab", "Lahore"), ("sindh", "Dadu")]:
        body = client.post("/predict", json=payload(province=province, district=district)).json()
        assert 0.0 < body["probability"] < 100.0


def test_longer_horizon_never_lowers_risk() -> None:
    """More days is strictly more chances to cross flood stage.

    Checked across the whole coverage table, because this failed for 6 of 76
    districts when each horizon drew its own forecast error: a 7-day window
    could come back drier than the 3-day window nested inside it. The error
    is now drawn per forecast day, so the windows nest.
    """
    failures: list[str] = []
    for district in all_districts():
        probabilities = [
            client.post(
                "/predict",
                json=payload(province=district.province, district=district.name, horizon=h),
            ).json()["probability"]
            for h in ("24h", "3d", "7d")
        ]
        if probabilities != sorted(probabilities):
            failures.append(f"{district.name} {probabilities}")

    assert not failures, "longer horizon lowered risk: " + "; ".join(failures)


def test_forecast_windows_nest() -> None:
    """The 3-day forecast must contain the 24-hour one, day for day."""
    series = {
        horizon: client.post("/predict", json=payload(horizon=horizon)).json()["rainfall"]
        for horizon in ("24h", "3d", "7d")
    }
    for shorter, longer in (("24h", "3d"), ("3d", "7d")):
        a = [(d["day"], d["mm"]) for d in series[shorter]]
        b = [(d["day"], d["mm"]) for d in series[longer]]
        assert a == b[: len(a)], f"{shorter} is not a prefix of {longer}"


def test_observed_week_does_not_depend_on_the_horizon() -> None:
    """What already happened cannot change because you asked a different
    question. The frontend fallback had this same defect."""
    weeks = {
        horizon: [
            (d["day"], d["mm"])
            for d in client.post("/predict", json=payload(horizon=horizon)).json()["rainfall"]
            if not d["forecast"]
        ]
        for horizon in ("24h", "3d", "7d")
    }
    assert weeks["24h"] == weeks["3d"] == weeks["7d"]


def test_heavy_rain_report_does_not_lower_risk() -> None:
    dry = client.post("/predict", json=payload(heavy_rain_now=False)).json()["probability"]
    wet = client.post("/predict", json=payload(heavy_rain_now=True)).json()["probability"]
    assert wet >= dry

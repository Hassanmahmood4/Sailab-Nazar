"""API contract tests.

The real model is trained in a notebook, outside this repository, so these
tests build a small stand-in bundle in the same format (see app/model.py)
and check the service around it: loading, /predict validation,
contributions, and behaviour when no model is present.

    python -m pytest tests -q
"""

from __future__ import annotations

import joblib
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sklearn.ensemble import HistGradientBoostingClassifier

from app import model as model_module
from app.districts import all_districts, find
from app.main import app

FEATURES = [
    {"name": "rain_mm", "description": "Recent rainfall"},
    {"name": "elevation_m", "description": "Ground elevation"},
    {"name": "noise", "description": "Unrelated reading"},
]


def stand_in_bundle() -> dict:
    rng = np.random.default_rng(0)
    n = 4000
    X = np.column_stack(
        [rng.gamma(2.0, 20.0, n), rng.uniform(0, 500, n), rng.normal(size=n)]
    )
    z = -4 + X[:, 0] / 25 - X[:, 1] / 150
    y = (rng.random(n) < 1 / (1 + np.exp(-z))).astype(int)
    clf = HistGradientBoostingClassifier(max_iter=60, monotonic_cst=[1, -1, 0], random_state=0)
    clf.fit(X, y)
    return {
        "model": clf,
        "name": "test-model",
        "features": FEATURES,
        "medians": {f["name"]: float(np.median(X[:, i])) for i, f in enumerate(FEATURES)},
        "label": "flooded",
        "trained_at": "2026-12-02T00:00:00+00:00",
        "data_source": "synthetic test data",
        "metrics": {"roc_auc": 0.9},
    }


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("model")
    joblib.dump(stand_in_bundle(), tmp / "model.joblib")
    mp = pytest.MonkeyPatch()
    mp.setenv("MODEL_PATH", str(tmp / "model.joblib"))
    mp.setattr("app.main.METRICS_PATH", tmp / "metrics.json")
    model_module.load.cache_clear()
    yield TestClient(app)
    mp.undo()
    model_module.load.cache_clear()


def row(**overrides) -> dict:
    return {"rain_mm": 40.0, "elevation_m": 200.0, "noise": 0.0, **overrides}


def test_health_reports_the_loaded_model(client) -> None:
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["model"] == "test-model"
    assert body["features"] == len(FEATURES)


def test_model_endpoint_lists_the_features(client) -> None:
    body = client.get("/model").json()
    assert [f["name"] for f in body["features"]] == [f["name"] for f in FEATURES]
    assert body["label"] == "flooded"


def test_metrics_fall_back_to_the_bundle(client) -> None:
    assert client.get("/metrics").json() == {"roc_auc": 0.9}


def test_predict_returns_probability_and_contributions(client) -> None:
    body = client.post("/predict", json={"features": row()}).json()
    assert 0.0 <= body["probability"] <= 100.0
    assert {c["feature"] for c in body["contributions"]} == {f["name"] for f in FEATURES}
    weights = [abs(c["contribution"]) for c in body["contributions"]]
    assert weights == sorted(weights, reverse=True)


def test_more_rain_never_lowers_risk(client) -> None:
    def p(**kw) -> float:
        return client.post("/predict", json={"features": row(**kw)}).json()["probability"]

    assert p(rain_mm=150.0) >= p(rain_mm=10.0)


def test_missing_values_are_accepted(client) -> None:
    assert client.post("/predict", json={"features": row(noise=None)}).status_code == 200


def test_wrong_features_are_422(client) -> None:
    res = client.post("/predict", json={"features": {"rain_mm": 1.0, "bogus": 2.0}})
    assert res.status_code == 422
    detail = res.json()["detail"]
    assert "elevation_m" in detail["missing_features"]
    assert detail["unknown_features"] == ["bogus"]


def test_no_model_is_503_not_500(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("MODEL_PATH", str(tmp_path / "absent.joblib"))
    model_module.load.cache_clear()
    c = TestClient(app)
    assert c.get("/health").json()["status"] == "degraded"
    assert c.post("/predict", json={"features": row()}).status_code == 503
    model_module.load.cache_clear()


def test_bundle_without_medians_is_rejected(monkeypatch, tmp_path) -> None:
    bundle = stand_in_bundle()
    del bundle["medians"]["noise"]
    joblib.dump(bundle, tmp_path / "bad.joblib")
    monkeypatch.setenv("MODEL_PATH", str(tmp_path / "bad.joblib"))
    model_module.load.cache_clear()
    body = TestClient(app).get("/health").json()
    assert body["status"] == "degraded" and "noise" in body["detail"]
    model_module.load.cache_clear()


def test_district_table_matches_the_frontend_export() -> None:
    """service/app/data/districts.json is generated from lib/geography.ts."""
    districts = all_districts()
    assert len(districts) == 76
    assert find("sindh", "Dadu") is not None
    assert find("sindh", "dadu") is not None, "lookup should be case-insensitive"
    assert find("punjab", "Dadu") is None, "province must be part of the key"
    assert all(0.0 <= d.exposure <= 1.0 for d in districts)


# ── /forecast against the real trained model, when it is present ─────────

REAL_MODEL = model_module.DEFAULT_PATH


@pytest.fixture(scope="module")
def real_client():
    if not REAL_MODEL.exists():
        pytest.skip("no trained model in service/artifacts")
    mp = pytest.MonkeyPatch()
    mp.setenv("MODEL_PATH", str(REAL_MODEL))
    model_module.load.cache_clear()
    yield TestClient(app)
    mp.undo()
    model_module.load.cache_clear()


def test_forecast_answers_every_dashboard_district(real_client):
    for d in all_districts():
        r = real_client.post("/forecast", json={
            "province": d.province, "district": d.name, "horizon": "3d",
            "heavy_rain_now": True, "date": "2026-08-15",
        })
        assert r.status_code == 200, (d.name, r.text)
        body = r.json()
        assert 0 < body["probability"] <= 100, d.name
        assert body["kind"] in ("river", "flash")


def test_forecast_longer_window_never_lower_and_heavy_rain_never_lowers(real_client):
    for d in all_districts()[::5]:
        out = {}
        for heavy in (False, True):
            r = real_client.post("/forecast", json={
                "province": d.province, "district": d.name, "horizon": "7d",
                "heavy_rain_now": heavy, "date": "2026-07-20",
            }).json()
            hp = r["horizon_probabilities"]
            assert hp["24h"] <= hp["3d"] <= hp["7d"], (d.name, hp)
            out[heavy] = hp["7d"]
        assert out[True] >= out[False], d.name


def test_forecast_shape(real_client):
    r = real_client.post("/forecast", json={
        "province": "sindh", "district": "Jacobabad", "horizon": "7d", "heavy_rain_now": True, "date": "2026-08-20",
    }).json()
    assert r["level"] in ("Low", "Medium", "High", "Severe")
    assert len(r["rainfall"]) == 7 + 7 and sum(x["ahead"] for x in r["rainfall"]) == 7
    assert len(r["flood_months"]) == 12
    assert 1 <= len(r["factors"]) <= 4
    assert r["districts"] == ["Jacobabad"]


def test_forecast_unknown_district_is_404(real_client):
    r = real_client.post("/forecast", json={"province": "sindh", "district": "Atlantis", "horizon": "3d"})
    assert r.status_code == 404

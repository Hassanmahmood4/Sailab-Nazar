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


def test_predictions_are_stable_within_a_day() -> None:
    """Two readers checking the same district must see the same answer."""
    first = client.post("/predict", json=payload()).json()
    second = client.post("/predict", json=payload()).json()
    assert first["probability"] == second["probability"]
    assert [f["text"] for f in first["factors"]] == [f["text"] for f in second["factors"]]


def test_factor_direction_agrees_with_its_wording() -> None:
    """A line reading "90 mm of rain fell" must never be tagged as lowering
    risk. Checked across the whole coverage table, not one district.

    Each emitted sentence is mapped back to the feature and phrasing that
    produced it, then checked against the model's sign for that feature.
    """
    bundle = load()
    observations = SimulatedObservations()
    today = date.today()

    for district in all_districts():
        observation = observations.observe(district, "3d", today)
        row = build_row(
            stage_m=observation.stage_m,
            flood_stage_m=observation.flood_stage_m,
            stage_3d_ago_m=observation.stage_3d_ago_m,
            rain_district_7d_mm=observation.rain_district_7d_mm,
            rain_upstream_7d_mm=observation.rain_upstream_7d_mm,
            rain_forecast_mm=observation.rain_forecast_mm,
            soil_saturation=observation.soil_saturation,
            exposure=district.exposure,
            horizon="3d",
            season_weight=observation.season_weight,
            heavy_rain_now=False,
        )
        _, per_feature = contributions(bundle.model, row, bundle.medians)
        context = Context(district=district, observation=observation, horizon="3d")
        factors = to_factors(per_feature, row, bundle.medians, context)

        assert factors, f"{district.name} produced no factors"

        values = dict(zip(FEATURES, row.to_vector()))

        # sentence -> (feature, was the above-median phrasing used)
        origin: dict[str, tuple[str, bool]] = {}
        for name, (above, below) in TEMPLATES.items():
            origin.setdefault(above(context), (name, True))
            origin.setdefault(below(context), (name, False))

        for factor in factors:
            assert factor.text in origin, f"untraceable factor: {factor.text!r}"
            name, used_above_phrasing = origin[factor.text]

            assert used_above_phrasing == (values[name] > bundle.medians[name]), (
                f"{district.name}: {name} phrasing does not match its value"
            )
            assert (factor.direction == "raises") == used_above_phrasing, (
                f"{district.name}: {name} reads as "
                f"{'high' if used_above_phrasing else 'low'} but was tagged "
                f"{factor.direction}"
            )


def test_occlusion_contributions_are_finite_and_signed() -> None:
    bundle = load()
    district = find("sindh", "Dadu")
    assert district is not None
    observation = SimulatedObservations().observe(district, "7d", date.today())
    row = build_row(
        stage_m=observation.stage_m,
        flood_stage_m=observation.flood_stage_m,
        stage_3d_ago_m=observation.stage_3d_ago_m,
        rain_district_7d_mm=observation.rain_district_7d_mm,
        rain_upstream_7d_mm=observation.rain_upstream_7d_mm,
        rain_forecast_mm=observation.rain_forecast_mm,
        soil_saturation=observation.soil_saturation,
        exposure=district.exposure,
        horizon="7d",
        season_weight=observation.season_weight,
        heavy_rain_now=True,
    )
    probability, per_feature = contributions(bundle.model, row, bundle.medians)

    assert 0.0 <= probability <= 1.0
    assert set(per_feature) == set(FEATURES)
    assert all(np.isfinite(v) for v in per_feature.values())


def test_district_table_matches_the_frontend_export() -> None:
    """service/app/data/districts.json is generated from lib/geography.ts.
    If someone hand-edits one side, this is where it shows up."""
    districts = all_districts()
    assert len(districts) == 76
    assert find("sindh", "Dadu") is not None
    assert find("sindh", "dadu") is not None, "lookup should be case-insensitive"
    assert find("punjab", "Dadu") is None, "province must be part of the key"
    assert all(0.0 <= d.exposure <= 1.0 for d in districts)


# ── the seasonal model, fitted on the observed record ─────────────────


def test_history_endpoint_returns_the_recorded_seasons() -> None:
    """Rajanpur is in the damage record for 2010, 2022 and 2025."""
    response = client.get("/history/punjab/Rajanpur")
    assert response.status_code == 200

    body = response.json()
    assert body["district"] == "Rajanpur"
    assert [f["year"] for f in body["recorded_floods"]] == [2010, 2022, 2025]
    assert body["seasons_on_record"] == 16
    assert body["positives"] == 24, "24 covered district-seasons carry a recorded flood"
    assert body["wettest_monsoon_mm"] > body["typical_monsoon_mm"]


def test_history_ranks_a_floodplain_district_above_an_upland_one() -> None:
    plain = client.get("/history/sindh/Dadu").json()
    upland = client.get("/history/balochistan/Quetta").json()

    assert plain["typical_season_pct"] > upland["typical_season_pct"]
    assert plain["wettest_season_pct"] > upland["wettest_season_pct"]


def test_history_rises_with_the_monsoon() -> None:
    """A district's wettest season on record can only raise the answer."""
    for province, district in [("sindh", "Dadu"), ("punjab", "Lahore"), ("kp", "Swat")]:
        body = client.get(f"/history/{province}/{district}").json()
        assert body["wettest_season_pct"] >= body["typical_season_pct"]
        assert 0.0 < body["typical_season_pct"] <= 100.0


def test_history_404s_outside_coverage() -> None:
    assert client.get("/history/punjab/Atlantis").status_code == 404


def test_seasonal_bundle_matches_the_serving_contract() -> None:
    """The bundle is shipped, not rebuilt, so the one thing worth asserting
    is that it still answers to the feature list app/history.py scores with."""
    bundle = seasonal.load()

    assert tuple(bundle.features) == seasonal.SEASONAL_FEATURES
    assert bundle.rows == 1216 and bundle.positives == 24
    assert len(bundle.profiles) == 76, "every covered district ships a season profile"

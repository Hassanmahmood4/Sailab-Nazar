"""Seasonal flood likelihood, from observed rainfall and the damage record.

This is the one model in the service fitted on real observations. It
answers a coarser question than ``/predict`` does, and the two must never
be presented as the same claim:

    /predict   simulated daily hydrology   ->  will this district cross
                                               flood stage in 1/3/7 days
    /history   NASA POWER rainfall +       ->  does this district record a
               NDMA/PDNA damage record         major flood in a monsoon
                                               that runs this wet

Inputs, both real:

- **NASA POWER daily rainfall, 1981-2025**, pulled at all 76 district
  headquarters. 1981-2009 sets each district's climatology; 2010-2025 is
  the labelled panel.
- **NDMA / PDNA district damage record, 2010-2025**, supplying the labels.

Serving needs no live feed. Each district ships two observed season
profiles — its median monsoon and its wettest on record — so the interface
can show what a normal year and a 2022-scale year mean *for that place*.

Limits, inherited from the record and repeated wherever the number is
shown: presence-only labels (absence means no *reported* event), 24
positive district-seasons, and four event years carrying all of them.
"""

from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "artifacts" / "seasonal_model.joblib"
DATA = ROOT / "data"

# The seasonal feature contract, the way app/features.py is the daily one.
# It lives in app/ because the deployed image ships app/ and not training/.
SEASONAL_FEATURES: tuple[str, ...] = (
    "monsoon_ratio",
    "basin_z",
    "exposure",
    "prior_events",
)


class HistoryUnavailable(RuntimeError):
    """No seasonal bundle on disk. /predict is unaffected."""


@dataclass(frozen=True)
class SeasonalBundle:
    model: object
    features: list[str]
    profiles: dict
    feature_min: list[float]
    feature_max: list[float]
    trained_at: str
    rows: int
    positives: int
    years: list[int]


@lru_cache(maxsize=1)
def load() -> SeasonalBundle:
    path = Path(os.environ.get("SEASONAL_MODEL_PATH", DEFAULT_PATH))
    if not path.exists():
        raise HistoryUnavailable(
            f"No seasonal model at {path}. Run:  python -m training.fetch_rainfall "
            "&& python -m training.build_rainfall && python -m training.train_seasonal"
        )

    raw = joblib.load(path)
    bundle = SeasonalBundle(
        model=raw["model"],
        features=list(raw["features"]),
        profiles=dict(raw["profiles"]),
        feature_min=list(raw["feature_min"]),
        feature_max=list(raw["feature_max"]),
        trained_at=raw["trained_at"],
        rows=int(raw["rows"]),
        positives=int(raw["positives"]),
        years=list(raw["years"]),
    )
    if tuple(bundle.features) != SEASONAL_FEATURES:
        raise HistoryUnavailable(
            "Seasonal bundle does not match app/history.py SEASONAL_FEATURES. "
            "Retrain:  python -m training.train_seasonal"
        )
    return bundle


@lru_cache(maxsize=1)
def record() -> dict[str, list[dict]]:
    """District -> the seasons it is on record as having flooded."""
    out: dict[str, list[dict]] = {}
    with open(DATA / "pakistan_flood_damage_district_level.csv") as fh:
        for row in csv.DictReader(fh):
            out.setdefault(row["district"].strip(), []).append({
                "year": int(row["year"]),
                "event": row["flood_event"],
                "deaths": int(row["deaths"]),
                "people_affected": int(row["people_affected"]),
                "flood_type": row["flood_type"],
                "source": row["source"],
            })
    for events in out.values():
        events.sort(key=lambda e: e["year"])
    return out


def score(profile: dict[str, float]) -> float:
    """Probability for one observed season profile, as a percentage."""
    bundle = load()
    row = np.array([[float(profile[f]) for f in bundle.features]])
    # Never extrapolate past the seasons fitted on. 2022 sits far outside
    # every earlier year, and an unclipped linear model turns that gap into
    # a certainty it has no evidence for.
    row = np.clip(row, bundle.feature_min, bundle.feature_max)
    # Floored at 0.1 the way /predict is clipped at 0.4: no district in a
    # monsoon country is entitled to a flat zero, and rounding prints one.
    return float(max(bundle.model.predict_proba(row)[0, 1] * 100, 0.1))


def summary(district: str) -> dict:
    """Everything the interface shows for one district. Observations only."""
    bundle = load()
    profile = bundle.profiles.get(district)
    if profile is None:
        raise HistoryUnavailable(f"No rainfall record for {district}.")

    return {
        "district": district,
        "seasons_on_record": bundle.years[1] - bundle.years[0] + 1,
        "recorded_floods": record().get(district, []),
        "typical_season_pct": round(score(profile["typical"]), 1),
        "wettest_season_pct": round(score(profile["wettest"]), 1),
        "typical_monsoon_mm": round(profile["typical_monsoon_mm"], 1),
        "wettest_monsoon_mm": round(profile["wettest_monsoon_mm"], 1),
        "wettest_max_3d_mm": round(profile["wettest_max_3d_mm"], 1),
        "wettest_year": profile["wettest_year"],
        "basis": "NASA POWER daily rainfall 1981-2025, NDMA/PDNA damage record 2010-2025",
        "trained_at": bundle.trained_at,
        "rows": bundle.rows,
        "positives": bundle.positives,
    }

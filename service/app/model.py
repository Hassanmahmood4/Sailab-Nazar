"""Bundle loading, scoring, and per-feature explanations.

Training happens outside this repository (a Colab / Jupyter notebook). The
notebook hands the service one file, ``artifacts/model.joblib``: a dict
saved with ``joblib.dump`` in this shape:

    {
        "model":       fitted classifier with predict_proba (e.g. scikit-learn),
        "name":        "sailab-nazar",
        "features":    [{"name": "rain_7d_mm", "description": "Rainfall, past 7 days"}, ...],
        "medians":     {"rain_7d_mm": 12.3, ...},   # training medians, per feature
        "label":       "flooded",
        "trained_at":  "2026-12-02T10:00:00+00:00",
        "data_source": "CHIRPS v3 + GFM, 2015–2025",
        "metrics":     {...},                        # optional: held-out test metrics
    }

Any other keys are kept in ``Bundle.extras``. The flood notebook adds two:
``lookups`` (per-district tables that turn the dashboard form into features)
and ``flash`` (a second model for flash and urban floods); see app/forecast.py.

The order of ``features`` is the column order the model was fitted on.
"""

from __future__ import annotations

import os
import warnings
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "artifacts" / "model.joblib"
REQUIRED_KEYS = ("model", "features", "medians")
KNOWN_KEYS = {"model", "name", "features", "medians", "label", "trained_at", "data_source", "metrics"}


class ModelUnavailable(RuntimeError):
    """No usable bundle on disk. The service starts anyway and reports it."""


@dataclass(frozen=True)
class Feature:
    name: str
    description: str


@dataclass(frozen=True)
class Bundle:
    model: object
    name: str
    features: tuple[Feature, ...]
    medians: dict[str, float]
    label: str
    trained_at: str
    data_source: str
    metrics: dict = field(default_factory=dict)
    extras: dict = field(default_factory=dict)

    @property
    def feature_names(self) -> list[str]:
        return [f.name for f in self.features]

    def contributions(self, values: dict[str, float]) -> tuple[float, dict[str, float]]:
        """Probability, plus how much each feature moved it.

        Occlusion: each feature in turn is replaced by its training median
        and the row re-scored. contribution = p(actual) - p(feature at median).
        One extra prediction per feature, batched into a single call.
        """
        return occlusion(self.model, self.feature_names, self.medians, values)


def occlusion(model, names: list[str], medians: dict[str, float], values: dict[str, float]):
    """Probability, plus p(actual) - p(feature at its median) for each feature."""
    base = np.array([values[n] for n in names], dtype=float)
    rows = np.tile(base, (len(names) + 1, 1))
    for i, name in enumerate(names):
        # An input the district does not have (NaN: no river) stays absent; it explains nothing.
        rows[i + 1, i] = medians[name] if np.isfinite(base[i]) else base[i]
    with warnings.catch_warnings():
        # Fitted on a DataFrame, scored on an array in the same column order.
        warnings.filterwarnings("ignore", message="X does not have valid feature names")
        p = model.predict_proba(rows)[:, 1]
    return float(p[0]), {n: float(p[0] - p[i + 1]) for i, n in enumerate(names)}


def path() -> Path:
    return Path(os.environ.get("MODEL_PATH", DEFAULT_PATH))


@lru_cache(maxsize=1)
def load() -> Bundle:
    p = path()
    if not p.exists():
        raise ModelUnavailable(
            f"No model at {p}. Train it in the notebook and copy model.joblib into service/artifacts/."
        )
    raw = joblib.load(p)

    missing = [k for k in REQUIRED_KEYS if k not in raw]
    if missing:
        raise ModelUnavailable(f"Bundle at {p} is missing keys: {missing}")

    features = tuple(
        Feature(name=f["name"], description=f.get("description", f["name"]))
        if isinstance(f, dict)
        else Feature(name=str(f), description=str(f))
        for f in raw["features"]
    )
    absent = [f.name for f in features if f.name not in raw["medians"]]
    if absent:
        raise ModelUnavailable(f"Bundle has no training median for: {absent}")

    return Bundle(
        model=raw["model"],
        name=raw.get("name", "model"),
        features=features,
        medians={k: float(v) for k, v in raw["medians"].items()},
        label=raw.get("label", "label"),
        trained_at=raw.get("trained_at", "unknown"),
        data_source=raw.get("data_source", "unknown"),
        metrics=dict(raw.get("metrics", {})),
        extras={k: v for k, v in raw.items() if k not in KNOWN_KEYS},
    )

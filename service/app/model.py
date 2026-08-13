"""Model bundle loading and the one scoring path.

Loaded once at import and held in memory: the bundle is a few megabytes
and reloading it per request would dominate the response time.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "artifacts" / "model.joblib"


class ModelUnavailable(RuntimeError):
    """No trained bundle on disk. The service starts anyway and reports it."""


@dataclass(frozen=True)
class Bundle:
    model: object
    features: list[str]
    medians: dict[str, float]
    trained_at: str
    data_source: str
    metrics_summary: dict


@lru_cache(maxsize=1)
def load() -> Bundle:
    path = Path(os.environ.get("MODEL_PATH", DEFAULT_PATH))
    if not path.exists():
        raise ModelUnavailable(
            f"No model at {path}. Run:  python -m training.build_dataset && python -m training.train"
        )

    raw = joblib.load(path)
    bundle = Bundle(
        model=raw["model"],
        features=list(raw["features"]),
        medians=dict(raw["medians"]),
        trained_at=raw["trained_at"],
        data_source=raw["data_source"],
        metrics_summary=dict(raw.get("metrics_summary", {})),
    )

    # A bundle trained against a different feature list would score silently
    # and wrongly, which is the worst possible failure for this service.
    from .features import FEATURES

    if tuple(bundle.features) != FEATURES:
        raise ModelUnavailable(
            "Model features do not match app/features.py. Retrain:\n"
            f"  bundle: {bundle.features}\n"
            f"  code:   {list(FEATURES)}"
        )

    return bundle

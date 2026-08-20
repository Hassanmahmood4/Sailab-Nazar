"""Fit the seasonal model on observed rainfall, and pick the best honest one.

    python -m training.train_seasonal

Candidates are scored by leave-one-season-out PR AUC — every fold holds out
a whole monsoon, so a district's 2022 row is never scored by a model that
saw its neighbours' 2022 rows. PR AUC, not accuracy: 2% of district-seasons
flood, so "no flood, ever" scores 98% accurate and is worth nothing. A
confusion matrix at the best-F1 threshold is reported at the end anyway,
because that is what people mean when they ask.

Feature sets are deliberately small. Twenty-odd positives will let a wide
model memorise the four event years and report a number that means nothing
out of sample.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from training.build_rainfall import add_upstream, build_panel

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"

# Every candidate is a (name, features, factory). Ordered loosely by how
# much evidence each one demands.
# Each candidate is (name, features, factory, operational).
#
# **operational** is the load-bearing flag. `log_ndma_anomaly` is the
# rainfall figure printed in NDMA's own damage tables, and a model built on
# it scores beautifully — it effectively knows which years were disasters,
# because that number is published alongside the disaster. You cannot
# obtain it for a season that has not been written up yet, so it cannot
# forecast anything. It is kept, scored, and reported as a reference line,
# and excluded from selection.
CANDIDATES: list[tuple[str, list[str], object, bool]] = [
    (
        "rainfall: season depth + basin",
        ["monsoon_ratio", "basin_z", "exposure", "prior_events"],
        lambda: Pipeline([("s", StandardScaler()),
                          ("m", LogisticRegression(C=0.5, max_iter=3000))]),
        True,
    ),
    (
        "rainfall: wet days + basin",
        ["wet_days_20mm", "basin_z", "exposure", "prior_events"],
        lambda: Pipeline([("s", StandardScaler()),
                          ("m", LogisticRegression(C=0.5, max_iter=3000))]),
        True,
    ),
    (
        "rainfall: week-long extremes + basin",
        ["max_7d_z", "basin_z", "exposure", "prior_events"],
        lambda: Pipeline([("s", StandardScaler()),
                          ("m", LogisticRegression(C=0.5, max_iter=3000))]),
        True,
    ),
    (
        "rainfall: depth + extremes + upstream",
        ["monsoon_ratio", "max_7d_z", "upstream_pct", "basin_z", "exposure",
         "prior_events"],
        lambda: Pipeline([("s", StandardScaler()),
                          ("m", LogisticRegression(C=0.4, max_iter=3000))]),
        True,
    ),
    (
        "rainfall: boosted monotone",
        ["monsoon_pct", "max_3d_pct", "basin_z", "exposure", "prior_events"],
        lambda: HistGradientBoostingClassifier(
            max_depth=2, max_iter=150, learning_rate=0.05, min_samples_leaf=10,
            l2_regularization=1.0, monotonic_cst=[1, 1, 1, 1, 1], random_state=0),
        True,
    ),
    (
        "reference: NDMA anomaly (not obtainable in advance)",
        ["log_ndma_anomaly", "exposure", "prior_events"],
        lambda: Pipeline([("s", StandardScaler()),
                          ("m", LogisticRegression(C=0.6, max_iter=3000))]),
        False,
    ),
]

# Coefficients that must not face the wrong way: more rain, wetter ground,
# a wetter basin, more exposure and a longer history can only raise risk.
MONOTONE = {"monsoon_pct", "max_3d_pct", "max_7d_pct", "national_pct", "basin_pct",
            "upstream_pct", "monsoon_z", "max_3d_z", "basin_z", "national_z",
            "pre_monsoon_mm", "wet_days_20mm", "exposure", "prior_events",
            "log_ndma_anomaly"}


def leave_one_season_out(panel: pd.DataFrame, features: list[str], factory) -> np.ndarray:
    X = panel[features].to_numpy(dtype=float)
    y = panel["flooded"].to_numpy(dtype=int)
    years = panel["year"].to_numpy()

    held = np.zeros(len(y), dtype=float)
    for year in np.unique(years):
        test, train = years == year, years != year
        if y[train].sum() == 0:
            held[test] = y[train].mean()
            continue
        fitted = factory().fit(X[train], y[train])
        # Never extrapolate past the seasons fitted on — 2022 sits far
        # outside every earlier year, and an unclipped linear model turns
        # that gap into a certainty it has no evidence for.
        scored = np.clip(X[test], X[train].min(axis=0), X[train].max(axis=0))
        held[test] = fitted.predict_proba(scored)[:, 1]
    return held


def score(y: np.ndarray, held: np.ndarray) -> dict:
    return {
        "roc_auc": float(roc_auc_score(y, held)),
        "pr_auc": float(average_precision_score(y, held)),
        "pr_auc_lift": float(average_precision_score(y, held) / y.mean()),
        "brier": float(brier_score_loss(y, held)),
        "brier_baseline": float(brier_score_loss(y, np.full_like(held, y.mean()))),
    }


def main() -> None:
    panel = add_upstream(build_panel())
    y = panel["flooded"].to_numpy(dtype=int)
    print(f"panel {len(panel)} district-seasons · {panel['district'].nunique()} districts "
          f"· {int(y.sum())} positives · base rate {y.mean() * 100:.2f}%\n")

    results = []
    for name, features, factory, operational in CANDIDATES:
        held = leave_one_season_out(panel, features, factory)
        stats = score(y, held)
        results.append((name, features, factory, held, stats, operational))
        flag = "" if operational else "   [reference only]"
        print(f"  {name:<52} roc {stats['roc_auc']:.3f}  pr {stats['pr_auc']:.3f} "
              f"({stats['pr_auc_lift']:.1f}x)  brier {stats['brier']:.4f}{flag}")

    # Chosen from what the service can actually obtain in a live season.
    usable = [r for r in results if r[5]]
    name, features, factory, held, stats, _ = max(usable, key=lambda r: r[4]["pr_auc"])
    reference = next(r for r in results if not r[5])
    print(f"\nchosen: {name}  ({', '.join(features)})")

    X = panel[features].to_numpy(dtype=float)
    final = factory().fit(X, y)

    if isinstance(final, Pipeline):
        coefs = dict(zip(features, final.named_steps["m"].coef_[0].round(4).tolist()))
        wrong = [f"{k} is {v:+.3f}" for k, v in coefs.items() if k in MONOTONE and v < 0]
        if wrong:
            raise SystemExit("sign check failed: " + "; ".join(wrong))
    else:
        coefs = {"note": "boosted model, monotone constraints declared at fit time"}

    # What people mean by "accuracy", at the threshold that maximises F1.
    precision, recall, thresholds = precision_recall_curve(y, held)
    f1 = np.divide(2 * precision * recall, precision + recall,
                   out=np.zeros_like(precision), where=(precision + recall) > 0)
    best = int(np.argmax(f1[:-1]))
    cut = float(thresholds[best])
    tn, fp, fn, tp = confusion_matrix(y, held >= cut).ravel()

    metrics = {
        "model": name,
        "features": features,
        "rows": int(len(panel)),
        "districts": int(panel["district"].nunique()),
        "positives": int(y.sum()),
        "base_rate": float(y.mean()),
        "validation": "leave-one-season-out over the labelled years",
        "data": "NASA POWER daily rainfall 1981-2026 + NDMA/PDNA damage record 2010-2025",
        **stats,
        "at_best_f1_threshold": {
            "threshold": round(cut, 4),
            "accuracy": float((tp + tn) / len(y)),
            "accuracy_of_always_no": float(1 - y.mean()),
            "precision": float(precision[best]),
            "recall": float(recall[best]),
            "f1": float(f1[best]),
            "confusion": {"tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn)},
        },
        "coefficients": coefs,
        "reference_model": {
            "name": reference[0],
            "features": reference[1],
            "note": "Scores higher, but its input is published after the season "
                    "it describes, in the same NDMA tables as the labels. Not shipped.",
            **score(y, reference[3]),
        },
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }

    # Per-district season profiles, so the service can score a district
    # without live rainfall: its own median monsoon and its wettest on record.
    profiles = {}
    for district, block in panel.groupby("district"):
        peak = block.loc[block["monsoon_total_mm"].idxmax()]
        median_season = block.iloc[
            (block["monsoon_total_mm"] - block["monsoon_total_mm"].median()).abs().argsort().iloc[0]
        ]
        profiles[district] = {
            # Feature vectors the service scores …
            "typical": {k: float(block[k].median()) for k in features},
            "wettest": {k: float(peak[k]) for k in features},
            # … and the observed rainfall behind them, so the interface can
            # show the reader a millimetre figure rather than a coefficient.
            "wettest_year": int(peak["year"]),
            "wettest_monsoon_mm": float(peak["monsoon_total_mm"]),
            "wettest_max_3d_mm": float(peak["max_3d_mm"]),
            "typical_monsoon_mm": float(block["monsoon_total_mm"].median()),
            "typical_year": int(median_season["year"]),
        }

    ARTIFACTS.mkdir(exist_ok=True)
    joblib.dump(
        {
            "model": final,
            "features": features,
            "profiles": profiles,
            "feature_min": X.min(axis=0).tolist(),
            "feature_max": X.max(axis=0).tolist(),
            "trained_at": metrics["trained_at"],
            "rows": metrics["rows"],
            "positives": metrics["positives"],
            "years": [int(panel["year"].min()), int(panel["year"].max())],
        },
        ARTIFACTS / "seasonal_model.joblib",
    )
    (ARTIFACTS / "seasonal_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")

    acc = metrics["at_best_f1_threshold"]
    print(f"\nroc {stats['roc_auc']:.3f} · pr {stats['pr_auc']:.3f} "
          f"({stats['pr_auc_lift']:.1f}x base) · brier {stats['brier']:.4f} "
          f"vs {stats['brier_baseline']:.4f}")
    print(f"at threshold {acc['threshold']}: accuracy {acc['accuracy'] * 100:.1f}% "
          f"(always-no scores {acc['accuracy_of_always_no'] * 100:.1f}%), "
          f"precision {acc['precision']:.2f}, recall {acc['recall']:.2f}")
    print(f"confusion  tp {acc['confusion']['tp']}  fp {acc['confusion']['fp']}  "
          f"fn {acc['confusion']['fn']}  tn {acc['confusion']['tn']}")
    print("wrote artifacts/seasonal_model.joblib, artifacts/seasonal_metrics.json")


if __name__ == "__main__":
    main()

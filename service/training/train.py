"""Train and calibrate the flood-risk classifier.

    python -m training.train

Two decisions matter more than the estimator choice:

**The split is temporal, not random.** Rows from the same district on
consecutive days are near-identical, and wet years cluster. A random split
would leak the answer across the boundary and report an AUC that means
nothing. Train is the earliest years, calibration the middle, test the most
recent — the only arrangement that answers "would this have worked on a
season it had never seen".

**Every feature is constrained monotone in risk.** Left free, the model
finds effects that are true of the data but indefensible in an interface:
that reporting heavy rain on the ground *lowers* your risk, for instance,
because the rain has already been counted in the seven-day totals and a
storm overhead can mean the crest has passed. Real, and unusable — the
dashboard offers that toggle to the public, and an input that reduces the
number when you report worse conditions destroys trust in the whole
instrument. ``monotonic_cst`` forbids it, which also makes the explanation
layer's polarity guard true by construction rather than by filtering.

**Probabilities are calibrated.** The interface prints "58% chance of
crossing flood stage" and derives the risk level from that number, so it has
to mean what it says. A raw gradient-boosted score is ranked well but
poorly calibrated, so an isotonic layer is fitted on the held-out middle
years and the Brier score and reliability table are reported on test.

Both the model and the training medians are written to the bundle: the
medians are the baseline that ``app/explain.py`` occludes against when it
works out which readings moved a given answer.
"""

from __future__ import annotations

import argparse
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    roc_auc_score,
)

from app.features import FEATURES

ROOT = Path(__file__).resolve().parents[1]

TRAIN_END = "2021-12-31"
CALIB_END = "2023-12-31"


def split(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    date = pd.to_datetime(frame["date"])
    train = frame[date <= TRAIN_END]
    calib = frame[(date > TRAIN_END) & (date <= CALIB_END)]
    test = frame[date > CALIB_END]
    return train, calib, test


def reliability(y_true: np.ndarray, y_prob: np.ndarray, bins: int = 10) -> list[dict]:
    """Predicted probability against observed frequency, by decile of risk."""
    edges = np.linspace(0.0, 1.0, bins + 1)
    out: list[dict] = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (y_prob >= lo) & (y_prob < hi if hi < 1.0 else y_prob <= 1.0)
        if not mask.any():
            continue
        out.append(
            {
                "bin": f"{lo:.1f}–{hi:.1f}",
                "n": int(mask.sum()),
                "mean_predicted": round(float(y_prob[mask].mean()), 4),
                "observed_rate": round(float(y_true[mask].mean()), 4),
            }
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "artifacts" / "dataset.parquet")
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts" / "model.joblib")
    parser.add_argument("--metrics", type=Path, default=ROOT / "artifacts" / "metrics.json")
    parser.add_argument("--seed", type=int, default=20260815)
    args = parser.parse_args()

    frame = pd.read_parquet(args.dataset)
    train, calib, test = split(frame)
    print(
        f"train {len(train):,}  calibrate {len(calib):,}  test {len(test):,}"
        f"   (base rate {frame['flooded'].mean():.3%})"
    )

    X_train, y_train = train[list(FEATURES)].to_numpy(), train["flooded"].to_numpy()
    X_calib, y_calib = calib[list(FEATURES)].to_numpy(), calib["flooded"].to_numpy()
    X_test, y_test = test[list(FEATURES)].to_numpy(), test["flooded"].to_numpy()

    # Depth and leaf count kept modest: the process has perhaps a dozen real
    # interactions in it, and a deeper forest only memorises the noise.
    # +1 on every feature: more rain, wetter ground, a higher river, a
    # longer window, or a deeper monsoon can only raise the answer.
    base = HistGradientBoostingClassifier(
        loss="log_loss",
        monotonic_cst=[1] * len(FEATURES),
        learning_rate=0.06,
        max_iter=700,
        max_leaf_nodes=24,
        min_samples_leaf=120,
        l2_regularization=1.0,
        early_stopping=True,
        validation_fraction=0.12,
        n_iter_no_change=25,
        random_state=args.seed,
    )
    base.fit(X_train, y_train)
    print(f"fitted {base.n_iter_} boosting iterations")

    # FrozenEstimator: the isotonic layer sees only the calibration years and
    # cannot refit or otherwise borrow information from the fitting set.
    model = CalibratedClassifierCV(FrozenEstimator(base), method="isotonic")
    model.fit(X_calib, y_calib)

    p_raw = base.predict_proba(X_test)[:, 1]
    p_cal = model.predict_proba(X_test)[:, 1]

    base_rate = float(y_test.mean())
    metrics = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": {"train": len(train), "calibration": len(calib), "test": len(test)},
        "split": {
            "kind": "temporal",
            "train_end": TRAIN_END,
            "calibration_end": CALIB_END,
        },
        "test": {
            "base_rate": round(base_rate, 5),
            "roc_auc": round(float(roc_auc_score(y_test, p_cal)), 4),
            "pr_auc": round(float(average_precision_score(y_test, p_cal)), 4),
            "pr_auc_lift_over_base": round(
                float(average_precision_score(y_test, p_cal)) / base_rate, 2
            ),
            "brier": round(float(brier_score_loss(y_test, p_cal)), 5),
            "brier_uncalibrated": round(float(brier_score_loss(y_test, p_raw)), 5),
            "brier_baseline_always_base_rate": round(
                float(brier_score_loss(y_test, np.full_like(p_cal, base_rate))), 5
            ),
        },
        "by_horizon": {},
        "reliability": reliability(y_test, p_cal),
        "environment": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "numpy": np.__version__,
        },
    }

    for horizon in ("24h", "3d", "7d"):
        mask = (test["horizon"] == horizon).to_numpy()
        if mask.sum() == 0:
            continue
        metrics["by_horizon"][horizon] = {
            "n": int(mask.sum()),
            "base_rate": round(float(y_test[mask].mean()), 5),
            "roc_auc": round(float(roc_auc_score(y_test[mask], p_cal[mask])), 4),
            "pr_auc": round(float(average_precision_score(y_test[mask], p_cal[mask])), 4),
            "brier": round(float(brier_score_loss(y_test[mask], p_cal[mask])), 5),
        }

    # Permutation importance on a test subsample: what the model actually
    # leans on, measured on data it never saw.
    rng = np.random.default_rng(args.seed)
    idx = rng.choice(len(X_test), size=min(30_000, len(X_test)), replace=False)
    imp = permutation_importance(
        model,
        X_test[idx],
        y_test[idx],
        scoring="average_precision",
        n_repeats=5,
        random_state=args.seed,
    )
    metrics["permutation_importance"] = sorted(
        (
            {
                "feature": name,
                "mean_drop_in_pr_auc": round(float(m), 5),
                "std": round(float(s), 5),
            }
            for name, m, s in zip(FEATURES, imp.importances_mean, imp.importances_std)
        ),
        key=lambda r: r["mean_drop_in_pr_auc"],
        reverse=True,
    )

    bundle = {
        "model": model,
        "features": list(FEATURES),
        # Occlusion baseline for the explanation layer.
        "medians": {
            name: float(np.median(X_train[:, i])) for i, name in enumerate(FEATURES)
        },
        "trained_at": metrics["generated_at"],
        "data_source": "simulated",
        "metrics_summary": metrics["test"],
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, args.out)
    args.metrics.write_text(json.dumps(metrics, indent=2) + "\n")

    t = metrics["test"]
    print(f"\ntest base rate  {t['base_rate']:.3%}")
    print(f"roc auc         {t['roc_auc']}")
    print(f"pr auc          {t['pr_auc']}  ({t['pr_auc_lift_over_base']}× base rate)")
    print(f"brier           {t['brier']}  (uncalibrated {t['brier_uncalibrated']}, "
          f"always-base-rate {t['brier_baseline_always_base_rate']})")
    print("\ntop features by permutation importance:")
    for row in metrics["permutation_importance"][:5]:
        print(f"  {row['feature']:<22} {row['mean_drop_in_pr_auc']:.4f}")
    print(f"\nwritten {args.out}\n        {args.metrics}")


if __name__ == "__main__":
    main()

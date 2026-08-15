# Sailab Nazar — prediction service

FastAPI service behind the dashboard. Takes a district and a horizon,
returns a calibrated probability that the district crosses flood stage
inside that window, plus the readings that moved the answer.

```bash
pip install -r requirements-dev.txt   # runtime deps plus training and tests

python -m training.build_dataset      # ~1 min, writes artifacts/dataset.parquet
python -m training.train              # ~2 min, writes artifacts/model.joblib

uvicorn app.main:app --reload --port 8010
python -m pytest tests -q
```

Then point the frontend at it — from the repository root:

```bash
echo 'NEXT_PUBLIC_API_URL=http://127.0.0.1:8010' > .env.local
npm run dev
```

---

## Read this before quoting any number it produces

**The model is trained on simulated data.** Pakistan's real archives — IRSA
stage telemetry, PMD rainfall records — are not bundled here and are not
publicly downloadable in bulk, so `app/hydrology.py` generates the training
trajectories from a documented rainfall-runoff process: monsoon
seasonality, upstream routing delays keyed to latitude, antecedent soil
moisture, forecast error, and autocorrelated gauge noise.

What that does and does not buy:

- **It is a real machine-learning system.** The gradient-boosted model has
  to discover the interactions in that process from 406,000 training rows.
  Nothing downstream of `training/` is hand-tuned toward an answer, and the
  metrics below are measured on years the model never saw.
- **It has no demonstrated real-world skill.** The metrics describe how
  well it recovers *this process*, not how well it forecasts the Indus.
  Every response says so: `"observations": "simulated"`, which the
  dashboard prints under the issue time as *model connected · simulated
  readings*.

Two seams make the swap to real data small, and neither touches the model
code, the API, or the frontend:

| Seam | File | Replace with |
|---|---|---|
| Training data | `training/build_dataset.py` | Any frame with the columns in `app/features.py` plus `flooded` |
| Live readings | `app/providers.py` | A `LiveObservations` reading IRSA and PMD, returning the same `Observation` and reporting `source="live"` |

---

## How it works

```
district + horizon + "heavy rain now?"
        │
        ├─ providers.py     current stage, 7-day rain, catchment rain,
        │                   soil saturation, forecast rain for the horizon
        ├─ features.py      ten readings, one contract shared with training
        ├─ model.joblib     gradient boosting → isotonic calibration
        └─ explain.py       occlusion → the four lines beside the level
```

### The model

`HistGradientBoostingClassifier`, 516 boosted trees (early-stopped from a
cap of 700), 24 leaves, learning rate 0.06, wrapped in an isotonic
`CalibratedClassifierCV`.

Two decisions matter more than the estimator choice.

**The split is temporal.** Rows from one district on consecutive days are
near-identical and wet years cluster, so a random split would leak the
answer across the boundary and report an AUC that means nothing. Train is
2012–2021, calibration 2022–2023, test 2024–2025.

**Every feature is constrained monotone in risk** (`monotonic_cst`). Left
free, the model found that reporting heavy rain overhead *lowers* your
risk — true of the data, since the rain is already in the seven-day totals
and a storm overhead can mean the crest has passed, but unusable in a
public interface. The constraint costs about 0.04 PR AUC and buys an
instrument that cannot tell a reader that worse conditions are safer.

### Held-out performance, 2024–2025

| | value |
|---|---|
| Base rate | 2.32% |
| ROC AUC | 0.974 |
| PR AUC | 0.547 — **23.6× the base rate** |
| Brier | 0.0144, against 0.0227 for always predicting the base rate |

By horizon — skill falls as the window widens, which is what should happen:

| Horizon | Base rate | ROC AUC | PR AUC | Brier |
|---|---|---|---|---|
| 24h | 0.69% | 0.986 | 0.319 | 0.0054 |
| 3d | 1.99% | 0.980 | 0.549 | 0.0120 |
| 7d | 4.30% | 0.954 | 0.574 | 0.0258 |

Calibration is the number the interface actually leans on, because it
prints "58% chance" and derives the risk level from it. Predicted against
observed on the test years:

| Predicted | Observed | n |
|---|---|---|
| 0.5% | 0.4% | 76,142 |
| 15.8% | 14.5% | 2,314 |
| 25.4% | 24.1% | 1,059 |
| 44.1% | 44.0% | 536 |
| 74.6% | 70.8% | 298 |
| 96.0% | 93.4% | 121 |

Full table and permutation importances in `artifacts/metrics.json`, also
served at `GET /metrics`.

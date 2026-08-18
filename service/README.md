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

### What the model leans on

Permutation importance on held-out data, as a drop in PR AUC:

```
rain_upstream_7d_mm   0.372     season_weight       0.222
rain_forecast_mm      0.172     exposure            0.136
soil_saturation       0.119     stage_ratio         0.051
horizon_days          0.043     stage_rise_3d_m     0.033
rain_district_7d_mm   0.022     heavy_rain_now      0.000
```

Rain over the catchment upstream dominates, which is correct for this
river system: what floods Dadu fell over Punjab days earlier. Rain over
the district itself scores near zero — not because it does not matter, but
because it is highly correlated with the catchment total, and permutation
importance splits credit poorly between correlated inputs.

`heavy_rain_now` earns nothing. It is kept because it is the one input a
reader can supply from their own window, and under the monotone constraint
it can only ever raise the answer.

### Explanations

The interface promises a level never ships alone, so the factors beside it
are derived from the model rather than written by hand — hand-written
thresholds would eventually disagree with the number they sit next to.

For each feature, `explain.py` replaces that one value with the training
median and re-scores:

```
contribution(f) = p(actual) − p(actual with f at its median)
```

One extra prediction per feature, no extra dependency. It is a one-at-a-
time ablation, so it attributes a shared interaction to whichever feature
is removed rather than splitting it the way Shapley values would; swap in
`shap`'s `TreeExplainer` if exact attribution ever matters more than
latency.

The top four contributions become sentences. Phrasing is chosen against
the same median, so wording and direction cannot contradict each other —
"90 mm of rain fell" can never carry a *lowers risk* tag.

---

## The seasonal model — the one trained on observations

`/predict` runs the simulated hydrology above. `/history/{province}/{district}`
does not. It is fitted on two real sources and answers a different question.

|  | `/predict` | `/history` |
|---|---|---|
| Question | crosses flood stage in 1/3/7 days | records a major flood across a monsoon |
| Features | simulated daily hydrology | **NASA POWER rainfall, 1981–2025, all 76 districts** |
| Labels | simulated crossings | **NDMA / PDNA damage record, 2010–2025** |
| Model | 516-tree gradient boosting, isotonic | logistic regression, 4 coefficients |
| Rows | 406,000 | 1,216 district-seasons, 24 positive |

Rebuild it end to end:

```bash
python -m training.fetch_rainfall     # 76 API calls, ~4 min, cached
python -m training.build_rainfall     # writes artifacts/season_panel.csv
python -m training.train_seasonal     # writes artifacts/seasonal_model.joblib
```

`fetch_rainfall` goes to the NASA POWER API directly rather than using a
packaged rainfall dataset, which buys all 76 districts at the coordinates
already in `lib/geography.ts` instead of the dozen-odd stations a published
file happens to carry — and a rebuild path that depends on no file being
handed around.

### The panel

One row per district per monsoon, 2010–2025. **1981–2009 is climatology
only**: those seasons carry no labels, and scoring them as "no flood" would
be false — 1992 and 2003 both flooded districts in this list. They exist to
say what a normal monsoon is *for each district*, so 300 mm reads as a
deluge in Jacobabad and an ordinary July in Mingora.

The separation is visible in the data. Averaged over the panel:

| | flooded seasons | the rest |
|---|---|---|
| Monsoon total | 577 mm | 295 mm |
| Heaviest 3 days | 147 mm | 67 mm |
| Monsoon z against own normal | 9.3 | 1.8 |

### Four inputs

```
monsoon_ratio    season total against the district's 1981–2009 normal
basin_z          how wet the whole river system ran that season
exposure         floodplain exposure of the district
prior_events     recorded floods in earlier seasons only
```

`basin_z` is the feature that sees a riverine flood coming. Muzaffargarh
flooded in 2010 on an *ordinary* local monsoon — z of 0.17 — because the
water fell over Punjab. A district-only view cannot predict that; the basin
aggregate can.

`prior_events` counts strictly earlier seasons, so no row sees its own
outcome.

### Leave-one-season-out, 2010–2025

| | value |
|---|---|
| Base rate | 1.97% (24 of 1,216) |
| ROC AUC | 0.757 |
| PR AUC | 0.164 — **8.3× the base rate** |
| Brier | 0.0182, against 0.0193 for the base rate |

At the best-F1 threshold (0.107): 97.1% accurate, precision 0.28, recall
0.29. Note that answering "no flood" every time scores **98.0%** — which is
why accuracy is reported and then ignored.

### The model that scores better and is not shipped

Fitting on `rainfall_anomaly_pct` from the NDMA national table instead of
measured rainfall gives ROC 0.943 and PR AUC 0.326 — twice as good on
paper. It is recorded in `artifacts/seasonal_metrics.json` as a reference
line and deliberately not deployed, for one reason: that figure is
published *after* a season, in the same NDMA tables the labels come from.
You cannot obtain it for a monsoon that has not been written up yet, so a
model built on it cannot forecast. Measured rainfall is available daily.

### What this number is not

- **Presence-only labels.** The record lists floods that caused reportable
  damage. A district-season absent from it is scored "no recorded major
  flood", which is not "no flood". Small events sit in the negative class,
  so the percentages are a floor.
- **Four event years.** 2010, 2011, 2022 and 2025 carry every positive.
  Forty-five years of rainfall give the features range; the label variance
  does not come from forty-five independent years.
- **A seasonal answer.** The labels say which *year* a district flooded,
  not which day. Nothing here forecasts the next three days.

## API

`GET /health` — model state, district count, and where readings come from.
Never fails; a service that cannot load its model reports `degraded` and
says why.

`GET /districts` — the coverage table, exported from `lib/geography.ts`.

`GET /metrics` — held-out metrics for the loaded model.

`GET /history/{province}/{district}` — seasonal likelihood from observed
rainfall, the seasons that district is on record as having flooded, and the
rainfall of its median and wettest monsoons. `503` when the seasonal bundle
has not been trained; `/predict` is unaffected.

`POST /predict`

```json
{ "province": "sindh", "district": "Dadu", "horizon": "3d", "heavy_rain_now": false }
```

```json
{
  "probability": 54.4,
  "river_stage_m": 5.1,
  "flood_stage_m": 6.4,
  "factors": [
    { "text": "The ground is already 52% saturated, so new rain runs off instead of soaking in",
      "direction": "raises", "weight": 1.0 }
  ],
  "rainfall": [{ "day": "2026-08-09", "mm": 12.4, "forecast": false }],
  "issued_at": "2026-08-15T09:00:00+00:00",
  "observations": "simulated",
  "model_trained_at": "2026-08-15T02:45:01+00:00",
  "horizon": "3d"
}
```

Notes:

- `probability` is 0–100 and clipped to (0.4, 99). Isotonic calibration
  will happily return exactly 0 or 1 outside its fitted range, and no
  flood forecast is entitled to that claim. The **level** is derived on the
  frontend in `lib/risk.ts`, so the two sides cannot disagree on thresholds.
- `factors` are user-facing sentences, at most four, heaviest first.
- `rainfall` runs oldest first: seven observed days then the horizon.
- `404` means no coverage for that district; the dashboard turns it into a
  specific message suggesting a neighbour, so the status is load-bearing.
- CORS defaults to `localhost:3000`. Set `ALLOWED_ORIGINS` in production.

## Coverage

`app/data/districts.json` is generated — regenerate with `npm run
districts:export` from the repository root, never edit it by hand.
`lib/geography.ts` is the source of truth, and a divergence would let the
dashboard offer a district the model was never told about.

## Layout

```
app/hydrology.py       the simulated process — read the caveat at the top
app/features.py        the ten-feature contract, shared with training
app/providers.py       where readings come from; the live-data seam
app/explain.py         occlusion attribution → plain sentences
app/model.py           bundle loading, with a feature-drift guard
app/main.py            FastAPI app
training/build_dataset.py
training/train.py
tests/test_service.py  contract tests, not accuracy tests
```

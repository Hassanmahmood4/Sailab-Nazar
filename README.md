# Sailab Nazar

**Flood risk forecasts by district for Pakistan.** Pick a place, pick a
horizon, get a risk level you can quote — and the readings that produced it.

Sailab Nazar turns river-gauge readings, rainfall and terrain into a
plain-language forecast for any of 76 flood-relevant districts, at 24-hour,
3-day and weekly horizons. It is built for journalists, researchers and
readers who want a defensible answer about one specific district after a
news cycle or before travel — not for disaster-management professionals, and
not in their vocabulary.

The measure of success is a reader who understands *why* the risk is what it
is, not just what colour the badge is.

```
Next.js 15 · TypeScript · Tailwind v4  ·  FastAPI · scikit-learn
```

---

## Contents

- [What it does](#what-it-does)
- [Two models, two questions](#two-models-two-questions)
- [The seasonal model — fitted on observations](#the-seasonal-model--fitted-on-observations)
- [The daily forecaster — simulated hydrology](#the-daily-forecaster--simulated-hydrology)
- [Running it](#running-it)
- [Project layout](#project-layout)
- [API](#api)
- [Design](#design)
- [Accessibility](#accessibility)
- [Deploying](#deploying)
- [Data and attribution](#data-and-attribution)
- [Known gaps](#known-gaps)

---

## What it does

| Route | What it is |
|---|---|
| `/` | Landing page. A working gauge hero whose waterline reads as a real level, the flood record, the prediction pipeline, an explained answer, and a coverage plot of all 76 districts at their real coordinates. |
| `/dashboard` | The tool. Province, district, horizon, and an optional "heavy rain right now" toggle. Returns a risk level, a calibrated probability, the four readings that moved it, a map, a week of rainfall, and the district's observed flood record. |

The answer never ships alone. A risk badge sits beside four plain-language
factors derived from the model itself, so the reasoning cannot contradict
the number it stands next to.

## Two models, two questions

Two separate models answer two genuinely different questions. They are kept
apart in the code, in the API, and on screen, because only one of them is
fitted on observations.

| | `POST /predict` | `GET /history/{province}/{district}` |
|---|---|---|
| **Question** | Does this district cross flood stage in the next 24h / 3d / 7d? | Does it record a major flood across a monsoon season? |
| **Features** | Simulated daily hydrology | **Measured**: NASA POWER rainfall, 1981–2025, all 76 districts |
| **Labels** | Simulated stage crossings | **Measured**: NDMA / PDNA damage record, 2010–2025 |
| **Model** | 516-tree gradient boosting, isotonic calibration | Logistic regression, 4 coefficients |
| **Rows** | 406,000 | 1,216 district-seasons, 24 positive |
| **Held-out** | ROC 0.974, PR AUC 0.547 | ROC 0.757, PR AUC 0.164 |

The dashboard shows the forecast first and the observed record beneath it,
each labelled for what it is.

## The seasonal model — fitted on observations

Rainfall is pulled straight from the [NASA POWER](https://power.larc.nasa.gov/)
API at all 76 district headquarters — 45 years of daily totals each —
rather than from a packaged dataset, which buys full coverage and a rebuild
path that depends on no file being handed around.

```bash
cd service
python -m training.fetch_rainfall     # 76 API calls, ~4 min, cached
python -m training.build_rainfall     # writes artifacts/season_panel.csv
python -m training.train_seasonal     # writes artifacts/seasonal_model.joblib
```

**The panel.** One row per district per monsoon, 2010–2025. The years
1981–2009 are climatology only: they carry no labels, and scoring them as
"no flood" would be false — 1992 and 2003 both flooded districts on this
list. They exist to say what a normal monsoon is *for each district*, so
300 mm reads as a deluge in Jacobabad and an ordinary July in Mingora.

The separation is visible before any model touches it:

| | Flooded seasons | The rest |
|---|---|---|
| Monsoon total | 577 mm | 295 mm |
| Heaviest 3 days | 147 mm | 67 mm |
| Monsoon z-score against own normal | 9.3 | 1.8 |

**Four inputs**, and every one is something a reader could check:

```
monsoon_ratio    season total against the district's 1981–2009 normal
basin_z          how wet the whole river system ran that season
exposure         floodplain exposure of the district
prior_events     recorded floods in earlier seasons only
```

`basin_z` is the one that sees a riverine flood coming. Muzaffargarh flooded
in 2010 on an *ordinary* local monsoon — a z-score of 0.17 — because the
water fell over Punjab days earlier. No district-only view can predict that.

**Leave-one-season-out, 2010–2025.** Every fold holds out a whole monsoon,
so a district's 2022 row is never scored by a model that saw its
neighbours' 2022 rows.

| | value |
|---|---|
| Base rate | 1.97% (24 of 1,216) |
| ROC AUC | 0.757 |
| PR AUC | 0.164 — **8.3× the base rate** |
| Brier | 0.0182, against 0.0193 for predicting the base rate |

Accuracy is deliberately not the headline. At the best-F1 threshold the
model is 97.1% accurate — and answering "no flood, ever" scores **98.0%**.
At a 2% base rate, accuracy rewards silence.

**A better-scoring model is deliberately not shipped.** Fitting on
`rainfall_anomaly_pct` from the NDMA national table instead of measured
rainfall gives ROC 0.943 and PR AUC 0.326 — twice as good on paper. That
figure is published *after* a season, in the same tables the labels come
from, so it cannot be obtained for a monsoon that has not been written up.
A model built on it cannot forecast. It is recorded in
`artifacts/seasonal_metrics.json` as a reference line and left there.

## The daily forecaster — simulated hydrology

`POST /predict` runs a gradient-boosted classifier over ten readings —
river stage, three-day rise, district and catchment rainfall, forecast
rain, soil saturation, exposure, season weight, horizon, and the reader's
own "heavy rain right now".

**It is trained on simulated data, and every response says so.** Pakistan's
IRSA stage telemetry and PMD rainfall archives are not publicly downloadable
in bulk, so `app/hydrology.py` generates training trajectories from a
documented rainfall-runoff process. The dashboard prints *model connected ·
simulated readings* under the issue time, and the API returns
`"observations": "simulated"`.

Three decisions matter more than the estimator:

- **The split is temporal** — train 2012–21, calibrate 2022–23, test
  2024–25. Rows from consecutive days are near-identical, so a random split
  would leak the answer across the boundary and report a meaningless AUC.
- **Every feature is monotone in risk.** Left free, the model learned that
  reporting heavy rain overhead *lowers* your risk — true of the data, and
  unusable in a public interface.
- **Explanations come from the model**, by occlusion: each feature is
  replaced with its training median and the row re-scored. The top four
  contributions become sentences, so the words and the number cannot
  disagree.

Held out on 2024–25: ROC AUC 0.974, PR AUC 0.547 (23.6× a 2.32% base rate),
Brier 0.0144. `service/README.md` carries the full table, the calibration
curve, and the two marked seams for swapping in live data.

## Running it

**Frontend**

```bash
npm install
npm run dev          # http://localhost:3000
npm run build
npm run typecheck
```

**Service**

```bash
cd service
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8010
python -m pytest tests -q
```

Point one at the other — from the repository root:

```bash
cp .env.example .env.local        # NEXT_PUBLIC_API_URL=http://127.0.0.1:8010
npm run dev
```

Without `NEXT_PUBLIC_API_URL` the dashboard falls back to a deterministic
local model, so every state stays exercisable before the backend exists.
Both models ship as tracked artifacts, so a fresh clone serves real
predictions without retraining anything.

Node 20.9 or newer is required; the frontend builds and typechecks on CI
against Node 20.

## Project layout

```
app/                    Next.js routes: landing, dashboard, metadata, 404
components/
  hero/                 gauge hero, flood intro, drifting debris
  landing/              flood record, pipeline, explained answer, coverage plot
  dashboard/            form, risk badge, result, map, rainfall, season record
  chrome/               header, footer river scene, wordmark
lib/                    geography, risk thresholds, prediction and history clients
service/
  app/                  FastAPI app, feature contracts, model loading, explanations
  data/                 NDMA/PDNA damage record; NASA POWER cache (gitignored)
  artifacts/            trained bundles, metrics, the seasonal panel
  training/             dataset builders and trainers for both models
  tests/                contract tests
docs/                   brief, district report, presentation
```

## API

| Endpoint | Returns |
|---|---|
| `GET /health` | Model state, district count, where readings come from. Never fails; reports `degraded` with a reason. |
| `GET /districts` | The coverage table, generated from `lib/geography.ts`. |
| `GET /metrics` | Held-out metrics for the loaded daily model. |
| `GET /history/{province}/{district}` | Seasonal likelihood from measured rainfall, the district's recorded floods, and the rainfall of its median and wettest monsoons. |
| `POST /predict` | Probability, river stage, four factors, and a week of rainfall. |

```json
POST /predict
{ "province": "sindh", "district": "Dadu", "horizon": "3d", "heavy_rain_now": false }
```

```json
{
  "probability": 54.4,
  "river_stage_m": 5.1,
  "flood_stage_m": 6.4,
  "factors": [
    { "text": "90 mm of rain fell on the catchment upstream in the past week",
      "direction": "raises", "weight": 0.91 }
  ],
  "rainfall": [{ "day": "2026-08-09", "mm": 12.4, "forecast": false }],
  "observations": "simulated",
  "horizon": "3d"
}
```

`probability` is 0–100, clipped to (0.4, 99): no forecast is entitled to
certainty. The **level** is derived on the frontend in `lib/risk.ts` — Low
under 20, Medium 20–45, High 45–70, Severe 70+ — so the two sides cannot
disagree about thresholds. A `404` means no coverage for that district and
gets its own message; raw error text is never shown to a reader.

## Design

The reference object is a painted staff gauge standing in a river, read
against a bleached sky. Light theme, committed — this is read in daylight,
often outdoors. Flat planes and hairline rules do the work shadows would.
Type is Archivo for signage-grade display and Martian Mono for anything
measured, because mono marks "this is a reading".

The hero is the one memorable element: an SVG gauge whose water rises
toward the cursor and whose waterline label moves through *safe → rising →
high risk*. It encodes a real level, not decoration.

`PRODUCT.md` carries the strategy and the anti-references; `DESIGN.md`
carries tokens, components and motion rules. Read those before changing
anything visual.

## Accessibility

Target WCAG 2.2 AA, verified rather than assumed.

- 4.5:1 for text under 24px, 3:1 for large text and UI marks.
- Risk levels are encoded by name, by a 1–4 tick count, and by ordinal
  position — never by hue alone, so they survive greyscale.
- The hero gauge is a `role="slider"`: arrow keys and Page Up/Down move the
  water, Home and End jump to resting and ceiling.
- `prefers-reduced-motion` freezes the gauge mid-stage and drops the flood
  intro entirely.
- The map and the rainfall chart each carry a full text equivalent.

## Deploying

`DEPLOY.md` has the procedure. In short: the frontend is a static Next.js
build needing `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_SITE_URL`; the service
is one container from `service/Dockerfile` needing `ALLOWED_ORIGINS` set to
the deployed frontend origin. A strict Content-Security-Policy, HSTS and
frame-denial ship in `next.config.ts`.

## Data and attribution

| Source | Used for | Terms |
|---|---|---|
| [NASA POWER](https://power.larc.nasa.gov/) daily `PRECTOTCORR`, 1981–2025 | Rainfall behind the seasonal model | Freely available; NASA POWER asks to be acknowledged |
| NDMA / PDNA / World Bank flood damage reporting, 2010–2025 | Labels for the seasonal model, and the flood record on screen | Compiled from published reports, in `service/data` |
| CARTO basemaps | The district map on `/dashboard` | © OpenStreetMap contributors, © CARTO |

Code is MIT licensed. **Forecasts are estimates, not warnings.** For
evacuation orders and official alerts, follow the National Disaster
Management Authority and the Pakistan Meteorological Department.

## Known gaps

- The daily forecaster runs on simulated hydrology. Only the seasonal model
  is fitted on observations, and both say which they are.
- The seasonal model rests on 24 recorded events across four years. More
  labelled floods would move its metrics further than any modelling change.
- Labels are presence-only: a district-season absent from the damage record
  means no *reported* event, not no flood. The percentages are a floor.
- District extent on the map is a 32 km circle around the headquarters,
  pending GeoJSON boundaries.
- The district list covers flood-relevant districts, not all 160+.
- Nothing is retrained on a schedule: both bundles are refreshed by hand and
  committed, so a metric quoted here is the one the deployed service serves.

# Sailab Nazar

**The chance of flooding for any district in Pakistan.** Pick a district, a
date and how far ahead you want to look, and get a risk level you can quote,
along with the reasons behind it.

Sailab Nazar learned from eleven years of what actually happened:

- satellite flood maps (2015–2025)
- daily rainfall
- every recorded flood disaster

From those it gives the chance of flooding in the next 24 hours, 3 days or
7 days. It is built for journalists, researchers and readers who want a
defensible answer about one district. It is not a warning system, and it
doesn't use disaster-management vocabulary.

```
Next.js 15 · TypeScript · Tailwind v4  ·  FastAPI · scikit-learn
```

---

## Contents

- [What it does](#what-it-does)
- [How a forecast is answered](#how-a-forecast-is-answered)
- [Data and training](#data-and-training)
- [How good it is](#how-good-it-is)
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
| `/` | The landing page. It has a working gauge hero, the flood record, the three datasets the model learned from, a real answer from the model, and a map of all 160 districts shaded by how often satellites saw each one flooded. |
| `/dashboard` | The tool. You give a province, district, date, window (24 hours, 3 days or 7 days) and whether heavy rain is falling now. You get back a risk level, the chance of flooding, the kind of flood, the chance for each window, the four reasons that moved it, typical rainfall for those dates, the district's flood record by month, and the district outlined on a map. |

The answer never ships alone. The reasons come from the model itself, so
they can't contradict the number they stand next to.

![The landing page's coverage map: all 160 districts, shaded by how often satellites saw them flooded in the monsoon](docs/diagrams/coverage-map.png)

## How a forecast is answered

![How a forecast is answered: the dashboard posts the form to the forecast API, which scores the river and flash models and returns the higher chance](docs/diagrams/forecast-flow.png)

The dashboard sends the form to `POST /forecast`. Two models answer at once:

| Model | Learned from | Catches |
|---|---|---|
| **River and plains**: gradient-boosted trees, with constraints so that more rain or a longer window never lowers the chance | Copernicus GFM satellite flood maps, 2015–2025 | Rivers overtopping and water standing on the plains |
| **Flash and city**: logistic regression | EM-DAT disaster records, 2001–2025 | Flash floods in valleys and water in city streets. Radar misses both. |

The service turns the form into each model's features, using district tables
stored in the model file: typical rain for the dates, the district's
flood record, its location and its size. Then:

1. Each model scores every window (24 hours, 3 days, 7 days).
2. A dashboard district that spans several official districts (Karachi,
   Chitral, Kohistan) gets the average of its parts.
3. The higher of the two chances wins, and the answer says which kind of
   flood it is.
4. A longer window never shows a lower chance than a shorter one.
5. The chance becomes a level. Floods are rare, so the cut-offs sit low:

| Level | Chance | What it means |
|---|---|---|
| Low | under 5% | No action needed |
| Medium | 5 to 15% | Watch the forecast |
| High | 15 to 35% | Prepare to move |
| Severe | 35% and over | Move now |

The reasons come from occlusion: each input is swapped for its training
median, the row is scored again, and the difference is written out in
plain language, for example "Satellites saw Dadu flooded in 15% of August
weeks, 2015–2025".

If `NEXT_PUBLIC_API_URL` is not set, the dashboard falls back to a rough
local estimate and labels every answer as one.

## Data and training

![From public data to the trained models: four public datasets are built into training tables, trained in a Colab notebook into model.joblib](docs/diagrams/data-pipeline.png)

Training happens **outside this repository**, in a Colab or Jupyter
notebook. The raw data and build scripts live in `service/datasets/`, which
git ignores. The notebook writes one file, `model.joblib`, which goes into
`service/artifacts/`. The format of that file is documented at the top of
`service/app/model.py`.

| Dataset | What it gives the model |
|---|---|
| [Copernicus Global Flood Monitoring](https://global-flood.emergency.copernicus.eu/) | Every Sentinel-1 radar pass over Pakistan since 2015, about 74,000 scenes, reduced to how much of each district stood under water that day. This is the river model's label. |
| [CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3) | Daily rainfall on a 5 km grid, averaged over each district. It marks heavy-rain days (20 mm or more) and gives the typical rain for any district and date. |
| [EM-DAT](https://www.emdat.be/) | 73 flood and wet-landslide disasters since 2001, matched to the 117 districts they name. This is the flash model's label. |
| [OCHA district boundaries](https://data.humdata.org/dataset/cod-ab-pak) via HDX | All 160 districts. Used to average the rain and flood maps over each district, and simplified into `public/districts.geojson` and `lib/coverage.json` for the maps. |

The model was also checked against the TU Wien map of the 2022 flood and
NDMA's district records.

## How good it is

The river model was tested on 2024 and 2025, years it never saw while
training on 2015–2023. It is compared with a baseline that only knows the
district and the month.

| Window | ROC AUC | PR AUC | PR AUC, baseline | Flood rate |
|---|---|---|---|---|
| 24 hours | 0.903 | 0.261 | 0.218 | 2.0% |
| 3 days | 0.901 | 0.287 | 0.246 | 2.3% |
| 7 days | 0.907 | 0.347 | 0.313 | 2.8% |
| All | 0.905 | 0.319 | 0.275 | 2.5% |

PR AUC is the score that matters when floods are this rare. The model beats
the baseline on it in every window, mostly by reacting to heavy rain. The
flash model learns from far fewer events, so read its answers as "elevated
or not" rather than as exact odds. `GET /metrics` returns the full set.

## Running it

**Frontend**

```bash
npm install
npm run dev          # http://localhost:3000
npm run build
npm run typecheck
```

To use the real model, point the dashboard at the service:

```bash
NEXT_PUBLIC_API_URL=http://127.0.0.1:8010 npm run dev
```

**Service**

```bash
cd service
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8010
python -m pytest tests -q
```

The service starts without a trained model too, and `/health` reports
`degraded` until `artifacts/model.joblib` is in place.

Node 24 is required (`engines` pins `24.x`, which Vercel follows). CI
builds and typechecks the frontend on Node 24.

## Project layout

```
app/                    Next.js routes: landing, dashboard, metadata, 404
components/
  hero/                 gauge hero, flood intro, drifting debris
  landing/              flood record, datasets, explained answer, coverage map
  dashboard/            form, risk badge, result, district map, rainfall
  chrome/               header, footer river scene, wordmark
lib/                    geography, risk levels, /forecast client, coverage.json
public/districts.geojson  district outlines for the dashboard map
service/
  app/                  FastAPI app: model loading, forecast.py, schemas
  artifacts/            model.joblib from the notebook
  tests/                API tests, including /forecast against the real model
  datasets/             raw data, build scripts, notebook (git-ignored)
docs/                   brief, district report, presentation, diagrams
```

## API

| Endpoint | Returns |
|---|---|
| `GET /health` | Model state. Never fails; reports `degraded` with a reason when no model is loaded. |
| `GET /model` | The loaded model's features, with descriptions and training medians. |
| `GET /metrics` | The held-out test scores above. |
| `GET /districts` | The coverage table, generated from `lib/geography.ts`. |
| `POST /forecast` | The dashboard's question: level, chance, kind of flood, the chance for all three windows, reasons, typical rain and the monthly flood record. |
| `POST /predict` | Low level: score one row of the river model's own features and see how much each one moved it. |

```json
POST /forecast
{ "province": "sindh", "district": "Dadu", "date": "2026-08-20",
  "horizon": "3d", "heavy_rain_now": true }
```

```json
{
  "level": "Severe",
  "probability": 45.4,
  "kind": "river",
  "horizon_probabilities": { "24h": 44.3, "3d": 45.4, "7d": 58.4 },
  "factors": [
    { "text": "Satellites saw Dadu flooded in 15% of August weeks, 2015–2025",
      "direction": "raises", "weight": 1.0, "points": 45.44 },
    { "text": "Heavy rain falling in the area now",
      "direction": "raises", "weight": 0.74, "points": 33.61 }
  ],
  "rainfall": [ { "day": "2026-08-21", "mm": 2.7, "ahead": true } ],
  "flood_months": [ { "month": "Aug", "pct": 15.0 } ],
  "notes": ["River and plains flood risk comes from satellite flood maps, 2015–2025."],
  "date": "2026-08-20",
  "districts": ["Dadu"]
}
```

The example is shortened. An unknown district returns `404`, and a model
file without the district tables returns `503`.

## Design

The reference object is a painted staff gauge standing in a river, read
against a bleached sky. The theme is light only: the site is read in
daylight, often outdoors. Flat planes and hairline rules do the work
shadows would. Type is Archivo for signage-grade display and Martian Mono
for anything measured, because mono marks "this is a reading".

The hero is the one memorable element: an SVG gauge whose water rises
toward the cursor and whose waterline label moves through *safe → rising →
high risk*. It encodes a real level, not decoration.

`PRODUCT.md` carries the strategy and the anti-references; `DESIGN.md`
carries tokens, components and motion rules. Read those before changing
anything visual. The diagrams in `docs/diagrams/` are self-contained HTML
files, and the PNGs are exported from them.

## Accessibility

The target is WCAG 2.2 AA, verified rather than assumed.

- Text under 24px has at least 4.5:1 contrast; large text and UI marks have
  at least 3:1.
- Risk levels are shown by name, by a 1–4 tick count, and by position, never
  by colour alone, so they survive greyscale.
- The hero gauge is a `role="slider"`: arrow keys and Page Up/Down move the
  water, and Home and End jump to resting and ceiling.
- `prefers-reduced-motion` freezes the gauge mid-stage and drops the flood
  intro entirely.
- The map and the rainfall chart each carry a full text equivalent.

## Deploying

`DEPLOY.md` has the procedure. In short:

- **Frontend:** a static Next.js build that needs `NEXT_PUBLIC_API_URL` and
  `NEXT_PUBLIC_SITE_URL`.
- **Service:** one container from `service/Dockerfile`, with
  `ALLOWED_ORIGINS` set to the deployed frontend's origin.

A strict Content-Security-Policy, HSTS and frame-denial ship in
`next.config.ts`. The maps need no tile server or API key.

## Data and attribution

| Source | Used for | Credit |
|---|---|---|
| Copernicus Global Flood Monitoring | River model labels | © European Union, Copernicus Emergency Management Service |
| CHIRPS v3 | Rainfall features and typical rain | Climate Hazards Center, UC Santa Barbara |
| EM-DAT | Flash model labels | CRED / UCLouvain, free for non-commercial use |
| OCHA administrative boundaries | District averaging and map outlines | OCHA, via the Humanitarian Data Exchange |

The code is MIT licensed. **Forecasts are estimates, not warnings.** For
evacuation orders and official alerts, follow the National Disaster
Management Authority and the Pakistan Meteorological Department.

## Known gaps

- The model knows the district, the season and whether heavy rain is
  falling. It doesn't see today's river levels or the weather forecast.
- Satellites count the river's normal summer spread as flooding in a few
  wide river beds (Bhakkar, Leiah, Khushab, Lakki Marwat), so those
  districts read higher than their disaster record. The answer says so when
  that happens.
- The flash model rests on 73 recorded disasters. Treat its numbers as a
  signal, not exact odds.
- The dashboard offers 76 flood-relevant districts. The model covers all
  160.

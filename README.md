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
| `/dashboard` | The tool. You give a province, district, date, window (24 hours, 3 days or 7 days) and whether heavy rain is falling now. You get back a risk level, the chance of flooding, the kind of flood, the chance for each window, the four reasons that moved it, the rainfall for those dates (recorded or forecast), the district's flood record by month, and the district outlined on a map. |

The answer never ships alone. The reasons come from the model itself, so
they can't contradict the number they stand next to.

![The landing page's coverage map: all 160 districts, shaded by how often satellites saw them flooded in the monsoon](docs/diagrams/coverage-map.png)

## How a forecast is answered

![How a forecast is answered: the dashboard posts the form to the forecast API, which scores the river and flash models and returns the higher chance](docs/diagrams/forecast-flow.png)

The dashboard sends the form to `POST /forecast`. Two models answer at once:

| Model | Learned from | Catches |
|---|---|---|
| **River and plains**: gradient-boosted trees, with constraints so that more rain, a higher river or a longer window never lowers the chance | Copernicus GFM satellite flood maps, 2015–2025 | Rivers overtopping and water standing on the plains |
| **Flash and city**: logistic regression | EM-DAT disaster records, 2001–2025 | Flash floods in valleys and water in city streets. Radar misses both. |

The service turns the form into each model's inputs. From tables stored in
the model file: the district's flood record, its location, its size and how
big its rivers are. And **rain**, which the service looks up itself
(`service/app/rain.py`): rain over the last 30 days and the window ahead, in
the district and over the river catchment up to 300 km upstream. Past dates
use recorded CHIRPS rain saved in the model file. Recent and future days come
from [Open-Meteo](https://open-meteo.com/), with no API key; its forecast reaches 16 days
ahead. If no rain is available for a day, because it is too far ahead or the
weather service did not answer, typical rain for the season stands in, and
the answer says so. The heavy-rain box means at least 25 mm today.

The river model also reads **river flow** (`service/app/flow.py`): how much
water the district's main river carries today compared with normal for the
season, whether it is rising, and the highest flow expected in the window.
Past dates use the GloFAS v4 record saved in the model file; recent days and
the GloFAS forecast come from Open-Meteo's flood API, and typical flow for the
season stands in when neither is available. 38 districts have no large river
in GloFAS (most of Balochistan, the Thar desert, parts of Karachi) and are
read on rain alone. Then:

1. Each model scores every window (24 hours, 3 days, 7 days).
2. A dashboard district that spans several official districts (Karachi,
   Chitral, Kohistan) gets the average of its parts.
3. The higher of the two **levels** wins, and the answer says which kind of
   flood it is. Flash chances are small numbers even when risk is clearly
   up, so the flash model has its own cut-offs (Medium 2.5%, High 6%,
   Severe 15%).
4. A longer window never shows a lower chance than a shorter one. At the
   same level, the higher of the two chances is shown.
5. The river chance is corrected to the flood rate actually seen in
   held-out years (calibration): of all the days it shows about 20%,
   satellites saw flooding beyond the usual seasonal water on about 20%.
   Then the chance becomes a level. Floods are rare, so the cut-offs sit
   low (river model shown):

| Level | Chance | What it means |
|---|---|---|
| Low | under 4% | No action needed |
| Medium | 4 to 6% | Watch the forecast |
| High | 6 to 14% | Prepare to move |
| Severe | 14% and over | Move now |

The reasons come from occlusion: each input is swapped for its training
median, the row is scored again, and the difference is written out in
plain language, for example "Satellites saw Dadu flooded in 15% of August
weeks, 2015–2025", "Rain upstream in the river catchment: about 60 mm in 3 days" or
"Main river: 7,395 m³/s today, far above normal for August (usually 2,187)".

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
| [Copernicus Global Flood Monitoring](https://global-flood.emergency.copernicus.eu/) | Every Sentinel-1 radar pass over Pakistan since 2015, about 74,000 scenes, reduced to how much of each district stood under water that day. This is the river model's label: a scene counts as a flood when the share under water is 1.5 times what the district usually has at that month's peak, so wide river beds that spread every summer do not count. |
| [CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3) | Daily rainfall on a 5 km grid, averaged over each district and over each district's upstream catchment, 2014–2025. The rain inputs for training and for past dates, and the typical rain for any district and date. |
| [HydroRIVERS](https://www.hydrosheds.org/products/hydrorivers) (HydroSHEDS) | The river network: which catchment drains into each district, and how big its rivers are. Also the rivers drawn on the dashboard map. |
| [GloFAS v4](https://global-flood.emergency.copernicus.eu/) (Copernicus), via [Open-Meteo's flood API](https://open-meteo.com/en/docs/flood-api) | Daily flow of each district's main river on a 5 km grid, 2014–2025, for training and past dates; live, recent flow and the GloFAS forecast. |
| [Open-Meteo](https://open-meteo.com/) | Live: recent rain and the rain forecast for dates past the CHIRPS record. Not used in training. |
| [EM-DAT](https://www.emdat.be/) | 73 flood and wet-landslide disasters since 2001, matched to the 117 districts they name. This is the flash model's label. |
| [OCHA district boundaries](https://data.humdata.org/dataset/cod-ab-pak) via HDX | All 160 districts. Used to average the rain and flood maps over each district, and simplified into `public/districts.geojson` and `lib/coverage.json` for the maps. |

The model was also checked against the TU Wien map of the 2022 flood and
NDMA's district records. For v3, five candidate datasets were tested the same
way as below: river flow, temperature (ERA5), terrain (HydroSHEDS elevation),
built-up land (GHSL) and combinations. Only river flow improved the results,
so only river flow was added; in the flash model its effect came out
negative, so it feeds the river model only.

## How good it is

**District by district, on real flood dates.** `events_test.csv` lists 669
flood dates in 132 districts, 2015–2025: EM-DAT disasters, the first
satellite-seen flood after a dry spell, and dated news events (2020 Karachi,
2022 Sindh, Balochistan and KP, 2024 Gwadar, 2025 Buner and Punjab). Each
is compared with the same calendar dates in that district's other years.
Every year is held out in turn (trained on the other ten), so no flood is
scored by a model that saw it. The forecast is issued the day before, for the
next 3 days.

| | v1 (district and season only) | v2 (with rain) | v3 (rain and river flow) | v3.1 (season-aware labels) |
|---|---|---|---|---|
| Floods rated Medium or higher | 51% | 57% | 59% | 51%* |
| Floods rated High or higher | 28% | 36% | 36% | 30%* |
| News-reported floods rated High or higher | 5% | 55% | 59% | 68% |
| Normal dates wrongly rated Medium or higher | | 42% | 37% | 37% |
| Normal dates wrongly rated High or higher | 21% | 16% | 14% | 15% |
| Flood year ranked above the same district's normal years | 35% | 55% (news events 85%) | 58% (news events 92%) | 56% (news events 92%) |

\* The flood list includes 165 satellite "floods" that were only the river's
usual summer spread over a wide bed (Bhakkar, Leiah, Khushab, Lakki Marwat).
v3.1 no longer counts those as floods, by design. On the other 504 (EM-DAT,
news, and satellite floods beyond the season), v3.1 rates 31% High or higher
against v3's 27%, with no more false alarms; in the riverbed districts, false
High alarms on normal August dates fell from about 60% to under 20%.

v1 could not tell 2022 from 2023: same district, same date, same answer. v2
reads the rain, so it can. v3 also sees floods that arrive down the river:
Kasur (Ravi and Sutlej, August 2025) and Multan (Chenab, September 2025) went
from Low to High. With no forecast (typical rain ahead, today's flow held),
news floods at High or higher drop to 55%.

**River model, held-out years.** Trained on 2015–2023, tested on 2024–2025:
ROC AUC 0.948 and PR AUC 0.250 against a 1.8% rate of floods beyond the season
(v3, on the older labels that counted riverbed spread: 0.961 and 0.364 against
2.5%; the two are not comparable, as the season-aware question is harder). Over all eleven held-out years in turn, PR AUC
is 0.337 (v2: 0.325). The river model's chances are calibrated (see step 5 above). The flash model learns from far fewer
events and could not be calibrated reliably, so read its answers as
"elevated or not" rather than as exact odds. `GET /metrics` returns the full set.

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
| `POST /forecast` | The dashboard's question: level, chance, kind of flood, the chance for all three windows, reasons, rainfall (each day marked recorded, weather or typical) and the monthly flood record. |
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
  "rainfall": [ { "day": "2026-08-21", "mm": 2.7, "ahead": true, "source": "weather" } ],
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
| HydroRIVERS | River catchments and the map's rivers | Lehner & Grill 2013, HydroSHEDS |
| GloFAS v4 | River flow, history and forecast | Copernicus Emergency Management Service, © European Union; served by Open-Meteo |
| Open-Meteo | Live rain, rain forecast and river flow | Open-Meteo.com, CC BY 4.0; free for non-commercial use |
| EM-DAT | Flash model labels | CRED / UCLouvain, free for non-commercial use |
| OCHA administrative boundaries | District averaging and map outlines | OCHA, via the Humanitarian Data Exchange |

The code is MIT licensed. **Forecasts are estimates, not warnings.** For
evacuation orders and official alerts, follow the National Disaster
Management Authority and the Pakistan Meteorological Department.

## Known gaps

- River flow is modelled (GloFAS), not measured at gauges, and each district
  reads one point on its largest river. Nowshera's point is on the Indus,
  not the Kabul that floods it, and GloFAS underestimates the 2022 Swat and
  Kabul peak, so Nowshera and Charsadda (2010, 2022) are still rated Low.
  Dam and barrage releases are only partly captured.
- Live rain comes from Open-Meteo, the training rain from CHIRPS. The two
  measure rain differently, so live answers can lean a little high or low.
- Satellite radar misses fast valley floods: in the 2022 flood it saw no more
  water in Nowshera, Charsadda, Peshawar or Swat than in a normal year. Only
  the flash model (EM-DAT) speaks for those valleys, and it rests on few
  records.
- The flash model rests on 73 recorded disasters. Treat its numbers as a
  signal, not exact odds.
- The dashboard offers 76 flood-relevant districts. The model covers all
  160.

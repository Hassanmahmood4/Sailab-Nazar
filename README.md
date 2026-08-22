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

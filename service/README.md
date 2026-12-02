# Sailab Nazar — prediction service

FastAPI service that serves one binary flood-risk classifier. The model is
trained outside this repository, in a Colab / Jupyter notebook, and copied
in as `artifacts/model.joblib`.

```bash
pip install -r requirements-dev.txt
cp /path/to/model.joblib artifacts/       # from the notebook
uvicorn app.main:app --reload --port 8010
python -m pytest tests -q
```

Without `artifacts/model.joblib` the service still starts; `/health`
reports `degraded` and `/predict` returns `503`.

## The model file

A dict saved with `joblib.dump`; the exact format is at the top of
`app/model.py`. In short: the fitted model (anything with
`predict_proba`), the feature list in column order with plain-language
descriptions, each feature's training median, and optional metadata and
held-out metrics.

Train with the same scikit-learn minor version as `requirements.txt`
(currently 1.8); pickles are not guaranteed to load across minors.

## API

`GET /health` · `GET /model` · `GET /metrics` · `GET /districts` ·
`POST /forecast` · `POST /predict` — see the API section of the repository README.

`/forecast` (in `app/forecast.py`) turns the dashboard form into features
with the lookup tables saved in the model file, scores both models, and
returns the higher. Dashboard districts that cover several official
districts (Karachi, Chitral, Kohistan) get the average of their parts. A
longer window never reports a lower chance than a shorter one.

`/predict` explains each answer by occlusion: every feature in turn is set
to its training median and the row re-scored; the difference, in
percentage points, is that feature's contribution.

## Layout

```
app/model.py           bundle format, loading, scoring, contributions
app/main.py            FastAPI app
app/schemas.py         request / response shapes
app/districts.py       district coverage (generated from lib/geography.ts)
artifacts/             model.joblib goes here
tests/test_service.py  API tests against a small stand-in model
```

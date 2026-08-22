# Deploying

Two pieces ship separately: the Next.js frontend (static-rendered, no server
data fetching) and the FastAPI prediction service (one container, one model
file). The frontend works without the service — it falls back to a local
deterministic model — so deploy them in either order.

## 1. Prediction service

The image serves; it does not train. `artifacts/model.joblib` and
`artifacts/metrics.json` are tracked, so a clone can be built directly.

```bash
cd service
docker build -t sailab-nazar-service .
docker run -p 8000:8000 \
  -e ALLOWED_ORIGINS=https://your-site.example \
  sailab-nazar-service
```

Any Docker host works — Render, Railway, Fly.io, Cloud Run. Two settings
matter:

| Variable | Value | Why |
|---|---|---|
| `PORT` | injected by the host | The container binds `0.0.0.0:$PORT`. |
| `ALLOWED_ORIGINS` | comma-separated origins of the deployed frontend | The dashboard calls `/predict` from the browser. An origin missing here fails as a CORS block, which the UI reports as "the forecast service did not respond". |

Include every origin the site answers on — apex, `www`, and any preview
domains. Health check path is `GET /health`; it never fails, and reports
`degraded` with a reason if the model could not load.

## 2. Frontend

```bash
npm ci
npm run build
npm start        # or deploy to any Next.js host
```

Environment, both read at **build** time — redeploy after changing either:

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_URL` | Public base URL of the service, e.g. `https://sailab-nazar-service.onrender.com`. Unset means the local fallback model. |
| `NEXT_PUBLIC_SITE_URL` | Canonical origin of the site. Drives metadata, `robots.txt`, `sitemap.xml`, and link previews. |

On Vercel the defaults are correct: build `npm run build`, no root-directory
override, `.vercelignore` keeps `service/` and `docs/` out of the upload.

`NEXT_PUBLIC_API_URL` is also written into the `connect-src` directive of the
Content-Security-Policy in `next.config.ts`, so the browser will refuse calls
to a service that is not the configured one.

## 3. After deploying

- `GET /health` on the service returns `model_loaded: true`.
- The dashboard returns a forecast for a district, and prints *model connected
  · simulated readings* under the issue time. That line is correct until
  `app/providers.py` is pointed at live IRSA and PMD feeds — the model is
  trained on simulated hydrology, and every response says so.
- `https://your-site/robots.txt` and `/sitemap.xml` name the deployed origin,
  not the placeholder.

## Retraining

Not part of a deploy. Rebuild the dataset and model locally, commit the new
artifacts, and redeploy the service image:

```bash
cd service
pip install -r requirements-dev.txt
python -m training.build_dataset && python -m training.train
```

The seasonal model rebuilds separately, and needs network access for the
rainfall pull:

```bash
python -m training.fetch_rainfall && python -m training.build_rainfall
python -m training.train_seasonal
```

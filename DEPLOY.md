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

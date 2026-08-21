# Prediction service. Slim base, no build toolchain in the final image.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

WORKDIR /srv

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# app/ carries the model contracts, artifacts/ the trained bundles, data/
# the observed flood record the seasonal model reads at request time.
# training/ is not copied: the image serves, it does not train.
COPY app ./app
COPY data/pakistan_flood_damage_district_level.csv ./data/
COPY artifacts/model.joblib artifacts/metrics.json ./artifacts/
COPY artifacts/seasonal_model.joblib artifacts/seasonal_metrics.json ./artifacts/

# Run unprivileged.
RUN useradd --create-home --uid 10001 gauge && chown -R gauge:gauge /srv
USER gauge

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('PORT','8000')}/health\",timeout=4)"

# One worker: the model is ~1.3 MB in memory and predictions are single-digit
# milliseconds. Scale with replicas, not threads.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-server-header"]

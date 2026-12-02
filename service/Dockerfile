# Prediction service. Slim base, no build toolchain in the final image.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

WORKDIR /srv

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# app/ is the service, artifacts/ the bundle trained in the notebook.
# Without artifacts/model.joblib the image starts and reports degraded.
COPY app ./app
COPY artifacts/ ./artifacts/

# Run unprivileged.
RUN useradd --create-home --uid 10001 gauge && chown -R gauge:gauge /srv
USER gauge

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('PORT','8000')}/health\",timeout=4)"

# One worker; scale with replicas, not threads.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-server-header"]

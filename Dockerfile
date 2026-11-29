FROM node:22-slim AS web
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ARG PRELOAD_MODELS=true
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DATABASE_PATH=/data/taulsaathi.sqlite MODEL_CACHE=/models-cache IMAGE_MODELS=/opt/taulsaathi-models \
    HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_XET=1 CT2_USE_MKL=0
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak-ng libgomp1 fonts-dejavu-core ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home app \
    && install -d -o app -g app /data /models-cache /opt/taulsaathi-models /app
WORKDIR /app
COPY backend/requirements-prod.lock /tmp/requirements.lock
RUN pip install --no-cache-dir -r /tmp/requirements.lock
COPY backend/ backend/
COPY scripts/download-model.py scripts/download-model.py
COPY fixtures/audio/ fixtures/audio/
COPY --from=web /build/dist frontend/dist
USER app
RUN if [ "$PRELOAD_MODELS" = "true" ]; then \
      timeout 1200 python scripts/download-model.py --cache /opt/taulsaathi-models --vosk --allow-missing \
        || echo 'Model preload timed out. The app will boot and report model availability.'; \
    fi
EXPOSE 3000
CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "3000"]

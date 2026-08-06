# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir .

COPY configs ./configs
COPY data ./data

RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/output \
    && chown -R appuser:appuser /app
USER appuser

ENTRYPOINT ["etl-pipeline"]
CMD ["run", "--config", "configs/sample_pipeline.yaml"]

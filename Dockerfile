# One image for the pipeline, the API, the dashboard and MLflow (ADR 0011).
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.7 /uv /bin/uv

WORKDIR /app

# The packages first: this slow step is reused as long as uv.lock does not change.
COPY pyproject.toml uv.lock ./
RUN UV_PYTHON_DOWNLOADS=never UV_COMPILE_BYTECODE=1 uv sync --locked --no-dev --no-cache

COPY ingestion ingestion
COPY ml ml
COPY serving serving
COPY transform transform
COPY infra/docker/pipeline.sh pipeline.sh

# dbt writes its temporary files outside the code, which the user below cannot change.
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    GIT_PYTHON_REFRESH=quiet \
    DBT_TARGET_PATH=/tmp/dbt/target \
    DBT_LOG_PATH=/tmp/dbt/logs \
    DBT_SEND_ANONYMOUS_USAGE_STATS=false

# Not root. A new volume mounted on data/ takes its owner from this folder.
RUN useradd --create-home app && mkdir data && chown app data
USER app

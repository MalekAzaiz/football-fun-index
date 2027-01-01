# One image for the pipeline, the API, the dashboard and MLflow (ADR 0011).
FROM python:3.13-slim AS app

COPY --from=ghcr.io/astral-sh/uv:0.11.7 /uv /bin/uv

WORKDIR /app

# The packages first: this slow step is reused as long as uv.lock does not change.
COPY pyproject.toml uv.lock ./
RUN UV_PYTHON_DOWNLOADS=never UV_COMPILE_BYTECODE=1 uv sync --locked --no-dev --no-cache

COPY ingestion ingestion
COPY ml ml
COPY serving serving
COPY transform transform
COPY infra/docker/pipeline.sh infra/docker/cloud_pipeline.sh ./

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

# The Git commit, for the link on the dashboard. Last, because it changes with each version.
ARG APP_COMMIT=""
ENV APP_COMMIT=$APP_COMMIT

# The same image plus Airflow (ADR 0012), in its own environment: its packages and ours never mix.
FROM app AS airflow

USER root
ARG AIRFLOW_VERSION=3.4.1
RUN uv venv /opt/airflow \
    && uv pip install --no-cache --python /opt/airflow "apache-airflow==${AIRFLOW_VERSION}" \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-3.13.txt"
COPY orchestration/dags orchestration/dags

# Last in the PATH, so that `python` and `dbt` in a DAG are the ones of the project.
# One task at a time: DuckDB accepts one writer. No password: the port is open on this computer only.
ENV PATH="$PATH:/opt/airflow/bin" \
    AIRFLOW_HOME=/home/app/airflow \
    AIRFLOW__CORE__DAGS_FOLDER=/app/orchestration/dags \
    AIRFLOW__CORE__LOAD_EXAMPLES=false \
    AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=false \
    AIRFLOW__CORE__DEFAULT_POOL_TASK_SLOT_COUNT=1 \
    AIRFLOW__CORE__PARALLELISM=1 \
    AIRFLOW__CORE__SIMPLE_AUTH_MANAGER_ALL_ADMINS=true \
    AIRFLOW__USAGE_DATA_COLLECTION__ENABLED=false
RUN mkdir "$AIRFLOW_HOME" && chown app "$AIRFLOW_HOME"
USER app
CMD ["airflow", "standalone"]

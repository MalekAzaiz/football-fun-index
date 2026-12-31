"""Twice a day: save the new results and fixtures, then rebuild the tables."""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

with DAG(
    "daily_ingest",
    description="Download the new results and fixtures, then run dbt build",
    # UK time, like the source: results come out at night, fixtures in the afternoon
    schedule="0 6,18 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="Europe/London"),
    catchup=False,  # after a stop, run once: each download has the whole season
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["football-fun-index"],
):
    ingest = BashOperator(
        task_id="ingest", bash_command="python -m ingestion.football_data", cwd="/app"
    )
    transform = BashOperator(task_id="transform", bash_command="dbt build", cwd="/app/transform")
    ingest >> transform

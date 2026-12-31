"""Every Tuesday: train the served model again, with the matches of the weekend."""

from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

with DAG(
    "weekly_retrain",
    description="Refresh the data, train the model on every played match, then serve it",
    schedule="0 7 * * 2",  # UK time
    start_date=pendulum.datetime(2026, 12, 1, tz="Europe/London"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["football-fun-index"],
):
    # Same steps as daily_ingest, so that training never depends on whether that DAG has run.
    # Downloading twice is harmless: nothing is saved twice.
    ingest = BashOperator(
        task_id="ingest", bash_command="python -m ingestion.football_data", cwd="/app"
    )
    transform = BashOperator(task_id="transform", bash_command="dbt build", cwd="/app/transform")
    # The API sees the new version by itself (ADR 0012)
    fit = BashOperator(task_id="fit", bash_command="python -m ml.fit", cwd="/app")
    ingest >> transform >> fit

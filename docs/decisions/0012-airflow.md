# 0012 - Schedule the pipeline with Airflow, in one optional container

- Date: 2026-12-31
- Status: accepted

## Context
New results and fixtures appear several times a week. Until now, someone had to start the
pipeline by hand. DuckDB accepts one writer at a time, and the API kept its model until a restart
(ADR 0011), so a model trained on a schedule would not have been served.

## Decision
- **Two DAGs that only launch the commands of the project.** No project logic lives in Airflow, so
  the same commands can run elsewhere later.
- **`daily_ingest`, at 06:00 and 18:00 UK time:** ingestion, then `dbt build`. The source publishes
  results at night, and fixtures on Friday before 17:00 and Tuesday before 13:00. With the morning
  run alone, the matches of Tuesday evening would arrive after they were played.
- **`weekly_retrain`, on Tuesday at 07:00 UK time:** ingestion, `dbt build`, then training. It
  refreshes the data itself, so it never trains on old tables, even if `daily_ingest` did not run.
- **Features often, model weekly.** The form of the teams is refreshed twice a day, and predictions
  use it at once. A weekend adds about 50 matches to more than 9,600: too few to change what the
  model learned.
- **`airflow standalone`:** one container, with a SQLite database. Airflow reserves this mode for
  trying it and for local development, which is our case. Postgres and one container per Airflow
  service would be closer to production, but heavier for two small DAGs.
- **Optional:** it starts only with `docker compose --profile airflow up`.
- **Its own Python environment**, in a second image built on top of the first. The packages of
  Airflow and those of the project cannot conflict.
- **One task at a time, with two retries.** DuckDB refuses a second writer, and refuses to write
  while someone reads.
- **Missed runs:** if the computer was off, the latest missed run starts when Airflow is back. The
  older ones are skipped, because each download has the whole season.
- **The API asks MLflow which version to serve** on each request, and loads it again only when it
  changed. This replaces the limit noted in ADR 0009 and ADR 0011.
- **No password:** the page is open on this computer only.

## Consequences
- The schedule works only while the computer and Docker are on. Running all the time needs the
  cloud (T5.5), where the place that runs these commands will be chosen again.
- During a `dbt build`, the API and the dashboard ask to try again, for about 30 seconds.
- A new model is served without being compared with the previous one. Going back to an older
  version means moving the `served` label.
- The project packages do not include Airflow, so the DAGs are checked in CI inside the image, not
  by pytest.

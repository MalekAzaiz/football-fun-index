# 0015 - Run the pipeline on Cloud Run jobs, with the data in a bucket

- Date: 2026-12-31
- Status: accepted

## Context
The data must stay fresh without a personal computer (T5.5). Airflow (ADR 0012) needs a machine
that is always on, which costs money every month for about four minutes of work a day.

## Decision
- **Two Cloud Run jobs**, `refresh` and `retrain`, run the same Docker image as on a computer
  (ADR 0011). Cloud Run starts a machine for the run, then stops it.
- **Cloud Scheduler starts them** at the times of the Airflow DAGs: 06:00 and 18:00, and Tuesday
  at 07:00 (UK time). Airflow stays the local orchestrator.
- **The app reads the DuckDB file, not BigQuery.** The code is the same as on a computer, and a
  file of a few MB costs almost nothing. BigQuery stays a tested second target (ADR 0013).
- **A run works on a copy of the bucket**, because a mounted bucket has no file locking, which
  DuckDB and SQLite need. The results are copied back only if the download, dbt and its tests
  passed. A failed run leaves the online data as it was.
- **One account per role.** `scheduler` can only start these two jobs. `pipeline` can only write
  the data. Neither has a key.

## Monthly cost
Measured: about 2 minutes per run with 1 CPU and 2 GB of memory, 17 MB of data, and an image of
0.46 GB.

| | Used | Free |
|---|---|---|
| Jobs | about 9,000 CPU-seconds | 240,000 |
| Schedules | 2 | 3 |
| Images | 0.46 GB per version, two kept at most | about 0.5 GB |

So a few cents at most. The public services of T5.5b will be the main cost.

## Consequences
- Two schedules describe the same work, in the DAGs and in Terraform: change both.
- Files are copied one by one, so a visitor can see the new model with the old tables for a
  second. This does no harm.
- Two runs at the same moment could overwrite each other. The schedules are an hour apart, and
  a run is stopped after 30 minutes. It may be tried once more, which still fits.

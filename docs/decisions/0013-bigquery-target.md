# 0013 - The same dbt project on DuckDB and BigQuery

- Date: 2026-12-31
- Status: accepted

## Context
The app will be hosted on Google Cloud (T5.5), where a DuckDB file on one computer is not enough.
The tables must exist in a cloud warehouse, without a second version of the SQL to maintain.
BigQuery cannot read the CSV files on this computer, and writes some SQL differently.

## Decision
- **Two targets, one project.** `dev` is DuckDB and stays the default. `prod` is BigQuery, with
  `uv run poe transform-prod`.
- **Small macros for the differences** (`transform/macros/cross_database.sql`): dates, text
  patterns, number types and the odds columns. The models stay the same for both. Where one way of
  writing works on both, we use it instead of a macro.
- **A loader for the raw files.** `uv run poe load-bigquery` copies every snapshot to the dataset
  `raw`, as text. It replaces the tables each time, so nothing is there twice. The files are small:
  loading only what is new would add code for a few seconds.
- **Location: EU.** It cannot be changed later without building the tables again.
- **No key file.** dbt and the loader use the Google account signed in with `gcloud`.
- **Costs under control:** a query that would read more than 1 GB is refused. A full build reads
  about 2 GB in total, and the first 1 TiB of each month is free.
- **`dbt-bigquery` is an optional group**, so the Docker images and CI do not carry it.

## Consequences
- The two databases give the same results. On 2026-12-31, for the 9,661 scored matches, every
  score and feature was equal to at least 12 decimals.
- CI builds on DuckDB only: it has no access to Google Cloud. A model that works on DuckDB can
  still fail on BigQuery, so run `transform-prod` after changing the SQL.
- The training, the API and the dashboard still read DuckDB. They move with T5.5.
- The datasets are created by the loader and dbt. Terraform takes them over in T5.3.

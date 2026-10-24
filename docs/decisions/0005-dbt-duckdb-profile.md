# 0005 - dbt on DuckDB: profile in the repo, CSV snapshots read in place

- Date: 2026-10-24
- Status: accepted

## Context
From T1.3 on, every transformation is SQL in dbt. dbt needs two things: a **profile**
(which database to write to) and **sources** (where the raw data is). Locally the
database is DuckDB (ADR 0001); BigQuery comes later (T5.2). The raw data is a set of
immutable CSV snapshots (ADR 0003).

## Decision
- **Adapter:** `dbt-duckdb` on dbt Core 1.x. The dbt CLI announces a v2; we stay on v1,
  which is installed, works with DuckDB, and is what most teams use today.
- **Profile in the repo** (`transform/profiles.yml`), not in `~/.dbt/`. It holds only a
  local file path, no secret, so a fresh clone (or CI) works with no setup. One target,
  `dev`, writing to `data/warehouse.duckdb` (gitignored), `threads: 1` because DuckDB
  allows one writer per file. A `prod` BigQuery target is added in T5.2; its credentials
  will come from environment variables, never from this file.
- **dbt always runs from `transform/`** (poe tasks set `cwd`), so relative paths are
  stable: `../data/...`.
- **Sources read the CSVs in place.** The source `football_data.matches` is a DuckDB
  `read_csv` over all snapshots (`external_location` in `sources.yml`), with
  `union_by_name` (columns differ between seasons), `all_varchar` (no type guessing;
  staging casts types explicitly) and `filename` (season, league and snapshot come from
  the path). No Python load step and no copy of the raw data.

## Consequences
- One source of truth: the raw files. The warehouse can be deleted and rebuilt at any
  time with `uv run poe transform`.
- Each query on the source re-reads the CSVs. Fine at this size (30 files, ~9k rows);
  staging can be materialised as a table if it ever gets slow.
- The source holds every snapshot: staging must keep only the latest one per league and
  season (T1.3).
- DuckDB strips the UTF-8 BOM of the raw files when reading: the first column is `Div`.
- Moving to BigQuery needs a different source definition (files loaded to GCS/BigQuery),
  but models stay unchanged because they only use `source()` and `ref()`.

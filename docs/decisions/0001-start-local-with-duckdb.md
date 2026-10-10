# 0001 - Start local with DuckDB, move to BigQuery later

- Date: 2026-10-10
- Status: accepted

## Context
The project must run end to end for free, on a laptop, and still show cloud-warehouse
skills (BigQuery appears in many data engineering postings). One StatsBomb season is a
few hundred MB of JSON: no need for a cluster.

## Decision
- Phases 1-4 run locally on **DuckDB** through **dbt-duckdb**. DuckDB reads JSON files
  directly, needs no server, and is fast at this size.
- In Phase 5, **BigQuery** becomes a second dbt target (`prod`). The SQL models stay the
  same; only the profile changes.
- Python dependencies with **uv**, tasks with **poethepoet** (`uv run poe <task>`), because
  the main dev machine is Windows without `make`, and CI runs the exact same commands.

## Consequences
- Fast iteration and zero cost early on.
- Some SQL may need small dialect fixes when switching to BigQuery (handled in T5.2).
- Spark is not used: the data size does not justify it (see Backlog).

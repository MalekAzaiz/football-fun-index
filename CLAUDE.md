# Football Fun Index

Predicts how entertaining a football match will be (before kickoff) and measures how
entertaining it is (from match events). Portfolio project: its purpose is to show
end-to-end data engineering skills to recruiters. **Clean, explainable, tested code beats
clever code.** Every choice must be defendable in an interview.

## How we work (read every session)
- The plan lives in `docs/ROADMAP.md`. Work only on the task the user picked (or the next
  unchecked one via `/next-task`). Out-of-scope ideas go to the ROADMAP **Backlog**, not
  into the code.
- Session history lives in `docs/PROGRESS.md`. Read the last entry before starting.
- Architecture choices are recorded in `docs/decisions/NNNN-title.md` (short ADRs).
- Flow per task: `/next-task` (plan, wait for approval) -> implement on a branch
  `task/<id>-<slug>` -> `uv run poe check` green -> `/wrap-up` (PROGRESS, ROADMAP, commit
  proposal). Never commit, merge or push without the user's OK.
- A task is done when its **"Done when"** criterion is verified, with evidence (command
  output). Do not polish beyond it.
- Ask before adding a new dependency, tool or cloud service.

## Architecture: layers, data flows one way
| # | Layer | Folder | Output |
|---|-------|--------|--------|
| 1 | Ingestion | `ingestion/` | raw files in `data/raw/<source>/`, never modified |
| 2 | Transformation | `transform/` (dbt) | `stg_*`, `int_*` tables |
| 3 | Labeling | `transform/models/marts/` | `fct_match_fun_score` (the target) |
| 4 | Features | `transform/models/marts/` | `ml_training_set`, `ml_upcoming_matches` |
| 5 | Training | `ml/` | model + metrics in MLflow |
| 6 | Serving | `serving/` | FastAPI + Streamlit |
| 7 | Live | `streaming/` | real-time fun-o-meter |
| - | Orchestration | `orchestration/dags/` | Airflow DAGs |
| - | Infra | `infra/terraform/` | cloud resources |

Rules:
- A layer only reads the output of the layers before it. `ingestion/` never imports `ml/`;
  `ml/` reads dbt tables only, never raw files.
- SQL transformations live in dbt, not in pandas.
- Features must use only information known **before kickoff** (no leakage). Every
  feature model has a test proving it.
- Feature code shared by training and prediction lives in `ml/features.py` (one source).
- Ingestion is idempotent: rerunning it stores nothing new and never duplicates rows.
  Raw files are dated snapshots, never overwritten (ADR 0003).

## Stack
Python 3.13, uv (deps), poethepoet (tasks), DuckDB locally (BigQuery later via a dbt
target), dbt-duckdb, scikit-learn/LightGBM, MLflow, FastAPI, Streamlit, Docker, Airflow,
Redpanda (Kafka API), Terraform, GitHub Actions. Tools enter the project when their
ROADMAP task does, not before.

## Commands (Windows, no `make`: tasks are in `pyproject.toml` under `[tool.poe.tasks]`)
- `uv sync` - install
- `uv run poe check` - lint + format check + tests (must pass before wrap-up)
- `uv run poe format` - auto-format
- `uv run poe test` - pytest only
- `uv run poe ingest` - save football-data.co.uk CSVs as dated snapshots in
  `data/raw/football_data/<season>/<league>/`, and the upcoming fixtures in
  `data/raw/football_data/fixtures/` (idempotent)
  Options: `--seasons 2526 --leagues E0 SP1`; env overrides `FOOTBALL_DATA_BASE_URL`,
  `FOOTBALL_DATA_FIXTURES_URL`, `FOOTBALL_DATA_RAW_DIR` (used by CI with a local fixture
  server).
- `uv run poe transform` - `dbt build` in `transform/`: builds the models in
  `data/warehouse.duckdb` and runs the dbt tests
- `uv run poe train` - compare the models on the validation seasons (ADR 0007). `--final`
  also opens the test season: only once the choices are made
- `uv run poe fit` - train the served model on every played match and save it in the MLflow
  registry in `data/mlflow/` (ADR 0009)
- `uv run poe api` - prediction API on http://localhost:8000/docs; needs `transform` and
  `fit`. It loads the new version by itself after a new `fit` (ADR 0012)
- `uv run poe dashboard` - Streamlit app: past matches from the warehouse (env override
  `WAREHOUSE_PATH`, used by the tests), upcoming ones from the API, which must be running
  (ADR 0010; env override `API_URL`)
- `docker compose up` - pipeline (ingest, transform, fit), then API, dashboard and MLflow on
  ports 8000, 8501 and 5000 (ADR 0011). It has its own data volume, not the local `data/`.
  After a code change, add `--build`.
  Taken port: `API_PORT`, `DASHBOARD_PORT`, `MLFLOW_PORT`, `AIRFLOW_PORT`
- `docker compose --profile airflow up` - the same plus Airflow on port 8080, which runs the DAGs
  `daily_ingest` and `weekly_retrain` (ADR 0012)
- `uv run poe load-bigquery` - copy the raw snapshots to the BigQuery dataset `raw` (ADR 0013).
  Needs `GCP_PROJECT` in `.env` and `gcloud auth application-default login`
- `uv run poe transform-prod` - the same `dbt build` on BigQuery, after `load-bigquery`. Run it
  after changing the SQL: CI only builds on DuckDB
- `terraform plan` / `terraform apply` in `infra/terraform/` - the Google Cloud resources
  (ADR 0014, setup in the README there). The user runs `apply` and creates every cloud object,
  after reading the plan. The jobs `refresh` and `retrain` run `infra/docker/cloud_pipeline.sh`
  on a schedule (ADR 0015): same times as the DAGs, change both.
  The public services `api` and `dashboard` read the bucket (ADR 0016).
  A push to `main` with green checks deploys the new image: GitHub Actions chooses the version,
  Terraform ignores it (ADR 0017)
- `uv run poe dbt-debug` - check the dbt project, profile and DuckDB connection
When a task adds a pipeline step (ingest, dbt build, train...), add a poe task for it and
list it here.

## Conventions
- Python: type hints, small functions, docstrings on public functions, `logging` not
  `print`, paths via `pathlib`. Ruff config in `pyproject.toml` (a hook runs it after
  every edit; fix what it reports).
- dbt: `stg_<source>__<entity>`, `int_<entity>`, `fct_` / `dim_`, `ml_` for ML sets. Each
  model has a `schema.yml` entry with description and tests (unique/not_null on keys).
- Tests in `tests/`, mirroring the layer folders. Network calls are mocked in tests.
- The dashboard shows the version of `pyproject.toml`. A task that visitors can notice raises it in
  its branch: `uv version --bump minor` for something new, `--bump patch` for a fix.
- Secrets only in `.env` (gitignored); `.env.example` lists the variable names.

## Data sources and legal
- Scope: European big 5 leagues, seasons 2021/22 to 2026/27, the current one still
  being played (ADR 0002).
- football-data.co.uk: the historical source (results, match stats, pre-match odds), one
  CSV per league and season, and one for the upcoming fixtures (ADR 0008); credit it in
  the README and dashboard.
- API-Football free tier (about 100 requests/day): live events only.
- FotMob is on hold (ADR 0006): do not use its data, and never commit any of it.
- StatsBomb Open Data was dropped: only 2015/16 is complete for the big 5 (ADR 0002).
- Club logos: trademarks of the clubs, in `serving/dashboard/logos/`, one PNG per official team
  name. A team without a file gets a dot. Remove a logo if its club asks.
- Do not scrape sites whose terms forbid it. Be polite: cache, retry with backoff, small
  delays.

## Writing style
README and docs are read by recruiters: plain English, short sentences, explain *why*.
Mention that the project is built with **Claude Code**.

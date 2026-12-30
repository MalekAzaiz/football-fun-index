# Football Fun Index

**How fun will this match be?** This project predicts how entertaining a football match will
be before kickoff, and measures how entertaining it actually was from its match statistics,
the way an engineer measures a signal. Scope: the European big 5 leagues, recent seasons.

> Status: early development, see [`docs/ROADMAP.md`](docs/ROADMAP.md) and
> [`docs/PROGRESS.md`](docs/PROGRESS.md).

## Idea
There is no "fun" column in any football dataset, so the target is engineered: a
**fun score** from 0 to 100, built from each match's statistics. It averages four
categories: **Action** (goals), **Thriller** (a close score), **Twists** (comebacks after
half-time) and **Openness** (both teams had shots on target). A model then learns to predict
that score from what is known before kickoff (team form, odds).

See the [most and least fun matches](docs/fun-score.md) and
[how the score was defined](docs/decisions/0004-fun-score-definition.md).

## Architecture
```mermaid
flowchart LR
    A[football-data.co.uk<br/>API-Football] --> B[Ingestion<br/>Python]
    B --> C[(Raw files)]
    C --> D[dbt<br/>staging / intermediate / marts]
    D --> E[fun_score label<br/>+ pre-match features]
    E --> F[Training<br/>scikit-learn + MLflow]
    F --> G[FastAPI + Streamlit]
    H[Live events<br/>Redpanda] --> I[Live fun-o-meter]
```
Orchestrated with Airflow, warehouse on DuckDB locally and BigQuery in the cloud,
infrastructure with Terraform, CI/CD with GitHub Actions. Design choices are recorded in
[`docs/decisions/`](docs/decisions/).

## Quickstart
With Docker, one command downloads the data, trains the model and starts everything:
```bash
docker compose up
```
The first run takes several minutes. Then open the dashboard on http://localhost:8501, the API on
http://localhost:8000/docs and the MLflow runs on http://localhost:5000. To refresh the
fixtures and the model, stop it with Ctrl+C and run it again. If a port is taken, set `API_PORT`,
`DASHBOARD_PORT` or `MLFLOW_PORT`.

Without Docker, step by step:
```bash
uv sync
uv run poe check       # lint + tests
uv run poe ingest      # download the raw CSV snapshots
uv run poe transform   # dbt build: models and tests in DuckDB
uv run poe train       # compare the models on past seasons
uv run poe fit         # train the model to serve on every played match
uv run poe api         # predictions for the next matches, on http://localhost:8000/docs
uv run poe dashboard   # past matches and upcoming ones, or double-click dashboard.bat
```
Keep the API running in its own terminal: the dashboard asks it for the upcoming matches.

## How this project is built
Developed with **Claude Code** as a pair programmer, under an explicit workflow: a
roadmap of small tasks with acceptance criteria, a plan approved before any code, automatic
linting after every edit, tests and CI on every change, and a progress log and
architecture decision records kept in the repo.

## Data
Match results, statistics and odds: [football-data.co.uk](https://www.football-data.co.uk).
Why this source and not StatsBomb Open Data: see
[ADR 0002](docs/decisions/0002-data-source-football-data.md).

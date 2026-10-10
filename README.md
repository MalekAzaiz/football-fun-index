# Football Fun Index

**How fun will this match be?** This project predicts how entertaining a football match will
be before kickoff, and measures how entertaining it actually was from its event data, the
way an engineer measures a signal.

> Status: early development, see [`docs/ROADMAP.md`](docs/ROADMAP.md) and
> [`docs/PROGRESS.md`](docs/PROGRESS.md).

## Idea
There is no "fun" column in any football dataset, so the target is engineered: a
**fun score** built from each match's event stream (expected goals, how balanced the
match was, lead changes, late goals, the momentum curve's swings). A model then learns to
predict that score from what is known before kickoff (team form, odds).

## Architecture
```mermaid
flowchart LR
    A[StatsBomb Open Data<br/>football-data.co.uk<br/>API-Football] --> B[Ingestion<br/>Python]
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
```bash
uv sync
uv run poe check   # lint + tests
```

## How this project is built
Developed with **Claude Code** as a pair programmer, under an explicit workflow: a
roadmap of small tasks with acceptance criteria, a plan approved before any code, automatic
linting after every edit, tests and CI on every change, and a progress log and
architecture decision records kept in the repo.

## Data
Event data: [StatsBomb Open Data](https://github.com/statsbomb/open-data), used under the
StatsBomb public data user agreement.

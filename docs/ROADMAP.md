# Roadmap

How to use: `/next-task` picks the first unchecked task. A task is ticked only when its
**Done when** is verified. Phases 1-4 are the MVP: **publish after Phase 4**, everything
after is an add-on, and stopping there is fine.

Task IDs are stable (branches are named `task/<id>-<slug>`). To change the plan, edit this
file in its own commit.

---

## Phase 1 - Historical data, local (DuckDB)
Goal: one full season of match events queryable in SQL.

- [ ] **T1.1 StatsBomb ingestion.** `ingestion/statsbomb.py` downloads `competitions.json`,
  the matches of one full league season (pick it from `competitions.json`, e.g. Premier
  League 2015/16) and the events of every match into `data/raw/statsbomb/`. Idempotent
  (skips files already present), retries with backoff, small delay between calls.
  Poe task `ingest`.
  *Done when:* `uv run poe ingest` downloads every match of the season; a second run
  downloads nothing; unit tests (network mocked) cover the skip and retry logic.
- [ ] **T1.2 dbt project on DuckDB.** Add `dbt-duckdb`, create the dbt project in
  `transform/` with a profile writing `data/warehouse.duckdb`, declare the raw JSON files
  as sources. Poe task `transform`. ADR for the profile/target setup.
  *Done when:* `dbt debug` passes and a source can be queried.
- [ ] **T1.3 Staging models.** `stg_statsbomb__matches`, `stg_statsbomb__events` (at least
  shots with xG, goals, cards, substitutions; minute, team, player), with `schema.yml`
  descriptions and key tests.
  *Done when:* `uv run poe transform` (dbt build) is green and match count equals the
  number of files ingested.
- [ ] **T1.4 dbt in CI.** CI runs ingestion on a small fixture and `dbt build`.
  *Done when:* a push shows a green CI run including dbt.

## Phase 2 - The label: how fun *was* a match?
Goal: a `fun_score` per past match that a football fan agrees with.

- [ ] **T2.1 Match timeline.** `int_match_timeline`: per team and minute, cumulative xG,
  score, and a momentum signal (rolling xG difference).
  *Done when:* plotting one known match gives a curve that matches what happened.
- [ ] **T2.2 Define the fun score.** ADR `0002-fun-score-definition.md`: components (total
  xG, xG balance, lead changes, late goals, comebacks, momentum variance and
  zero-crossings...), normalisation, weights, and why.
  *Done when:* the user approves the ADR.
- [ ] **T2.3 `fct_match_fun_score`.** Implement the ADR in dbt, with tests (range,
  not_null, one row per match). Notebook listing top/bottom 10 matches.
  *Done when:* the user, as a fan, finds the top/bottom 10 believable.
- [ ] **T2.4 Label for recent seasons.** StatsBomb open data is historical only. ADR
  `0003`: how to compute the label (or a proxy) for matches outside StatsBomb, e.g. from
  football-data.co.uk stats, and how well the proxy agrees with the full score.
  *Done when:* the user approves the ADR.

## Phase 3 - Features and training
Goal: a model that predicts the fun score before kickoff and beats a naive baseline.

- [ ] **T3.1 football-data.co.uk ingestion.** Results and pre-match odds for the same
  season(s); team-name mapping to StatsBomb in a dbt seed.
  *Done when:* every StatsBomb match joins to exactly one odds row (dbt test).
- [ ] **T3.2 Team form features.** `int_team_form`: rolling stats per team computed only
  from matches **before** each kickoff.
  *Done when:* a dbt test proves no feature uses a match on or after its kickoff date.
- [ ] **T3.3 `ml_training_set`.** One row per match: pre-match features + `fun_score`.
  *Done when:* dbt build green, no nulls in the label.
- [ ] **T3.4 Baseline and model.** `ml/train.py`: time-based split (train on earlier
  matches, test on later ones), baseline = mean fun score, then a gradient-boosting
  model; runs logged to local MLflow. Poe task `train`.
  *Done when:* test-set metric (MAE) beats the baseline, logged in MLflow, ADR on the
  evaluation choice. Modest gain is fine; do not tune endlessly.

## Phase 4 - Serving and packaging (end of MVP)
- [ ] **T4.1 Upcoming fixtures.** Ingest next fixtures + odds (API-Football free tier or
  football-data.co.uk fixtures file) and build their features with `ml/features.py`.
- [ ] **T4.2 FastAPI.** `GET /predict/{match_id}`, `GET /upcoming` (ranked by predicted
  fun), pydantic schemas, tests with TestClient.
- [ ] **T4.3 Streamlit dashboard.** Upcoming matches ranked + past matches' fun curves.
  StatsBomb attribution visible.
- [ ] **T4.4 Docker.** Dockerfile(s) + `docker-compose.yml` (API, dashboard, MLflow).
  *Done when:* `docker compose up` on a clean clone shows predictions.
- [ ] **T4.5 README for recruiters.** Architecture diagram, how fun is defined, results
  vs baseline, screenshots/GIF, "built with Claude Code". Then publish the repo.

## Phase 5 - Orchestration and cloud
- [ ] **T5.1 Airflow.** DAGs `daily_ingest` and `weekly_retrain` (docker-compose).
- [ ] **T5.2 BigQuery target.** dbt `prod` target on BigQuery (free tier); ADR.
- [ ] **T5.3 Terraform.** GCS bucket, BigQuery datasets, service account.
- [ ] **T5.4 CD.** GitHub Actions deploys on merge to `main`.

## Phase 6 - Live fun-o-meter
- [ ] **T6.1 Redpanda + replay producer.** Replays a historical StatsBomb match as a live
  event stream (free, repeatable demo).
- [ ] **T6.2 Consumer.** Computes the fun score incrementally, minute by minute.
- [ ] **T6.3 Live view.** Dashboard page with the live curve. Record a 60 s demo GIF.

---

## Backlog (ideas, not planned)
- Spark/Databricks notebook reprocessing all StatsBomb seasons.
- External validation of the label (odds closeness, post-match discussion volume).

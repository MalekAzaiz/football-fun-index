# Roadmap

How to use: `/next-task` picks the first unchecked task. A task is ticked only when its
**Done when** is verified. Phases 1-4 are the MVP: **publish after Phase 4**, everything
after is an add-on, and stopping there is fine.

Task IDs are stable (branches are named `task/<id>-<slug>`). To change the plan, edit this
file in its own commit.

Scope: the European big 5 leagues (Premier League, La Liga, Bundesliga, Serie A, Ligue 1),
seasons 2021/22 to 2026/27. Data sources: football-data.co.uk (results, odds; ADR 0002) and
FotMob (match detail from 2023/24; ADR 0006).

---

## Phase 1 - Historical data, local (DuckDB)
Goal: five complete seasons plus the current one of big-5 match results, stats and odds queryable in SQL.

- [x] **T1.1 football-data.co.uk ingestion.** `ingestion/football_data.py` downloads one
  CSV per league and season (5 leagues x 5 seasons = 25 files) into
  `data/raw/football_data/<season>/<league>.csv`. Idempotent (skips files already
  present), retries with backoff, small delay between calls. Poe task `ingest`.
  *Done when:* `uv run poe ingest` downloads all 25 files; a second run downloads nothing;
  unit tests (network mocked) cover the skip and retry logic.
- [x] **T1.1b Dated raw snapshots.** Raw files are never overwritten: each download is
  saved as `data/raw/football_data/<season>/<league>/<UTC timestamp>.csv`, only when its
  content differs from the latest snapshot. Closed seasons are skipped once a snapshot
  exists; seasons in `OPEN_SEASONS` are re-downloaded and compared. ADR 0003.
  *Done when:* `uv run poe ingest` saves 25 snapshots; a second run saves nothing; unit
  tests (network mocked) cover changed content, identical content and closed seasons.
- [x] **T1.1c Current season.** Add 2026/27 to `SEASONS` and `OPEN_SEASONS`, so recent
  matches are in the history (needed for form features before T4.1). Scope updated in
  ADR 0002 and CLAUDE.md.
  *Done when:* `uv run poe ingest` saves 5 snapshots for 2026/27; a second run saves
  nothing and reports them unchanged; `uv run poe check` is green.
- [x] **T1.2 dbt project on DuckDB.** Add `dbt-duckdb`, create the dbt project in
  `transform/` with a profile writing `data/warehouse.duckdb`, declare the raw CSV files
  as sources. Poe task `transform`. ADR for the profile/target setup.
  *Done when:* `dbt debug` passes and a source can be queried.
- [x] **T1.3 Staging model.** `stg_football_data__matches`: one row per match with league,
  season, date, teams, full-time and half-time score, shots, shots on target, corners,
  fouls, cards, and pre-match odds (1X2 and over/under 2.5), clean names and types, with
  `schema.yml` descriptions and key tests.
  *Done when:* `uv run poe transform` (dbt build) is green and the row count per file
  equals the CSV row count.
- [x] **T1.4 dbt in CI.** CI runs ingestion on a small fixture and `dbt build`.
  *Done when:* a push shows a green CI run including dbt.
- [ ] **T1.5 FotMob ingestion.** `ingestion/fotmob.py`: import the lab's stored JSON once,
  then download only new finished matches (ADR 0006). Poe task `ingest-fotmob`. Update the
  README's idea, diagram and data section for the second source.
  *Done when:* the 5,553 lab matches are in `data/raw/fotmob/`; matches finished since are
  downloaded; a second run stores nothing; unit tests (network mocked) cover it.
- [ ] **T1.6 FotMob staging.** `stg_fotmob__matches`, `stg_fotmob__goals`,
  `stg_fotmob__shots`, `stg_fotmob__team_stats`, `stg_fotmob__momentum`. CI runs them on
  small invented files.
  *Done when:* dbt build is green locally and in CI; goals add up to the final score for
  each side of every match, exceptions listed.
- [ ] **T3.1 Team mapping** (moved here from Phase 3, ID kept). dbt seed giving one
  canonical name per club across seasons and sources, keyed on the FotMob team ID for
  FotMob. Also needed for upcoming fixtures.
  *Done when:* a dbt test proves every team in staging maps to exactly one canonical team,
  and every FotMob match up to the league's latest CSV date joins to exactly one
  football-data.co.uk match with the same score.

## Phase 2 - The label: how fun *was* a match?
Goal: a `fun_score` per past match that a football fan agrees with.

- [ ] **T2.1 Match facts.** `int_match_facts`: per match, derived facts used by the label,
  e.g. total goals, goal margin, lead changes, comebacks, late goals, total xG, the weaker
  side's xG and shots on target, big chances, momentum switches, red cards, upset vs
  pre-match odds.
  *Done when:* spot-checking 5 known matches gives the facts a fan would expect.
- [ ] **T2.2 Define the fun score.** ADR `0004-fun-score-definition.md`: components,
  normalisation, weights, and why; known blind spots.
  *Done when:* the user approves the ADR.
- [ ] **T2.3 `fct_match_fun_score`.** Implement the ADR in dbt, with tests (range,
  not_null, one row per match). Notebook listing top/bottom 10 matches.
  *Done when:* the user, as a fan, finds the top/bottom 10 believable.

## Phase 3 - Features and training
Goal: a model that predicts the fun score before kickoff and beats a naive baseline.

- [ ] **T3.2 Team form features.** `int_team_form`: rolling stats per team computed only
  from matches **before** each kickoff.
  *Done when:* a dbt test proves no feature uses a match on or after its kickoff date.
- [ ] **T3.3 `ml_training_set`.** One row per scored match: pre-match features (form,
  pre-match odds) + `fun_score`.
  *Done when:* dbt build green, no nulls in the label.
- [ ] **T3.4 Baseline and model.** `ml/train.py`: time-based split (train on earlier
  seasons, test on the latest one), baseline = mean fun score, then a gradient-boosting
  model; runs logged to local MLflow. Poe task `train`.
  *Done when:* test-set metric (MAE) beats the baseline, logged in MLflow, ADR on the
  evaluation choice. Modest gain is fine; do not tune endlessly.

## Phase 4 - Serving and packaging (end of MVP)
- [ ] **T4.1 Upcoming fixtures.** Ingest next fixtures + odds (football-data.co.uk
  fixtures file, or API-Football free tier) and build their features with
  `ml/features.py`.
- [ ] **T4.2 FastAPI.** `GET /predict/{match_id}`, `GET /upcoming` (ranked by predicted
  fun), pydantic schemas, tests with TestClient.
- [ ] **T4.3 Streamlit dashboard.** Upcoming matches ranked + past matches' fun scores
  and their components. football-data.co.uk and FotMob credited.
- [ ] **T4.4 Docker.** Dockerfile(s) + `docker-compose.yml` (API, dashboard, MLflow).
  Decide first what a clean clone shows, since raw FotMob data is not shared (ADR 0006).
  *Done when:* `docker compose up` on a clean clone shows predictions.
- [ ] **T4.5 README for recruiters.** Architecture diagram, how fun is defined, results
  vs baseline, screenshots/GIF, "built with Claude Code". Then publish the repo, once
  FotMob's written reply is in `docs/` and covers public use (ADR 0006).

## Phase 5 - Orchestration and cloud
- [ ] **T5.1 Airflow.** DAGs `daily_ingest` and `weekly_retrain` (docker-compose).
- [ ] **T5.2 BigQuery target.** dbt `prod` target on BigQuery (free tier); ADR.
- [ ] **T5.3 Terraform.** GCS bucket, BigQuery datasets, service account.
- [ ] **T5.4 CD.** GitHub Actions deploys on merge to `main`.

## Phase 6 - Live fun-o-meter
Needs minute-by-minute events, which football-data.co.uk does not have. The source is
chosen in T6.1.
- [ ] **T6.1 Live event source.** ADR: where minute-level events come from (e.g.
  API-Football live endpoint within the free quota, or replaying a recorded match), then
  a Redpanda producer streaming them.
- [ ] **T6.2 Consumer.** Computes the fun score incrementally, minute by minute.
- [ ] **T6.3 Live view.** Dashboard page with the live curve. Record a 60 s demo GIF.

---

## Backlog (ideas, not planned)
- External validation of the label (post-match discussion volume, ratings).

# Roadmap

How to use: `/next-task` picks the first unchecked task. A task is ticked only when its
**Done when** is verified. Phases 1-4 are the MVP: **publish after Phase 4**, everything
after is an add-on, and stopping there is fine.

Task IDs are stable (branches are named `task/<id>-<slug>`). To change the plan, edit this
file in its own commit.

Scope: the European big 5 leagues (Premier League, La Liga, Bundesliga, Serie A, Ligue 1),
seasons 2021/22 to 2026/27. Data source: football-data.co.uk (see ADR 0002).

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

## Phase 2 - The label: how fun *was* a match?
Goal: a `fun_score` per past match that a football fan agrees with.

- [x] **T2.1 Match facts.** `int_match_facts`: per match, derived facts used by the label,
  e.g. total goals, goal margin, both teams scored, half-time to full-time swing
  (comeback, lead change), total shots and shots on target, red cards, upset vs
  pre-match odds.
  *Done when:* spot-checking 5 known matches gives the facts a fan would expect.
- [x] **T2.2 Define the fun score.** ADR `0004-fun-score-definition.md`: components,
  normalisation, weights, and why; known blind spots of a score built from match totals
  (no minute of goals).
  *Done when:* the user approves the ADR.
- [x] **T2.3 `fct_match_fun_score`.** Implement the ADR in dbt, with tests (range,
  not_null, one row per match). Docs page listing the top/bottom 10 matches.
  *Done when:* the user, as a fan, finds the top/bottom 10 believable.

## Phase 3 - Features and training
Goal: a model that predicts the fun score before kickoff and beats a naive baseline.

- [x] **T3.1 Team-name mapping.** dbt seed giving one canonical name per team, so the same
  club is one team across seasons and across sources (needed for upcoming fixtures).
  *Done when:* a dbt test proves every team in staging maps to exactly one canonical team.
- [x] **T3.2 Team form features.** `int_team_form`: rolling stats per team computed only
  from matches **before** each kickoff.
  *Done when:* a dbt test proves no feature uses a match on or after its kickoff date.
- [x] **T3.3 `ml_training_set`.** One row per match: pre-match features (form, pre-match
  odds) + `fun_score`.
  *Done when:* dbt build green, no nulls in the label.
- [x] **T3.4 Baseline and model.** `ml/train.py`: time-based split (train on earlier
  seasons, test on the latest one), baseline = mean fun score, then a gradient-boosting
  model; runs logged to local MLflow. Poe task `train`.
  *Done when:* test-set metric (MAE) beats the baseline, logged in MLflow, ADR on the
  evaluation choice. Modest gain is fine; do not tune endlessly.

## Phase 4 - Serving and packaging (end of MVP)
- [x] **T4.1 Upcoming fixtures.** Ingest next fixtures + odds (football-data.co.uk
  fixtures file, or API-Football free tier) and build their features with
  `ml/features.py`.
  *Done when:* `uv run poe ingest` then `uv run poe transform` give one row per upcoming
  big 5 match, `make_features()` accepts them, and a dbt test proves that form uses only
  matches played before the fixture.
- [x] **T4.2 FastAPI.** `GET /predict/{match_id}`, `GET /upcoming` (ranked by predicted
  fun), pydantic schemas, tests with TestClient.
  *Done when:* with `uv run poe api` running, `/upcoming` lists the real upcoming matches
  ranked by predicted fun, without those that have kicked off, and `/predict/{match_id}`
  returns one match, or a 404 if the id is unknown.
- [x] **T4.3 Streamlit dashboard, past matches.** Most fun matches ranked, find a match, its
  score per category and why. football-data.co.uk credited. Built before Phase 3, because
  it only needs the fun score.
  *Done when:* the user finds Tottenham 3-4 Chelsea (2024/25) and Levante 2-4 Barcelona
  (2026/27), agrees with their explanations, and can list the most fun matches of a chosen
  league and season.
- [x] **T4.4 Docker.** Dockerfile(s) + `docker-compose.yml` (API, dashboard, MLflow).
  *Done when:* `docker compose up` on a clean clone shows predictions.
- [x] **T4.5 README for recruiters.** Architecture diagram, how fun is defined, results
  vs baseline, screenshots/GIF, "built with Claude Code". Then publish the repo.
  *Done when:* on GitHub, the README shows the diagram, the images and the results correctly,
  its links and commands work, the user approves it, and the repo is public with a green CI.
- [x] **T4.6 Upcoming matches in the dashboard.** A page ranking the next fixtures by
  predicted fun. Needs T4.1 and T4.2; do it before T4.4.
  *Done when:* with the API running, the page ranks the real upcoming matches, without those
  that have kicked off. Clicking a match, upcoming or past, shows the form of both teams and
  the odds. With the API off, the page says what to run and the past matches still work.

## Phase 5 - Orchestration and cloud
- [x] **T5.1 Airflow.** DAGs `daily_ingest` and `weekly_retrain` (docker-compose).
  *Done when:* `docker compose --profile airflow up` starts Airflow with both DAGs on a
  schedule and no import errors. A run of each one succeeds, and the running API then serves
  the new model without a restart.
- [x] **T5.2 BigQuery target.** dbt `prod` target on BigQuery (free tier); ADR.
  *Done when:* the same dbt project builds on BigQuery with every test green, and the fun
  scores and features match the DuckDB ones. The local DuckDB build still works.
- [x] **T5.3 Terraform.** GCS bucket, BigQuery datasets, service account.
  *Done when:* `terraform apply` creates the bucket and the service account and takes over the
  two existing datasets without losing a table. A second `terraform plan` shows no change. The
  BigQuery load and dbt build pass when run as the service account.
- [x] **T5.4 CD.** GitHub Actions deploys on merge to `main`. Needs T5.5b.
  *Done when:* a push to `main` with green checks puts the new version online without any manual
  step, with no key stored in GitHub. A push with a failing check deploys nothing.
- [x] **T5.5a Cloud pipeline.** Scheduled runs on Google Cloud, data in the bucket; ADR with the
  monthly cost. Set a budget alert first.
  *Done when:* a run started by the schedule updates the data in the bucket without the user's
  PC, and a failed run leaves the data as it was.
- [x] **T5.5b Public link.** API and dashboard on Cloud Run (GCP), monthly cost in the ADR. Do it
  before T5.4.
  *Done when:* a public link shows the dashboard with the upcoming matches, refreshed without
  the user's PC.
- [x] **T5.6 Filters for upcoming matches.** By league, day and team.
  *Done when:* the public page filters the upcoming matches by league, day and team, alone or
  together.
- [x] **T5.7 Version and dates on the dashboard.** The version of the code, the last data run and
  the training date of the model.
  *Done when:* the public page shows the version with a link to the code online, the time of the
  last data run and the training date of the model, and each one matches the real value.
- [x] **T5.8 Most fun teams.** A page that ranks the teams from calm to fun over the chosen
  seasons, and explains each one: its trend, its categories and its matches.
  *Done when:* on the public page, a visitor can find any team by name, see its place, and open
  the stats of its matches. The figures match a separate SQL query.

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
- Minute-level events (goal minutes, xG per shot) for past matches, to add late goals and
  momentum to the label. Candidate: FotMob, **on hold** since 2026-12-27 because its
  endpoint blocks scripts (ADR 0006). Resume only with an access method approved by FotMob,
  and with its written reply stored in `docs/`.
- Goal minutes from API-Football (free plan, 100 requests/day), to add late goals and lead
  changes to the label. To check first: seasons covered, matches per request, terms.
- Blind labelling page in the dashboard: show a match without its score, ask how fun it was,
  then show the score. It would give new labels to test the fun score fairly.
- Show the weight of each feature in a prediction (the model is linear, so it can be computed).
- External validation of the label (post-match discussion volume, ratings).
- dbt target on Databricks Free Edition, to show the same project on a third platform. Not for
  hosting: its apps stop after 24 hours, and its internet access is limited.
- An email when a scheduled run fails on Google Cloud. Today, only the date on the dashboard shows
  it.

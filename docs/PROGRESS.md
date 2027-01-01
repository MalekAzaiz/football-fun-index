# Progress log

Newest entry on top. One entry per session, written by `/wrap-up`.

Template:
```
## YYYY-MM-DD - <task id> <title>
- Done: ...
- Verified: <commands run and their result>
- Next: ...
- Issues / open questions: ...
```

---

## 2027-01-01 - T5.6, T5.7 and T5.8 Filters, version and teams page
- Done: the upcoming matches have filters by league, day and team (T5.6). The dashboard shows its
  version, the last data run and the training date of the model, and the API has a new address,
  `/model` (T5.7). The new page "Most fun teams" ranks the teams from calm to fun and explains each
  one, with the club logos (T5.8, ADR 0018). New tables: `fct_last_data_run` and
  `fct_team_fun_trend`. Version 1.1.0.
- Verified: on the public page, in a real browser: the filters alone and together, a team found by
  name, its place, and the stats of its matches. The version links to the commit online, the data
  date is the start of the run, and the training date is the one in the model registry. The figures
  of Crystal Palace match a separate SQL query. The new teams table passes its tests on BigQuery.
  Lint, format check and 161 tests green.
- Next: Phase 5 is complete again. T6.1 is next, and optional.
- Issues / open questions: one click on a match did nothing during the checks, and it did not happen
  again in seven more tries. `retrain` runs on Google Cloud for the first time on Tuesday 5 January.
  Nobody is warned if a scheduled run fails (in the Backlog).

## 2027-01-01 - T5.4 CD
- Done: each push to `main` with green checks deploys the new version (ADR 0017). GitHub Actions
  signs in to Google without a key, as the account `deployer`, which has few rights. GitHub chooses
  the version that runs, and Terraform ignores it. The user created the cloud objects and the three
  GitHub settings.
- Verified: the push of `08a6c06` deployed by itself in about 5 minutes, checks included. Both
  services and both jobs run that commit, the public page shows the upcoming matches, and
  `terraform plan` -> "No changes". In pull request #1, closed without merging, a broken test
  stopped the deployment, and Google refused a run that was not on `main`. Lint, format check and
  127 tests green.
- Next: Phase 5 is complete. T6.1 is next, and optional.
- Issues / open questions: `retrain` has not run on Google Cloud yet, the first time is Tuesday 5
  January. Going back to the previous version is done by hand and has not been tried.

## 2027-01-01 - T5.5b Public link
- Done: the dashboard and the API are public, on Cloud Run (ADR 0016). They read the bucket with an
  account that can only read, and stop when nobody uses them. Visitors see plain messages; the
  commands to run are in the logs. Links in the README. The user created the cloud objects.
- Verified: the run scheduled on 1 January at 06:00 UK passed (dbt PASS=156) and brought the
  fixtures of the weekend. The public page then showed the 39 upcoming matches of the source,
  without a restart. First visit after a stop: about 12 seconds. `terraform plan` -> "No
  changes". Lint, format check and 127 tests green.
- Next: T5.4 CD.
- Issues / open questions: the first `apply` billed the quiet minutes after each visit too: fixed
  with `cpu_idle = true`. `retrain` has not run on Google Cloud yet, the first time is Tuesday 5
  January.

## 2026-12-31 - T5.5a Cloud pipeline
- Done: the pipeline runs on Google Cloud (ADR 0015). Cloud Scheduler starts two Cloud Run jobs,
  `refresh` and `retrain`, at the times of the Airflow DAGs. They run the same Docker image and
  keep the data in the bucket. T5.5 was split in two: the public link is T5.5b. New services:
  Cloud Run, Cloud Scheduler, Artifact Registry. The user created all the cloud objects.
- Verified: one run started by hand, then one started by the schedule at 18:00 UK, both passed
  (dbt PASS=156, about 2 minutes). The bucket has 9,671 scored matches, up to 30 December.
  `terraform plan` -> "No changes". On the PC, with a folder as the bucket: a failed download
  changes no file, and a retrain adds a model version. Lint, format check and 127 tests green.
- Next: T5.5b Public link.
- Issues / open questions: `retrain` has not run on Google Cloud yet, the first time is Tuesday 5
  January 2027. There are no upcoming matches today: the fixtures file of the source stops at
  30 December.

## 2026-12-31 - T5.3 Terraform
- Done: the Google Cloud resources are described in `infra/terraform/` (ADR 0014): a private
  bucket, the two BigQuery datasets, and a service account with few rights and no key. The
  datasets already existed and were imported. The state is in its own private bucket. CI checks
  the files without access to Google. New tool: Terraform 1.17.3.
- Verified: `terraform apply` by the user, then `terraform plan` -> "No changes". Same row counts
  in BigQuery as before. Acting as the service account, the load and `dbt build --target prod`
  pass (PASS=156), and creating a dataset or a bucket and reading the state are refused. Lint,
  format check and 127 tests green.
- Next: T5.5 Cloud hosting, before T5.4.
- Issues / open questions: the first `apply` stopped halfway, because a Google service was not
  ready: the setup guide now switches it on first. The data bucket is empty until T5.5. The new
  CI job runs for the first time after the push.

## 2026-12-31 - T5.2 BigQuery target
- Done: the same dbt project builds on DuckDB (default) and on BigQuery (target `prod`), with
  small macros for the differences (ADR 0013). `poe load-bigquery` copies the raw snapshots,
  `poe transform-prod` builds the tables. New dependency: `dbt-bigquery`, in an optional group.
- Verified: on BigQuery, `dbt build --target prod` -> PASS=156. Nine tables compared match by
  match with DuckDB: same rows, same text and dates, largest gap 0.00000000000003. On DuckDB,
  PASS=156 and all 13 tables identical to before the change. A second load adds no row. Lint,
  format check and 127 tests green.
- Next: T5.3 Terraform.
- Issues / open questions: BigQuery is not refreshed on a schedule until T5.5. CI builds on
  DuckDB only. Billing is on for the Google Cloud project: usage is far below the free limits,
  but a budget alert is needed before T5.3.

## 2026-12-31 - T5.1 Airflow
- Done: two DAGs in an optional Airflow container (ADR 0012), started with
  `docker compose --profile airflow up`. `daily_ingest` refreshes the data twice a day, to follow
  the source. `weekly_retrain` refreshes it too, then trains the model. The API now loads
  a new model version by itself, without a restart. CI checks that Airflow loads both DAGs. New
  tool: Airflow 3.4.1, in Docker only. The roadmap gets T5.5 Cloud hosting on GCP.
- Verified: in a separate Docker project with empty volumes, both DAGs succeeded, on their
  schedule and by hand. With a test model served on purpose, the running API went back to the
  real predictions after `weekly_retrain`. The computer slept during a run: the failed steps
  succeeded on retry, and the missed run was caught up. Lint, format check and 123 tests green.
- Next: T5.2 BigQuery target.
- Issues / open questions: the schedule needs a computer that is on, until T5.5. The API answers
  "try again" for about 30 seconds during a dbt build. A new model is served without being
  compared with the previous one. The new CI check runs for the first time after the push.
- Fixed after the merge: Docker (5.6 GB) ran out of memory with two copies of the stack. MLflow
  and Airflow started background workers that are not used. Without them, MLflow takes 0.4 GB
  instead of 1.8, and the whole stack about 1.7 GB. Both DAGs pass, and every page answers.

## 2026-12-31 - T4.5 README for recruiters
- Done: a new README with the pitch, the skills shown, how fun is defined, the results against
  the baseline, a diagram of what exists today, and two screenshots. What is not built yet moved
  to "Next steps". The code is now under the MIT license. T4.5 has a *Done when*.
- Verified: in a fresh clone, the Quickstart commands from `uv sync` to `uv run poe fit` pass
  (122 tests, dbt PASS=156, 9,661 matches). The links to project files work. The user checked the
  page on GitHub. No secret or full data file was found in the history of the branches. The
  repo is public: without logging in, the page, the images and the CI badge (passing) load.
- Next: Phase 4, the MVP, is complete. T5.1 Airflow.
- Issues / open questions: the project moved to a new GitHub repo before publishing, so pull
  request #1 and the older CI runs are not there. The screenshots show the matches of
  30 December, taken with the API clock set before kickoff.

## 2026-12-30 - T4.4 Docker
- Done: `docker compose up` downloads the data, builds the tables, trains the model, then starts
  the API, the dashboard and MLflow (ADR 0011). One image and one data volume for all of them,
  separate from the local `data/`. The ports can be changed. A new CI job builds the image and
  checks its imports. No new Python dependency.
- Verified: on a clean clone with an empty volume, `docker compose up` -> dbt PASS=156, model
  trained on 9,661 matches, and the dashboard shows the 7 matches of the evening in a real
  browser. A second run downloads nothing twice. Without a connection, a refresh continues with
  the data already there, and a first run stops with a clear message. Lint, format check and
  122 tests green.
- Next: T4.5 README for recruiters.
- Issues / open questions: the new CI job runs for the first time after the push. The image is
  about 2 GB. A running API keeps its model until it restarts. The refresh is still manual,
  until Airflow (T5.1).

## 2026-12-30 - T4.6 Upcoming matches in the dashboard
- Done: an "Upcoming matches" page ranks the next matches by predicted fun, asked from the API
  (ADR 0010). Every match, past or upcoming, now shows what was known before kickoff: the
  averages of both teams, how they rank among all teams (percentiles), and the chances from
  the odds. The numbers come from the new table `fct_match_preview`. No new dependency.
- Verified: in a real browser, with the API on, the page ranks the 7 matches of the evening
  and a click shows the form and the odds, also for a past match. With the API off, the page
  says what to run and the past matches still work. `uv run poe transform` -> PASS=156, also
  on the CI fixture in a separate copy. Lint, format check and 122 tests green. The averages
  and odds shown are exactly the features of the model.
- Next: T4.4 Docker.
- Issues / open questions: the API needs its own terminal; `dashboard.bat` starts only the
  dashboard. In Docker, set `API_URL` to the API service. The registry still stores local file
  paths (ADR 0009).

## 2026-12-30 - T4.2 FastAPI
- Done: the prediction API in `serving/api/`, with `GET /upcoming` (ranked by predicted fun,
  without the matches that have kicked off) and `GET /predict/{match_id}`. It reads the new
  table `fct_upcoming_matches` for the names and kickoff times. `uv run poe fit` trains the
  linear model on every played match and saves it in the MLflow registry; `uv run poe api`
  serves it. ADR 0009 explains the choice of model. New dependencies: `fastapi`, `uvicorn`,
  and `httpx` for the tests.
- Verified: with `uv run poe api` running, `/upcoming` ranks the 7 matches of the evening,
  `/predict` returns one of them, and an unknown id gets a 404. `uv run poe transform` ->
  PASS=148, `uv run poe fit` -> 9,661 matches. Lint, format check and 97 tests green. The dbt
  build also passes on the CI fixture in a separate copy.
- Next: T4.6 upcoming matches in the dashboard, before T4.4 Docker.
- Issues / open questions: predictions stay close to the average, so the ranking is only a
  light hint. The API must be restarted after a new `fit`. The registry stores local file
  paths, to solve in T4.4. The test client warns that `httpx` is deprecated in favour of
  `httpx2`: to switch later.

## 2026-12-30 - T4.1 Upcoming fixtures
- Done: `poe ingest` also saves the fixtures file of football-data.co.uk (ADR 0008).
  `stg_football_data__fixtures` and `int_upcoming_matches` keep the big 5 matches still to be
  played, with the id they will have once played. `int_team_form` covers them too. The
  features moved to `int_pre_match_features`, read by both `ml_training_set` and the new
  `ml_upcoming_matches`, so training and prediction cannot differ. `load_upcoming()` in
  `ml/data.py`. CI covers the whole path with a small invented fixtures file.
- Verified: `uv run poe ingest` then `uv run poe transform` -> PASS=140, 10 upcoming matches,
  accepted by `make_features()` without gaps. Before the new results came in, all 9,651
  training rows were unchanged. Lint, format check and 90 tests green. The CI ingest and dbt
  build pass in a separate copy. An extra column added on purpose makes the column test fail.
- Next: T4.2 FastAPI.
- Issues / open questions: T4.2 must choose the model to serve (ADR 0007), save it, and hide
  matches that have kicked off: on 30 December, the three matches of the 29th were still
  listed, waiting for their results. The file covers only the next few days.

## 2026-12-29 - T3.4 Baseline and model
- Done: the `ml/` layer: features, season splits, models, evaluation, and `ml/train.py` with
  the poe task `train`. Models are compared on three validation seasons; `--final` opens the
  test season 2025/26. Runs are logged to a local MLflow in `data/mlflow/`. New dependencies:
  `scikit-learn`, `mlflow`. ADR 0007, written before the test, sets the rules.
- Verified: `uv run poe train --final`, run once -> on 2025/26 the chosen boosting has an MAE
  of 24.33, the baseline 24.37; both runs are in MLflow. Lint, format check and 86 tests
  green.
- Next: Phase 4, T4.1 upcoming fixtures.
- Issues / open questions: the gain is tiny (0.04 point, 95% interval -0.17 to 0.25), so it
  could be luck. The linear model did better than boosting in four of five seasons: choose
  the model to serve in Phase 4 (ADR 0007). No model is saved for predictions yet. Do not
  tune again on 2025/26.

## 2026-12-29 - T3.3 `ml_training_set`
- Done: `ml_training_set`, one row per match with a fun score: pre-match odds as
  probabilities (bookmaker margin removed), form of both teams, and the label `fun_score`.
  Missing odds or form stay null, for the model to handle. Four tests: form stops before the
  match, only approved columns are allowed, no scored match is lost, probabilities are valid.
  Also removed the co-author lines from every commit message: commit ids changed, file
  contents did not.
- Verified: `uv run poe transform` -> PASS=112, `uv run poe check` green (59 tests). 9,651
  rows, one per match, no null in the label.
- Next: T3.4 baseline and model.
- Issues / open questions: 1 match has no odds, 117 have at least one team without form. Fun
  scores are ranked against 2021/22 to 2025/26 (ADR 0004), so the past scores of an early
  match use a scale that includes later seasons: a small indirect leak, to discuss in T3.4.
  How the partial season 2026/27 (744 matches) fits the time split is still open.

## 2026-12-29 - T3.2 Team form features
- Done: `int_team_form`, one row per match and team: averages over the team's last 5 matches
  (goals and shots on target, for and against, and fun score). The window stops at the match
  before. Form starts again after a break of more than 200 days (a club back from another
  division), and awarded matches are ignored. Both numbers are dbt variables.
- Verified: `uv run poe transform` -> PASS=97, `uv run poe check` green (59 tests); the same
  build passes on the CI fixture. With a leak added on purpose in a copy, the leak test
  fails. An independent Python script finds the same values for all 19,304 rows.
- Next: T3.3 `ml_training_set`.
- Issues / open questions: 167 rows have no earlier match, so no form. Each feature alone is
  only weakly linked to the fun score (correlation around 0.1 or less): expect modest
  predictions. Windows of 10 or 20 matches looked slightly better than 5; to compare once a
  model exists.

## 2026-12-27 - T3.1 Team-name mapping
- Done: seed `team_names` (138 teams): one official name per spelling and per source, without
  accents so that names are easy to search. `fct_match_dashboard` shows the official names;
  staging keeps the source's spelling, because match ids are built from it.
- Verified: `uv run poe transform` -> PASS=86, `uv run poe check` green (59 tests). On copies
  of the project, a missing club and two clubs with the same name both stop the build. All
  9,651 scores and match ids are unchanged. The user checked the names.
- Next: T3.2 team form features.
- Issues / open questions: the source's names were already consistent, so this mainly
  prepares for T4.1, where another source may add its own spellings. `docs/fun-score.md`
  still uses the source's spelling.

## 2026-12-27 - T4.3 Dashboard for past matches
- Done: Streamlit app with two pages, "Most fun matches" (filters, sortable table, one bar
  per category) and "Find a match", plus "why this score" in words. dbt prepares one table
  for it, `fct_match_dashboard`. New dependency `streamlit`, new command
  `uv run poe dashboard`. Built before Phase 3 because it only needs the fun score; upcoming
  matches became T4.6. Design and plan are in `docs/superpowers/`.
- Verified: `uv run poe check` green (59 tests); `uv run poe transform` -> PASS=79, also with
  the app open. In a real browser: sorting, clicking a row, filters. A review agent found
  two problems, both fixed with a test. The user tried the app and approved it.
- Next: Phase 3, T3.1 team-name mapping.
- Issues / open questions: open details can switch match after a data refresh; a damaged
  database shows "being updated"; clicking a row has no automatic test; the link to ADR 0004
  works for visitors only once the repo is public and pushed.

## 2026-12-27 - T2.3 Fun score model
- Done: `fct_match_fun_score` (table): four category scores, the fun score, the score before
  the limit, whether the limit applied, and the version. The percentile formula is a macro
  (`reference_percentile`), the reference seasons are a dbt variable. `int_match_facts` got
  the half-time leader facts and `turnaround_goals`. `docs/fun-score.md` lists the top and
  bottom 10 (instead of a notebook: no new dependency). README corrected.
- Verified: `uv run poe transform` -> PASS=55, with unit tests for every Twists case, the
  percentiles and the limit; all 9,651 scores identical to an independent Python script; the
  same build passes on the CI fixture; `uv run poe check` green (17 tests). The user, as a
  fan, approved the top and bottom 10.
- Next: Phase 3, T3.1 team-name mapping.
- Issues / open questions: nine of the top 10 are draws after a comeback, and 39 matches
  share the lowest score (1-0 wins decided before half-time). Both follow from the
  definition. New labels are still needed for a fair check of the score.

## 2026-12-27 - T2.2 Define the fun score
- Done: ADR 0004. Fun score v1 = average of Action, Thriller, Twists and Openness (25%
  each), as a percentile against seasons 2021/22 to 2025/26, limited to 50 when the match
  was decided at half-time and stayed so. The categories come from published research on
  suspense and surprise, and from the user's view as a fan.
- Verified: the user approved the ADR, including the wild matches the limit holds back
  (M'gladbach 4-6 Frankfurt: 100 -> 50). The review agent recomputed the score from the ADR
  text alone and found the same examples and counts (8,907 reference matches, 377 limited).
  Agreement with the user's 42 labels: 0.80 (Spearman, 95% 0.64 to 0.89), against 0.54 for
  total goals. `uv run poe check` green.
- Next: T2.3 build `fct_match_fun_score`. It first adds the half-time lead, the final margin
  from the leader's side, the Twists measure and the leader's pre-match probability to
  `int_match_facts`, and updates the README (cards and upsets are not in the score).
- Issues / open questions: 0.80 is optimistic, about 20 formulas were compared on the same
  42 labels. New labels are needed for a fair check. Since 2026/27 the source also has xG
  (`HxG`, `AxG`), not used yet.

## 2026-12-27 - T2.1 Match facts
- Done: `int_match_facts`, one row per match: goals, margin, both teams scored, second-half
  swing, comeback wins, shots, weaker side's shots on target, red cards, and the winner's
  probability before kickoff (bookmaker margin removed). Two dbt unit tests on invented
  matches, and a test that every staging match has its facts. Staging is now a table, so
  the CSVs are read once per build (allowed by ADR 0005): dbt run 35 s -> 9 s.
- Verified: `uv run poe transform` -> PASS=35; 9,652 rows, 9,652 distinct matches;
  `uv run poe check` green (17 tests). The user approved the facts of 5 known matches:
  Chelsea 4-3 Man United, Tottenham 3-4 Chelsea, Man City 3-2 Aston Villa, Man City 0-0
  Arsenal, Mainz 3-4 Bayern Munich.
- Next: T2.2 define the fun score (ADR 0004). Starting point: total goals, closeness, the
  weaker side's shots on target and the second-half swing. A rough average of these agreed
  0.75 (Spearman, 95% 0.57 to 0.87) with the user's own labels on 42 matches.
- Issues / open questions: no goal minutes, so late goals and lead changes within a half
  are invisible (Chelsea 4-3 Man United was won in added time). Possible improvement in the
  Backlog: API-Football. Union Berlin v Bochum 2024/25 (awarded) has empty facts: T2.2 must
  exclude it. In two matches the source gives more shots on target than shots.

## 2026-12-27 - FotMob tried, then put on hold; data refreshed
- Done: `poe ingest` saved the second 2026/27 snapshots. FotMob was planned as a second
  source for match detail (ADR 0006), then put on hold: its endpoint now blocks scripts
  with an anti-bot check, which we do not try to get around. The ingestion code is not
  merged; it is in the local git stash "T1.5 FotMob ingestion, on hold".
- Verified: staging equals the latest snapshot in all 30 league seasons (9,652 matches), so
  the latest-snapshot filter of T1.3 now works on real data.
- Next: T2.1.
- Issues / open questions: resume FotMob only with an access method it approves.

## 2026-10-26 - T1.4 dbt in CI
- Done: (written hands-on by the user) CI now runs the pipeline on a small fixture:
  `tests/fixtures/football_data/2526/{E0,SP1}.csv` (header + 5 real matches each, BOM
  kept). CI serves that folder with `python -m http.server` (standard library) and
  points ingestion at it with `FOOTBALL_DATA_BASE_URL`, so the real download/snapshot
  code runs without calling football-data.co.uk. Steps: ingest, ingest again and `grep`
  for "saved 0, unchanged 0, skipped 2" (idempotency), then `poe transform` (dbt build +
  tests). Ingestion got `FOOTBALL_DATA_BASE_URL` / `FOOTBALL_DATA_RAW_DIR` overrides
  (`os.getenv(...) or default`, so an empty value falls back) and `--seasons` /
  `--leagues` CLI args (`choices` rejects unknown leagues). The env var is set per CI
  step, never per job: set globally it broke `test_csv_url`.
- Verified: `uv run poe check` green (17 tests). Locally against the fixture server with
  a temp raw dir: first ingest saved 2 snapshots, second skipped 2. Workflow YAML
  parses to the expected commands. GitHub Actions on the PR: "CI / check
  (pull_request) Successful in 29s", including the fixture ingest and dbt build steps.
- Next: T2.1 match facts.
- Issues / open questions: no unit test for the new CLI args yet (planned, skipped;
  covered by the CI run). Local dbt was not rerun on the fixture (it would overwrite
  `data/warehouse.duckdb`).

## 2026-10-25 - T1.3 Staging model
- Done: (written hands-on by the user) `stg_football_data__matches`, a view with one row
  per match: CTEs parse season, league and snapshot from `filename`, keep only the latest
  snapshot per league season (`qualify` on a window `max`), then rename and cast 36
  columns. `match_id` = md5(season_code|league_code|home_team|away_team): a natural key
  (each pairing is played once per season) that survives rescheduling; the model itself
  maps it back to the match, plus a readable `match_label`. Odds: market average before
  closing (`Avg*`), the same kind the fixtures file gives for upcoming matches (T4.1).
  `schema.yml` documents every column; 18 tests (unique/not_null on `match_id`,
  not_null on keys, accepted_values on league code and results).
- Verified: `uv run poe transform` -> PASS=21 (3 source + 18 model tests); rows per
  league season in the model vs an independent Python `csv` count of each latest
  snapshot -> 30/30 equal, 0 mismatches (one-off script, deleted); Liverpool v
  Bournemouth 2025/26 reads 4-2, 19 shots as in the raw CSV; `uv run poe check` green
  (17 tests).
- Next: T1.4 dbt in CI.
- Issues / open questions: two matches have gaps, kept with nulls: Torino v Fiorentina
  2021/22 (no odds) and Union Berlin v Bochum 2024/25 (awarded, no stats, no half-time
  result); T2.x must decide how to treat them. Dates were all `dd/mm/yyyy` (no 2-digit
  years). The latest-snapshot filter is only exercised once 2026/27 gets a second
  snapshot. `dbt build` takes ~22 s because the view re-reads the CSVs per test;
  materialise as a table if it grows.

## 2026-10-24 - T1.2 dbt project on DuckDB
- Done: (built hands-on by the user, step by step) `dbt-duckdb` added (dbt Core 1.12.6,
  adapter 1.11.0). dbt project in `transform/` with an in-repo `profiles.yml` (target
  `dev` -> `data/warehouse.duckdb`), models as views by default. Source
  `football_data.matches` reads every CSV snapshot in place via DuckDB `read_csv`
  (`union_by_name`, `all_varchar`, `filename`), with `not_null` tests on date and teams.
  Poe tasks `transform` (dbt build) and `dbt-debug`, both run from `transform/`. ADR 0005,
  `transform/README.md`, CLAUDE.md and README commands updated; `transform/.user.yml`
  gitignored.
- Verified: `uv run poe dbt-debug` -> "All checks passed!"; `dbt show --inline` count on
  the source -> 9,254 rows from 30 files (8,908 + 346 for 2026/27); `uv run poe transform`
  -> PASS=3; `uv run poe check` green (17 tests).
- Next: T1.3 staging model `stg_football_data__matches`.
- Issues / open questions: the UTF-8 BOM is solved (DuckDB strips it; `Div` reads
  cleanly). For T1.3: dates are `dd/mm/yyyy` text (check every season for 2-digit
  years), season/league/snapshot must be parsed from `filename`, keep only the latest
  snapshot. The dbt CLI announces a "dbt v2"; we stay on v1 (ADR 0005), could be
  evaluated later. dbt warns about an unused `models` config until the first model exists.

## 2026-10-24 - T1.1c Current season
- Done: 2026/27 added to `SEASONS` and `OPEN_SEASONS`: it is re-downloaded every run and
  a new snapshot is saved only when the file changed. Scope updated in ADR 0002 (dated
  note), CLAUDE.md and ROADMAP; the Backlog item is removed. New test: every open season
  is in `SEASONS`.
- Verified: `uv run poe ingest` -> "saved 5, unchanged 0, skipped 25" (2026/27 so far:
  E0 70, SP1 89, D1 54, I1 70, F1 63 matches); second run -> "saved 0, unchanged 5,
  skipped 25"; `uv run poe check` green (17 tests).
- Next: T1.2 dbt project on DuckDB.
- Issues / open questions: how a partial current season fits the T3.4 time split is
  still open. T1.3 must keep only the latest snapshot per league and season. Remove
  `"2627"` from `OPEN_SEASONS` when the season ends (May 2027).

## 2026-10-24 - T1.1b Dated raw snapshots
- Done: raw files are now immutable dated snapshots,
  `data/raw/football_data/<season>/<league>/<YYYY-MM-DDTHHMMSSZ>.csv` (UTC), saved only
  when the bytes differ from the latest snapshot (ADR 0003). Closed seasons are skipped
  without a request once a snapshot exists; seasons in `OPEN_SEASONS` (empty for now)
  are re-downloaded and compared. All snapshots of a run share one timestamp. The 25
  old-layout files were deleted and re-downloaded. ROADMAP: T1.1b added, fun-score ADR
  renumbered to 0004, Backlog notes that the current season is needed before T4.1.
- Verified: `uv run poe ingest` -> "saved 25, unchanged 0, skipped 0" (8,908 matches,
  same as before); second run -> "saved 0, unchanged 0, skipped 25"; `uv run poe check`
  green (16 tests).
- Next: add the current season 2026/27 (`"2627"` in `SEASONS` and `OPEN_SEASONS`, update
  the scope in ADR 0002 and CLAUDE.md) as a small task before T1.2, as discussed; then
  T1.2 dbt project on DuckDB.
- Issues / open questions: T1.3 must keep only the latest snapshot per league and season.
  Raw CSVs still start with a UTF-8 BOM. How a partial current season fits the T3.4
  time split is still open.

## 2026-10-10 - T1.1 football-data.co.uk ingestion
- Done: switched the data source from StatsBomb to football-data.co.uk (ADR 0002,
  ROADMAP rewritten for big 5, 2021/22-2025/26). `ingestion/football_data.py` downloads
  25 CSVs (5 leagues x 5 seasons) to `data/raw/football_data/<season>/<league>.csv`:
  skip if present, retry with exponential backoff (1/2/4 s) on errors/429/5xx, no retry
  on other 4xx, rejects non-CSV bodies, atomic write via `.tmp` + rename, 1 s delay.
  Poe task `ingest`. Repo pushed to GitHub.
- Verified: `uv run poe ingest` -> "downloaded 25, skipped 0" (8,908 matches; 380 per
  season, 306 for Bundesliga and for Ligue 1 from 2023/24); second run -> "downloaded 0,
  skipped 25"; `uv run poe check` green (10 tests).
- Next: T1.2 dbt project on DuckDB.
- Issues / open questions: raw CSVs start with a UTF-8 BOM; handle it when reading them
  in dbt (T1.2/T1.3). `ingestion/statsbomb.py` is the user's untracked exploration script,
  kept out of commits on purpose.

## 2026-10-10 - Project scaffold
- Done: repo initialised; CLAUDE.md, ROADMAP, ADR 0001; layer folders; uv + poethepoet
  tasks; ruff hook after every edit; `/next-task` and `/wrap-up` skills; CI (lint +
  tests).
- Verified: `uv sync` and `uv run poe check` pass locally.
- Next: T1.1 StatsBomb ingestion (run `/next-task`).
- Issues / open questions: no GitHub remote yet (CI runs once the repo is pushed).
  `docker-compose.yml` deliberately deferred to T4.4: nothing to containerise yet.

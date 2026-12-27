# Dashboard for Past Matches Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Streamlit app to rank past matches by fun score, find a match, and see why it got its score.

**Architecture:** dbt builds one table, `fct_match_dashboard`, with everything the app shows. Python loads it once, filters it and writes the "why". Streamlit only displays.

**Tech Stack:** dbt-duckdb, DuckDB, Streamlit (brings pandas), pytest.

**Spec:** `docs/superpowers/specs/2026-12-27-dashboard-design.md`

## Global Constraints
- Branch `task/T4.3-dashboard`. Never push. Merge only with the user's OK. The user's untracked `.vscode/` and `ingestion/statsbomb.py` are never added: name files in `git add`.
- Only new dependency: `streamlit`. Joins live in dbt, not in pandas.
- Type hints, docstrings on public functions, `pathlib`; `uv run poe check` green before each commit.
- Commit messages end with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`.
- The text never says what happened between half-time and full-time.
- Every page credits football-data.co.uk and links to ADR 0004.

## Review Focus
1. Both teams had the same number of shots on target (1,088 matches): say "Both teams had N", not "the team with fewer". Task 2.
2. The filters change while a row is selected: no crash, and no details of the wrong match. Task 4.
3. No match fits the filters: a message, not an empty table or an error. Task 4.
4. `poe transform` is running, so the database is locked: a "try again" message, not a stack trace. Tasks 3 and 4.
5. A match level at half-time has empty leader facts (NaN in pandas): the explanation still works. Task 2.

---

### Task 1: The dashboard table in dbt

**Files:**
- Create: `transform/models/marts/fct_match_dashboard.sql`, `transform/tests/assert_dashboard_has_every_scored_match.sql`
- Modify: `transform/models/marts/schema.yml`

**Interfaces:**
- Consumes: `stg_football_data__matches`, `int_match_facts`, `fct_match_fun_score`, joined on `match_id`.
- Produces: table `fct_match_dashboard`, one row per scored match, with columns:
  - `match_id`, `league_name`, `season`, `match_date`, `home_team`, `away_team`
  - `match_name` ("Tottenham 3-4 Chelsea"), `half_time_score` ("2-1")
  - `total_goals`, `home_shots_on_target`, `away_shots_on_target`
  - `half_time_leader` (team, null if level), `half_time_lead`, `half_time_leader_final_margin` (null if level), `winner` (team, null if a draw)
  - `action_score`, `thriller_score`, `twists_score`, `openness_score`, `fun_score_before_limit`, `fun_score`, `is_limited`

- [ ] **Step 1: Write the tests.** In `schema.yml`: a description for every column; `unique`, `not_null` and `relationships` to `fct_match_fun_score` on `match_id`; `not_null` on every column except `half_time_leader`, `half_time_leader_final_margin` and `winner`. Add the unit test `dashboard_names_teams`:

| Teams, half-time, final | match_name | half_time_leader | winner |
|---|---|---|---|
| A v B, 2-1, 3-4 | `A 3-4 B` | A | B |
| A v B, 0-2, 2-4 | `A 2-4 B` | B | B |
| A v B, 0-0, 1-1 | `A 1-1 B` | null | null |

  The singular test returns each `match_id` of `fct_match_fun_score` missing from `fct_match_dashboard`.
- [ ] **Step 2:** Run `uv run poe transform`. Expected: an error, the model does not exist.
- [ ] **Step 3: Write the model:** inner joins from `fct_match_fun_score`; names from `half_time_result` and `full_time_result`.
- [ ] **Step 4:** Run `uv run poe transform`. Expected: `ERROR=0`, and 9,651 rows in the table.
- [ ] **Step 5:** Commit `feat(transform): fct_match_dashboard, one row per match for the app (T4.3)`.

### Task 2: "Why this score"

**Files:**
- Create: `serving/dashboard/__init__.py`, `serving/dashboard/explain.py`, `tests/serving/__init__.py`
- Test: `tests/serving/test_explain.py`

**Interfaces:**
- Consumes: one row of `fct_match_dashboard`, as a mapping.
- Produces: `explain_score(match: Mapping[str, Any]) -> str`, sentences joined by a space, in the order goals, story, chances, limit.

- [ ] **Step 1: Write the failing tests** with exact texts:

| Test | Expected text |
|---|---|
| Tottenham 3-4 Chelsea (2-1), shots 5-8 | `7 goals. Tottenham led at half-time but lost. The team with fewer shots on target had 5.` |
| Levante 2-4 Barcelona (0-2), shots 7-6, 85.7 before the limit | `6 goals. Barcelona led at half-time and won. The team with fewer shots on target had 6. Barcelona led by 2 at half-time and won by 2, so the score is limited to 50 (86 without the limit).` |
| the leader is caught | story `A led at half-time but the match ended level.` |
| level, then a winner, leader facts NaN | story `Level at half-time, then B won.` |
| level twice, leader facts None | story `Level at half-time and at the end.` |
| 0 goals; 1 goal | `No goals.`; `1 goal.` |
| shots 5-5; 0-0; 0-3 | `Both teams had 5 shots on target.`; `Neither team had a shot on target.`; `One team had no shot on target.` |

- [ ] **Step 2:** Run `uv run pytest tests/serving/test_explain.py -q`. Expected: FAIL, module not found.
- [ ] **Step 3: Implement**, with one small private function per sentence. Decide "level at half-time" from `half_time_lead == 0`, never from an empty name.
- [ ] **Step 4:** Run the same command. Expected: PASS.
- [ ] **Step 5:** Commit `feat(serving): explain a fun score in words (T4.3)`.

### Task 3: Load, filter and rank

**Files:**
- Create: `serving/dashboard/data.py`, `tests/serving/conftest.py`
- Modify: `pyproject.toml`, `uv.lock` (`uv add streamlit`)
- Test: `tests/serving/test_data.py`

**Interfaces:**
- Consumes: table `fct_match_dashboard`.
- Produces:
  - `class WarehouseNotReady(Exception)` (file or table missing) and `class WarehouseBusy(Exception)` (file locked)
  - `warehouse_path() -> Path`: `WAREHOUSE_PATH`, or `data/warehouse.duckdb` in the repo
  - `load_matches(path: Path) -> pd.DataFrame`
  - `filter_matches(matches, league: str | None = None, season: str | None = None, team: str | None = None, opponent: str | None = None) -> pd.DataFrame`
  - `rank_by_fun(matches) -> pd.DataFrame`: adds an integer `rank`, most fun first
  - fixture `warehouse(tmp_path) -> Path`: a DuckDB file holding six invented matches, among them Tottenham 3-4 Chelsea, Levante 2-4 Barcelona (limited) and two matches with equal fun scores

- [ ] **Step 1:** Run `uv add streamlit`.
- [ ] **Step 2: Write the failing tests:**
  - `load_matches` returns the six rows, and the file can be opened for writing straight afterwards
  - a missing file, and a file without the table, raise `WarehouseNotReady`, and the missing file is not created
  - `duckdb.connect` patched to raise `duckdb.IOException` on an existing file raises `WarehouseBusy`
  - `team="Chelsea"` finds home and away matches; `team` with `opponent` finds both directions; league and season combine; no filter keeps all rows
  - fun scores 90, 80, 80, 70 get ranks 1, 2, 2, 4; equal scores are ordered by most recent date
- [ ] **Step 3:** Run `uv run pytest tests/serving/test_data.py -q`. Expected: FAIL, module not found.
- [ ] **Step 4: Implement.** Connect with `read_only=True` and close in all cases.
- [ ] **Step 5:** Run the same command. Expected: PASS.
- [ ] **Step 6:** Commit `feat(serving): load, filter and rank matches (T4.3)`.

### Task 4: The two pages

**Files:**
- Create: `serving/dashboard/app.py`
- Modify: `pyproject.toml` (task `dashboard = "python -m streamlit run serving/dashboard/app.py"`), `README.md`, `CLAUDE.md`, `docs/ROADMAP.md`
- Test: `tests/serving/test_app.py`

**Interfaces:**
- Consumes: everything Tasks 2 and 3 produce.
- Produces: `most_fun_page() -> None`, `find_match_page() -> None`, `show_match(match: Mapping[str, Any]) -> None`, `main() -> None` (called under `if __name__ == "__main__"`).

- [ ] **Step 1: Write the failing tests** with `streamlit.testing.v1.AppTest`, `WAREHOUSE_PATH` set to the fixture and the cache cleared between tests:
  - the app opens on "Most fun matches", without exception, with six rows, rank 1 first
  - choosing a league reduces the table; filters with no match show `No match fits these filters.`
  - `find_match_page`: no team chosen shows `Choose a team to see its matches.`; choosing Chelsea lists only its matches, newest first; opponents are only teams Chelsea played
  - `show_match` for Levante shows 50, the four category numbers and the text of `explain_score`
  - a missing database shows a message with `uv run poe ingest` and `uv run poe transform`; a busy one shows `The database is being updated. Try again in a few seconds.`
  - both pages show the football-data.co.uk credit and the ADR 0004 link
- [ ] **Step 2:** Run `uv run pytest tests/serving/test_app.py -q`. Expected: FAIL, module not found.
- [ ] **Step 3: Implement.**
  - Pages: `st.navigation(..., position="top")`, "Most fun matches" as default.
  - Data: `st.cache_data(ttl=600)` around `load_matches`.
  - Tables: `st.dataframe` with `on_select="rerun"`, `selection_mode="single-row"`. Categories use `ProgressColumn` from 0 to 100 with a blank `format`, so no number shows; the fun score has one decimal.
  - Include the filter values in the table's `key`, so changing a filter clears the selected row.
  - Details: `st.progress` bars with the numbers beside them.
  - Link: `https://github.com/MalekAzaiz/football-fun-index/blob/main/docs/decisions/0004-fun-score-definition.md`.
- [ ] **Step 4:** Run the same command, then `uv run poe check` and `uv run poe transform`. Expected: all pass.
- [ ] **Step 5: Check the real app** with `uv run poe dashboard`: bars show no number; sorting by Twists reorders all matches; clicking a row after sorting opens that same match; changing a filter clears it; the first page loads in under 5 seconds; `uv run poe transform` works while the app is open.
- [ ] **Step 6: Update the docs.** Command in `README.md` and `CLAUDE.md`. In `docs/ROADMAP.md`: T4.3 becomes past matches with the design's "Done when"; new T4.6 "Upcoming matches in the dashboard"; the blind labelling page goes to the Backlog.
- [ ] **Step 7:** Commit `feat(serving): Streamlit dashboard for past matches (T4.3)`.
- [ ] **Step 8:** The user tries the app against the design's "Done when". Only then: tick T4.3, add the `docs/PROGRESS.md` entry, and ask before merging.

# Dashboard for past matches: design

- Status: approved by the user on 2026-12-27
- Roadmap: first half of T4.3. The upcoming matches come later, with the model.

"(my call)" marks a choice Claude proposed in this document; the user approved them with it.

## Why
The fun score exists for 9,651 matches, but only as a database table. The dashboard lets the
user, and later recruiters, **search for a match and see its score per category**, and
**find the most fun matches**.

- **Not in this version:** predictions, upcoming matches, league or team comparisons, the
  blind labelling page (goes to the roadmap backlog), putting the app online.
- **It fails if** a visitor cannot tell why a match got its score.

## What the user sees
Two pages. "Most fun matches" opens first.

**1. Most fun matches**
- Filters: league, season, team.
- Table: rank, match, season, the four categories as bars, the fun score as a number.
- It holds every match that fits the filters, most fun first. Every column is sortable by
  clicking its header, so there is no "rank by" menu.
- The rank is always the rank by fun score within the filters. Equal scores share a rank
  (my call).
- The bars show no number. Clicking a row opens the match details under the table, with the
  exact numbers (my call: Streamlit does not document a hover text for bars).

**2. Find a match**
- Choose a team, then optionally an opponent and a season.
- Its matches are listed newest first, sortable, with date and fun score.
- Clicking one shows its details.

**Match details** (same on both pages): match, league, date, half-time score, fun score, the
four categories as bars with their numbers, and "why this score".

**Why this score:** short sentences built from facts, in this order.

| Part | Example |
|---|---|
| Goals | "7 goals." |
| Story | "Tottenham led at half-time but lost." |
| Chances | "The team with fewer shots on target had 5." |
| Limit, only if it lowered the score | "Barcelona led by 2 at half-time and won by 2, so the score is limited to 50 (86 without the limit)." |

The story has six cases: the half-time leader won, won by less than its half-time lead, drew
or lost; level at half-time, then a winner; level at half-time and at the end. The text
never says what happened in between: the source only has the half-time and final scores.

Every page credits football-data.co.uk and links to how the score is defined.

## Approaches
1. **A ready-made dbt table that Streamlit reads (chosen by the user).** SQL stays in dbt, as
   the project rules ask, and the table is tested. Cost: one more model.
2. **Joining tables inside the app.** Faster to build, but puts data logic in the app.
3. **Through FastAPI.** Closer to a large system, but the API is a later task and two
   programs would have to run.

## How it is built

| Part | Role |
|---|---|
| `transform/models/marts/fct_match_dashboard.sql` | One row per scored match: names, league, season, date, scores, categories, and the facts used by "why". Joins the staging, match facts and fun score models |
| `serving/dashboard/data.py` | Loads the table; filters and ranks it |
| `serving/dashboard/explain.py` | Writes "why this score". No Streamlit code in it |
| `serving/dashboard/app.py` | The two pages |

- The app opens DuckDB read-only, loads the table, closes the connection at once and keeps
  the data in memory for 10 minutes. An app holding the file open could block
  `poe transform` on Windows.
- If the database or the table is missing, the app says to run `poe ingest`, then
  `poe transform`.
- `WAREHOUSE_PATH` can replace the default `data/warehouse.duckdb`, for the tests (my call).
- New dependency: `streamlit`. New command: `uv run poe dashboard`.

## Checks
- dbt: unique and not-null keys, and exactly one row per match in `fct_match_fun_score`.
- pytest: every "why" case, the filters, the shared ranks, and both pages running without
  error on a small invented database (Streamlit's own test tool).
- By hand: sorting, clicking a row, and the loading time with all matches.

**Done when** the user finds Tottenham 3-4 Chelsea (2024/25) and Levante 2-4 Barcelona
(2026/27), agrees with their explanations, and can list the most fun matches of a chosen
league and season.

## Left to the builder
Colours, exact spacing, and small wording changes that keep the meaning.

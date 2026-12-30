# 0008 - Upcoming fixtures from football-data.co.uk

- Date: 2026-12-29
- Status: accepted

## Context
To predict a match before kickoff we need the next fixtures and their odds. Two candidates:
the fixtures file of football-data.co.uk, our historical source (ADR 0002), and the free
tier of API-Football.

## Decision
- **Source:** `https://football-data.co.uk/fixtures.csv`. It has the columns, team spellings
  and average odds that the model learned from, and it needs no key. With another source,
  the odds could be measured differently and every team name would need a mapping.
- **Raw files:** dated snapshots in `data/raw/football_data/fixtures/`, saved only when the
  file changes (ADR 0003). `uv run poe ingest` always checks it.
- **Same match, same id:** `stg_football_data__fixtures` uses the same formula as the
  results, so a prediction can later be compared with what happened. The file has no season,
  so it is worked out from the date (July to June).
- **One definition of the features:** `int_pre_match_features` covers played and upcoming
  matches. `ml_training_set` and `ml_upcoming_matches` both read it, so the model predicts on
  the features it learned from.

## Consequences
- The file covers only the next few days, for the leagues that play. An empty table is normal.
- Form is only as recent as the last ingestion, so results and fixtures are fetched together.
- A fixture is dropped once its result arrives, or if one of its teams has a later result: it
  was postponed. A match that has kicked off but has no result yet is still listed; the API
  must hide it (T4.2).
- If a team has two fixtures in the file, the second one averages one match fewer.
- API-Football stays a candidate for live events (T6.1).

# 0003 - Store raw downloads as dated snapshots

- Date: 2026-10-24
- Status: accepted

## Context
football-data.co.uk publishes one CSV per league and season. For a finished season the
file never changes. For the current season the same file grows a few times a week as
matches are played, and past rows can be corrected.

T1.1 saved one file per league and season and skipped it if present. That is right for
finished seasons, but a current-season file would then never be refreshed. Refreshing it
by overwriting would break our rule that raw data is never modified.

## Decision
- Each download is saved as a new, immutable snapshot:
  `data/raw/football_data/<season>/<league>/<YYYY-MM-DDTHHMMSSZ>.csv`.
- The timestamp is in **UTC** (no daylight-saving ambiguity) and includes the **time**
  (several runs per day must not collide). No colons, so names are valid on Windows and
  sort as plain text: the newest snapshot is the last one.
- A snapshot is saved **only if its bytes differ** from the latest one. Rerunning ingestion
  on an unchanged source stores nothing.
- Seasons in `OPEN_SEASONS` are re-downloaded on every run. Other (closed) seasons are
  skipped without any request once a snapshot exists. `OPEN_SEASONS` is an explicit list,
  not derived from the date: simpler to read and to test.
- Ingestion never chooses between snapshots. Picking the latest one per league and season
  is done in dbt (staging).
- Season folders keep the source codes (`2122` = 2021/22); dbt makes them readable.

## Consequences
- Raw stays append-only: any past state of the source can be rebuilt, and a corrected
  result can be traced to the snapshot that changed it.
- dbt must deduplicate: the staging model keeps only the latest snapshot per league and
  season (T1.3).
- A bit more logic in the loader (compare, pick the latest file), covered by unit tests.
- Disk use grows with the number of changes, not runs: small (a season CSV is 150-200 KB).

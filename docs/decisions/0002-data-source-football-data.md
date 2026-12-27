# 0002 - Use football-data.co.uk instead of StatsBomb Open Data

- Date: 2026-10-10
- Status: accepted

## Context
The project targets **recent seasons of the European big 5 leagues**: that is what a
user would want predictions for, and what a model should learn from.

The first plan used StatsBomb Open Data (rich event data with xG). Before writing any
ingestion code, we inspected its `competitions.json`. Only 2015/16 is complete for the
big 5. Later seasons are partial: a single team or a few matches. It cannot support
recent big-5 seasons.

Alternatives checked:
- **football-data.co.uk**: free CSV per league and season, every season up to the current
  one. Per match: full-time and half-time score, shots, shots on target, corners, fouls,
  cards, and pre-match odds from several bookmakers.
- **Understat**: shot-level xG with minutes, but no official API and no clear terms
  allowing automated download. Our rule is not to scrape without that.
- **API-Football free tier**: minute-level events, but about 100 requests per day, too
  slow to backfill thousands of matches.
- **FBref**: terms forbid scraping.
- **FotMob**: very rich minute-level data (shots with xG, momentum), but its terms of use
  forbid using its data without express written consent and forbid bulk retrieval. Only
  usable with written permission (request drafted; see Backlog).

## Decision
- **football-data.co.uk** is the only historical source: big 5 leagues, seasons 2021/22
  to 2025/26 (about 8,700 matches).
- The fun score (label) is built from match totals: goals, margin, half-time to full-time
  swings, shots, cards, upsets against the odds.
- Features use the same source (team form, pre-match odds).

## Consequences
- One source for label and features: old and new matches are measured the same way, and
  the "label for recent seasons" problem disappears (old T2.4 removed).
- ~23x more matches than one StatsBomb season, which matters for training.
- Lost: minute-level detail (late goals, momentum curve). The label is coarser; this is a
  known blind spot, documented in the fun-score ADR. Minute-level data stays in the
  Backlog, from a source whose terms allow it.
- The live fun-o-meter (Phase 6) needs a separate minute-level source, chosen in T6.1.
- Volume is small (25 CSVs): DuckDB stays more than enough (ADR 0001).

## Update 2026-10-24: current season added (T1.1c)
The scope now runs to **2026/27**, the season being played. Predictions for upcoming
matches need team form from recent matches, so the history must include them. The
season is in `OPEN_SEASONS`: it is re-downloaded on every run and a new snapshot is saved
only when the file changed (ADR 0003). Volume: 30 CSVs.

## Update 2026-12-27: FotMob tried, then put on hold
[ADR 0006](0006-fotmob-second-source.md) added FotMob for match detail, but its endpoint
blocks scripts. This decision still applies: football-data.co.uk is the only historical
source.

## Update 2026-12-27: fun score defined
[ADR 0004](0004-fun-score-definition.md) defines the score. It leaves out the cards and
upsets listed above.

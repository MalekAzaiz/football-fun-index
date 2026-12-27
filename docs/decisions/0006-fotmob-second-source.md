# 0006 - Add FotMob as a second source for match detail

- Date: 2026-12-27
- Status: on hold since 2026-12-27 (see the update at the end); ADR 0002 applies unchanged
- Amends: [ADR 0002](0002-data-source-football-data.md) (football-data.co.uk is no longer
  the only historical source)

## Context
ADR 0002 kept FotMob out because its terms require written consent. The project owner
reports that FotMob has now agreed (2026-12-27). The written reply is not in `docs/` yet.

Match totals miss what makes a match dramatic: when goals were scored, how good the
chances were, who was on top. We compared scores with the owner's own labels for 42
matches (rank correlation, 1 = same order):

| Score | Agreement (95% interval) |
|---|---|
| Rough average of 4 football-data.co.uk facts | 0.75 (0.57 to 0.87) |
| Private research index: FotMob data plus Elo ratings | 0.85 (0.74 to 0.91) |

The four facts are total goals, closeness of the score, the weaker side's shots on target,
and the change in goal margin after half-time. This was a one-off check: the labels and
scripts are not in this repo. The intervals overlap, the sample is small, and the private
index is also a more finished method. This is a reason to try, not proof.

The owner's private lab already holds the FotMob JSON of 5,553 matches, 2023/24 to
2026-10-12. We checked them against `stg_football_data__matches`: all 5,553 join, with the
same score and the same date.

## Decision
FotMob is added as a second source, for match detail only.

- **football-data.co.uk stays the base.** It defines the list of matches, the results and
  the odds. FotMob adds goal minutes, xG, big chances, the shot list and momentum. Facts
  present in both (shots, shots on target, corners, cards) come from football-data.co.uk.
- **A FotMob match missing from the CSV waits.** FotMob can be ahead by a few days; such a
  match is not scored until football-data.co.uk has it.
- **Fun score from 2023/24 onwards**, and only for matches with usable FotMob data: result
  not awarded, goal events that add up to the final score for each side, team xG, and a
  shot list. Other matches get no score, never one from football-data.co.uk alone. In the
  lab data this excludes 3 matches: Union Berlin-Bochum 2024/25 (awarded),
  Mallorca-Girona 2023/24 (no xG), Montpellier-Clermont 2023/24 (no shots).
- **Missing momentum does not exclude a match** (19 other matches). ADR 0004 decides how
  the score handles it.
- **Seasons 2021/22 and 2022/23 only feed team form**, with football-data.co.uk facts. Form
  features based on FotMob facts start in 2023/24.
- **History is imported once from the lab** (`data/fotmob.db`), not downloaded again. The
  raw JSON does not name its season, so season and league come from the lab's `matches`
  table (`2023/2024` becomes `2324`, league 47 becomes `E0`).
- **Later matches are downloaded** by `ingestion/fotmob.py`, at least 48 hours after
  kickoff so that the stats have settled, with a delay and backoff. Files are written to
  `.tmp`, then renamed, so an interrupted run leaves no broken file.
- **Raw layout:** `data/raw/fotmob/<season>/<league>/<match_id>_<YYYY-MM-DDTHHMMSSZ>.json.gz`,
  with the season and league codes used for football-data.co.uk. The timestamp is the
  download time in UTC (for imported files, the lab's `fetched_at`). A match already stored
  is not downloaded again, and files are never overwritten (ADR 0003).
- **Raw FotMob data never enters git.** Tests and CI use small invented files with the same
  structure.
- **Clubs are matched by FotMob team ID, not name:** 9 of the 129 clubs appear under two
  spellings.
- **Only blocks describing the match itself are read.** FotMob's form, head-to-head and
  league table blocks are not used: head-to-head can contain matches played after kickoff.
  We compute all history from our own tables, with one definition and one leakage test.
- **FotMob staging models are tables, not views** (the default in ADR 0005), so that
  thousands of compressed files are not read again by every query and test.
- **Private import and download rest on the owner's statement** that FotMob agreed.
- **Nothing based on FotMob data is made public until the written reply is stored** in
  `docs/` (names and addresses removed) and covers that use. This includes pushing scores,
  figures or notebooks to GitHub if the repo is public.

## Consequences
- The label can see late goals, lead changes and chance quality. ADR 0004 defines how.
- Two sources must be joined, so team mapping (T3.1) moves before the match facts (T2.1).
- Fewer scored matches: about 6,000 instead of about 9,650 at the end of December 2026.
- A stranger cannot rebuild the scores from a clean clone, because the raw data is not
  shared. T4.4 must decide what a clean clone shows.
- FotMob's endpoint is not a documented public API and can change without notice. Raw files
  are kept, so past matches stay safe.
- A match is stored once: later corrections by FotMob are not picked up, and a match
  stored with incomplete data stays unscored unless its file is refreshed by hand.
- Imported files hold the same content as FotMob's answer but not the same bytes: the lab
  re-encoded the JSON when saving it.

## Alternatives rejected
- **football-data.co.uk only:** simplest and fully reproducible, but blind to minutes and
  chance quality.
- **Download the history again:** reproducible from this repo, but at least 5,553 requests
  for data we already hold.
- **Fetch 2021/22 and 2022/23 too:** about 3,650 more downloads, with unchecked coverage.
- **Two scores, simple and rich:** more to build, test and explain, for older matches that
  matter least.

## Update 2026-12-27: on hold
FotMob's endpoint now answers scripts with HTTP 403 and the code `TURNSTILE_SILENT`, an
anti-bot check. We do not try to get around it. Without new matches the scores would stop
at 2026-10-12, so the owner put this source on hold. football-data.co.uk is again the only
historical source, and the fun score is built from match totals (ADR 0002). We resume if
FotMob gives us an approved way to access the data.

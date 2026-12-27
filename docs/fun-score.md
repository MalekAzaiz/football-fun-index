# The fun score: most and least fun matches

The fun score says how entertaining a match was, from 0 to 100. 80 means more fun than about
80% of matches. It averages four categories:

- **Action:** did a lot happen? (goals)
- **Thriller:** was the result close?
- **Twists:** did the match turn around after half-time?
- **Openness:** did both teams attack? (shots on target of the team that had fewer)

A match that was decided at half-time and never came back to life cannot score above 50.
The full definition, its evidence and its limits are in
[ADR 0004](decisions/0004-fun-score-definition.md).

Snapshot of 2026-12-27: 9,651 matches from the European big 5 leagues, 2021/22 to 2026/27.

## Top 10
| # | Season | Match | Half-time | Action | Thriller | Twists | Openness | **Fun** |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026/27 | Frosinone 4-4 Inter | 4-1 | 100 | 94 | 100 | 100 | **100.0** |
| 2 | 2023/24 | Villarreal 4-4 Real Madrid | 1-4 | 100 | 94 | 100 | 96 | **100.0** |
| 3 | 2023/24 | Darmstadt 3-3 M'gladbach | 3-0 | 95 | 93 | 100 | 100 | **100.0** |
| 4 | 2022/23 | Espanol 3-3 Ath Madrid | 0-2 | 95 | 93 | 96 | 99 | **100.0** |
| 5 | 2025/26 | Dortmund 3-3 Stuttgart | 2-0 | 95 | 93 | 96 | 96 | **100.0** |
| 6 | 2024/25 | RB Leipzig 3-3 Bayern Munich | 2-0 | 95 | 93 | 96 | 96 | **100.0** |
| 7 | 2023/24 | Milan 3-3 Salernitana | 2-0 | 95 | 93 | 96 | 96 | **100.0** |
| 8 | 2021/22 | Lazio 4-4 Udinese | 1-3 | 100 | 94 | 96 | 89 | **99.9** |
| 9 | 2025/26 | Strasbourg 5-4 Monaco | 1-3 | 100 | 78 | 100 | 99 | **99.9** |
| 10 | 2025/26 | Heidenheim 3-3 Leverkusen | 0-2 | 95 | 93 | 96 | 89 | **99.9** |

## Bottom 10
39 matches share the lowest score; the 10 most recent are shown.

| # | Season | Match | Half-time | Action | Thriller | Twists | Openness | **Fun** |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026/27 | Osasuna 1-0 Malaga | 1-0 | 15 | 39 | 28 | 2 | **0.2** |
| 2 | 2026/27 | Liverpool 0-1 Arsenal | 0-1 | 15 | 39 | 28 | 2 | **0.2** |
| 3 | 2026/27 | Fulham 1-0 Hull | 1-0 | 15 | 39 | 28 | 2 | **0.2** |
| 4 | 2026/27 | Cagliari 0-1 Inter | 0-1 | 15 | 39 | 28 | 2 | **0.2** |
| 5 | 2025/26 | Arsenal 1-0 Burnley | 1-0 | 15 | 39 | 28 | 2 | **0.2** |
| 6 | 2025/26 | Oviedo 0-1 Alaves | 0-1 | 15 | 39 | 28 | 2 | **0.2** |
| 7 | 2025/26 | Elche 1-0 Getafe | 1-0 | 15 | 39 | 28 | 2 | **0.2** |
| 8 | 2025/26 | Alaves 1-0 Barcelona | 1-0 | 15 | 39 | 28 | 2 | **0.2** |
| 9 | 2025/26 | Sociedad 0-1 Getafe | 0-1 | 15 | 39 | 28 | 2 | **0.2** |
| 10 | 2025/26 | Girona 1-0 Villarreal | 1-0 | 15 | 39 | 28 | 2 | **0.2** |

## How to read it
- **High-scoring draws lead the ranking.** They are close by definition, and most of these
  were comebacks.
- **The bottom is 1-0 wins** where the only goal came before half-time and one team had no
  shot on target.
- **What it cannot see:** when the goals were scored after half-time. The source gives only
  the half-time and full-time scores.

Regenerate the lists from `transform/` with
`uv run dbt show --select fun_score_top_bottom --limit 20`.
Data: [football-data.co.uk](https://www.football-data.co.uk).

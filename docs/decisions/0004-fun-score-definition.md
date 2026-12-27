# 0004 - Fun score: four categories, equal weights, one limit

- Date: 2026-12-27
- Status: accepted
- Amends: [ADR 0002](0002-data-source-football-data.md) (cards and upsets are not in the score)

## Context
No dataset says how fun a match was, so we define it. The score measures how entertaining a
match was **for a neutral fan, after it was played**. It is what the model will later
predict before kickoff.

Our source gives match totals, the half-time and full-time scores, and the odds. It has no
goal minutes. xG only exists from 2026/27.

What guided the definition:
- **Research.** Studies of football audiences link entertainment to *suspense* (the result
  stays in doubt) and *surprise* (the expected result suddenly changes):
  [Buraimo et al. 2020](https://livrepository.liverpool.ac.uk/3063874/),
  [Flepp et al. 2026](https://idw-online.de/en/news875994). We found no study isolating the
  effect of action or openness: those two rest on our judgement.
- **The project owner, as a fan.** A match decided by half-time cannot be really fun, unless
  the other team comes back. Extending a lead is not a turnaround.
- **42 matches labelled by the owner** (boring, dull, average, good, fun), used to compare
  candidates.

## Decision
**Fun score = the average of four categories, as a rank from 0 to 100, with one limit.**

| Category (25% each) | Question | Percentile of |
|---|---|---|
| **Action** | Did a lot happen? | `total_goals` |
| **Thriller** | Was the result close? | `goal_margin` (smaller is better) and `weaker_side_goals`: the average of the two percentiles, not ranked again |
| **Twists** | Did the match turn around? | goals the half-time leader lost (below) |
| **Openness** | Did both teams attack? | `weaker_side_shots_on_target` |

**Twists.** Let L be the half-time lead, and F the final margin seen from the half-time
leader's side (negative if they lost).

| Case | Twists | Example |
|---|---|---|
| The leader kept or extended the lead | 0 | 0-2, then 0-5 |
| The lead shrank, or ended level | L - F | 3-0, then 3-1: 1; 3-0, then 3-3: 3 |
| The leader lost | L + 1 | 3-0, then 3-4: 4 |
| Level at half-time, then a winner | 1 | 1-1, then 2-6: 1 |
| Level at half-time and full-time | 0 | 0-0, then 1-1 |

**Calculation**
1. Turn each measure into a percentile among the **reference matches**: seasons `2122` to
   `2526` (8,907 matches). For a value v, with N reference matches:
   `100 x (matches below v + (matches equal to v + 1) / 2) / N`, at most 100. The same
   formula ranks reference matches and new ones.
2. Average the four categories, round to 9 decimals (so that equal averages stay equal),
   then turn the average into a percentile with the same formula.
3. **Limit:** at most 50 if the match was decided at half-time and stayed so. That means:
   - a team led by 2 or more at half-time;
   - its probability of winning before kickoff was at least 35% (margin removed), or is
     unknown (one match today). In the reference seasons these leaders won 95% of the time,
     against 81% for outsiders with the same lead. 35% is where we separate outsiders;
   - and the gap was not closed: the lead did not shrink to 1 goal or less.

**Reading it:** 80 means more fun than about 80% of matches. Just above 50 it is a bit more,
because of the limit: 60 beats about 63%.

**Frozen reference.** It is an explicit list of seasons, not "all finished seasons". New
matches are ranked against it but never change it, so old scores stay put. They could only
move slightly if the source corrected an old result. A new reference or formula is a new
version (this is `v1`).

**No score** for a match without a half-time score or shots on target: it is absent from
`fct_match_fun_score`. Today that is only Union Berlin v Bochum 2024/25, whose result was
awarded.

**Left out:** stakes (derby, title race), which are known before kickoff and so belong to
the model's inputs; red cards and upsets, to keep v1 simple. Upsets are a form of surprise, so
they are a candidate for a later version, tested on new labels.

## Examples

| Match (half-time) | Action | Thriller | Twists | Openness | Average | Score | Label |
|---|---|---|---|---|---|---|---|
| Tottenham 3-4 Chelsea (2-1) | 98 | 77 | 96 | 89 | 90.2 | **99** | fun |
| Man United 1-1 Tottenham (0-0) | 35 | 76 | 28 | 55 | 48.4 | **49** | good |
| Levante 2-4 Barcelona (0-2) | 95 | 59 | 28 | 96 | 69.4 | 86, limited to **50** | dull |
| Valencia 0-5 Barcelona (0-2) | 89 | 12 | 28 | 31 | 39.9 | **33** | dull |
| Man City 0-0 Arsenal (0-0) | 3 | 55 | 28 | 12 | 24.5 | **5** | boring |

## Evidence, and how far to trust it
Rank correlation with the 42 labels (Spearman, 95% interval):

| Score | Agreement |
|---|---|
| Total goals only | 0.54 (0.25 to 0.76) |
| Four categories, no limit | 0.77 (0.58 to 0.88) |
| **v1: with the limit** | **0.80 (0.64 to 0.89)** |

- **This is optimistic.** We compared about 20 formulas on these same labels, and the limit
  comes from one of the labelled matches. Only new labels can confirm it.
- The labels come from one person, from memory, and mostly cover big clubs.
- v1 was not chosen for the best number: other formulas scored the same. We chose the one
  whose parts make sense on their own.
- **Equal weights:** we have no evidence for others. Doubling any one category keeps the
  ranking almost the same (correlation 0.96 to 0.98 with v1).

The labels and test scripts are not in this repo, so these figures cannot be reproduced
from it.

## Consequences
- T2.3 builds `fct_match_fun_score` with the four categories, the score, whether the limit
  applied, and the version, so the dashboard can explain every score.
- T2.3 first adds to `int_match_facts`: the half-time lead (L), the final margin seen from
  the half-time leader's side (F), the Twists measure, and the half-time leader's
  probability of winning before kickoff. `second_half_swing` cannot serve for Twists: it
  also counts an extended lead.
- T2.3 also updates the README, which still says the score uses red cards and upsets.
- **Known blind spots:** late goals, lead changes within a half, quality of chances. A 3-2
  won in the 90th minute scores like one settled after an hour.
- High-scoring draws dominate the top of the ranking (Villarreal 4-4 Real Madrid is first
  among the reference matches).
- The limit creates a group of matches at exactly 50 (377 today, 4%). A model cannot know the
  half-time score before kickoff, so this adds some error it cannot remove (T3.4).
- The limit also holds back wild matches that stayed two goals apart: M'gladbach 4-6
  Frankfurt (0-5 at half-time) drops from 100 to 50.
- Fun of the match itself is never a model feature. Fun of a team's *earlier* matches can be.
- First improvements to try, each checked on new labels: goal minutes, then xG once enough
  seasons have it.

## Alternatives rejected
- **Total goals only:** simple, but agrees clearly less with the labels.
- **Suspense as a multiplier** (√(suspense × the rest)): closest to the owner's idea, but
  worse on the labels (0.62, against 0.71 for a plain average of the same categories). It
  trusts the half-time score too much: Man City 5-3 Sunderland (3-2 at half-time), labelled
  fun, fell to 30.
- **Minimum or maximum of the categories:** one weak category would sink a great match, or
  one strong category would save a dull one.
- **Points off for big wins:** same agreement (0.80), but an extra rule. Once Twists ignores
  extended leads, big wins already score low.
- **Total shots on target in Openness:** rewards one-sided matches such as Bayern 6-0
  Schalke.
- **Learned weights:** too few labels.

# 0018 - How the teams page ranks the teams

Status: accepted, 2027-01-01

## Context
The dashboard ranks matches. Visitors also want to know which teams are fun to watch. A fun score
belongs to a match, not to a team, and a single season has few matches: with 38 of them, chance
alone moves the average of a team by about 5 points.

## Decision
- The score of a team is the average fun score of its matches, home and away.
- Only teams that played every season of the chosen period are ranked. Otherwise one lucky season
  could put a club first.
- The chart shows the average of the last 5 matches, like the team form elsewhere in the project.
  It starts again when a club comes back from another division.
- dbt computes this trend, in `fct_team_fun_trend`. The dashboard only averages the rows of the
  period that the visitor chooses.
- The page shows the club logos. They are trademarks of the clubs, and the collection they come from
  shows no license. The user accepted this: the README says who owns them, and a logo is removed if
  its club asks. A team without a logo gets a dot.

## Consequences
- The page opens on the current season, where the ranking can change quickly. A sentence on the page
  says that small gaps can be luck. A longer period is more reliable.
- A team also depends on its opponents: both teams of a match get the same score.
- A promoted club that is new to the project needs a logo file, or it keeps its dot.

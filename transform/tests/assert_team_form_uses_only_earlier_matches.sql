-- No leakage: the latest match behind a team's form is always before the match itself.
-- Dates are stored without a time, so a match on the same day is refused too.
select match_id, team, match_date, last_form_match_date
from {{ ref('int_team_form') }}
where last_form_match_date >= match_date

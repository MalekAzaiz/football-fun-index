-- Every match, played or upcoming, has exactly two rows, one per team, and form holds no other
-- match. No more matches than the window. A form without any match is empty, and only then.
with

all_matches as (
    select match_id from {{ ref('stg_football_data__matches') }}
    union all
    select match_id from {{ ref('int_upcoming_matches') }}
)

select match_id, 'not one row per team' as problem
from all_matches
full join {{ ref('int_team_form') }} as form using (match_id)
group by match_id
having
    count(form.team) <> 2
    or count(distinct form.is_home) <> 2
    or count(all_matches.match_id) <> 2

union all

select match_id, 'wrong number of matches' as problem
from {{ ref('int_team_form') }}
where
    form_matches > {{ var('form_window_matches') }}
    or (form_matches = 0) <> (avg_goals_scored is null)
    or (form_matches = 0) <> (last_form_match_date is null)

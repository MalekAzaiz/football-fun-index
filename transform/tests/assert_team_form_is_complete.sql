-- Every match has exactly two rows, one per team, and no more matches than the window. A form
-- without any match is empty, and only then.
select match_id, 'not one row per team' as problem
from {{ ref('stg_football_data__matches') }}
left join {{ ref('int_team_form') }} as form using (match_id)
group by match_id
having count(form.team) <> 2 or count(distinct form.is_home) <> 2

union all

select match_id, 'wrong number of matches' as problem
from {{ ref('int_team_form') }}
where
    form_matches > {{ var('form_window_matches') }}
    or (form_matches = 0) <> (avg_goals_scored is null)
    or (form_matches = 0) <> (last_form_match_date is null)

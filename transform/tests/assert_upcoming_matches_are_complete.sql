-- Every upcoming match is ready to predict and to show, once each, and has no result yet.
select
    match_id,
    count(features.match_id) as feature_rows,
    count(shown.match_id) as shown_rows,
    count(results.match_id) as result_rows
from {{ ref('int_upcoming_matches') }} as upcoming
full join {{ ref('ml_upcoming_matches') }} as features using (match_id)
full join {{ ref('fct_upcoming_matches') }} as shown using (match_id)
left join {{ ref('stg_football_data__matches') }} as results using (match_id)
group by match_id
having
    count(upcoming.match_id) <> 1
    or count(features.match_id) <> 1
    or count(shown.match_id) <> 1
    or count(results.match_id) > 0

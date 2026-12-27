-- The score and its categories are percentiles, and a limited match never exceeds 50.
select match_id
from {{ ref('fct_match_fun_score') }}
where
    least(action_score, thriller_score, twists_score, openness_score, fun_score) < 0
    or greatest(action_score, thriller_score, twists_score, openness_score, fun_score) > 100
    or (is_limited and fun_score > 50)

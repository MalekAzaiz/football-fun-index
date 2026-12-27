-- Only a match without half-time score or shots on target may have no fun score.
select facts.match_id
from {{ ref('int_match_facts') }} as facts
left join {{ ref('fct_match_fun_score') }} as scores using (match_id)
where
    scores.match_id is null
    and facts.half_time_lead is not null
    and facts.weaker_side_shots_on_target is not null

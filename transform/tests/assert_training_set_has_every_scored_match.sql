-- One row per scored match, none lost. Matches without a fun score must stay out.
select
    match_id,
    scores.match_id is null as is_unexpected
from {{ ref('fct_match_fun_score') }} as scores
full join {{ ref('ml_training_set') }} as training using (match_id)
where scores.match_id is null or training.match_id is null

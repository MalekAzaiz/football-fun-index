-- No leakage: the form of both teams stops before the match itself.
select training.match_id, form.team, training.match_date, form.last_form_match_date
from {{ ref('ml_training_set') }} as training
inner join {{ ref('int_team_form') }} as form on training.match_id = form.match_id
where
    form.last_form_match_date >= training.match_date
    -- and the training set holds that same form, on the right side
    or form.avg_fun_score is distinct from
    case when form.is_home then training.home_avg_fun_score else training.away_avg_fun_score end

-- Matches to predict: the same columns as ml_training_set, without the label.
select features.*
from {{ ref('int_pre_match_features') }} as features
inner join {{ ref('int_upcoming_matches') }} as upcoming on features.match_id = upcoming.match_id

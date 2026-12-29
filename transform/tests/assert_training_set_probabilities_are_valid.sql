-- The bookmaker margin is removed: win, draw and loss add up to 1, and each is a probability.
select match_id
from {{ ref('ml_training_set') }}
where
    abs(home_win_probability + draw_probability + away_win_probability - 1) > 0.000001
    or least(home_win_probability, draw_probability, away_win_probability) <= 0
    or over_2_5_goals_probability <= 0
    or over_2_5_goals_probability >= 1

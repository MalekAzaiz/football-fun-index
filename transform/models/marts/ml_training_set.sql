-- Training set: one row per match with a fun score. What is known before kickoff (odds and
-- form of both teams), plus the label. Missing odds or form stay null.
select
    features.*,
    -- label, known only after the match
    scores.fun_score
from {{ ref('int_pre_match_features') }} as features
inner join {{ ref('fct_match_fun_score') }} as scores on features.match_id = scores.match_id

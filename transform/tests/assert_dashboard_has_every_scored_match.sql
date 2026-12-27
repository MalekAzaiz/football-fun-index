-- Every match with a fun score is in the dashboard table.
select scores.match_id
from {{ ref('fct_match_fun_score') }} as scores
left join {{ ref('fct_match_dashboard') }} as dashboard using (match_id)
where dashboard.match_id is null

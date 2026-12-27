-- Every staging match has its facts, and no facts exist without a match.
select match_id
from {{ ref('stg_football_data__matches') }}
full outer join {{ ref('int_match_facts') }} as facts using (match_id)
where facts.match_label is null or stg_football_data__matches.match_label is null

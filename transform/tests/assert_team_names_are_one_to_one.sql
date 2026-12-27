-- Within one source, a spelling has one official name, and two spellings never share one:
-- that would merge two clubs by mistake.
select source, 'spelling listed twice' as problem, source_team_name as name
from {{ ref('team_names') }}
group by source, source_team_name
having count(*) > 1

union all

select source, 'official name used twice' as problem, team_name as name
from {{ ref('team_names') }}
group by source, team_name
having count(*) > 1

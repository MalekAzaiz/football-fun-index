-- Every team in staging must be in the team_names seed. If this fails, a club is new (often
-- promoted): add a row for each name returned here.
with

teams as (
    select home_team as source_team_name from {{ ref('stg_football_data__matches') }}
    union distinct
    select away_team from {{ ref('stg_football_data__matches') }}
    union distinct
    select home_team from {{ ref('stg_football_data__fixtures') }}
    union distinct
    select away_team from {{ ref('stg_football_data__fixtures') }}
)

select teams.source_team_name
from teams
left join {{ ref('team_names') }} as names
    on teams.source_team_name = names.source_team_name and names.source = 'football_data'
where names.team_name is null

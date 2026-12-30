-- One row per upcoming match, with what the API shows. Teams have their official names here.
with

upcoming as (
    select * from {{ ref('int_upcoming_matches') }}
),

team_names as (
    select * from {{ ref('team_names') }} where source = 'football_data'
),

final as (
    select
        upcoming.match_id,
        upcoming.league_name,
        home.team_name as home_team,
        away.team_name as away_team,
        upcoming.match_date,
        upcoming.kickoff_time_uk
    from upcoming
    inner join team_names as home on upcoming.home_team = home.source_team_name
    inner join team_names as away on upcoming.away_team = away.source_team_name
)

select * from final

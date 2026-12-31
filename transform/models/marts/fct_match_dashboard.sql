-- One row per scored match, with everything the dashboard shows. Teams have their official
-- names here; staging keeps the source's spelling.
with

scores as (
    select * from {{ ref('fct_match_fun_score') }}
),

facts as (
    select * from {{ ref('int_match_facts') }}
),

matches as (
    select * from {{ ref('stg_football_data__matches') }}
),

team_names as (
    select * from {{ ref('team_names') }} where source = 'football_data'
),

final as (
    select
        scores.match_id,
        matches.league_name,
        matches.season,
        matches.match_date,
        home.team_name as home_team,
        away.team_name as away_team,
        concat(
            home.team_name, ' ',
            cast(matches.home_goals as {{ dbt.type_string() }}), '-',
            cast(matches.away_goals as {{ dbt.type_string() }}), ' ',
            away.team_name
        ) as match_name,
        concat(
            cast(matches.home_goals_half_time as {{ dbt.type_string() }}), '-',
            cast(matches.away_goals_half_time as {{ dbt.type_string() }})
        ) as half_time_score,

        -- facts behind "why this score"
        facts.total_goals,
        matches.home_shots_on_target,
        matches.away_shots_on_target,
        case matches.half_time_result
            when 'H' then home.team_name
            when 'A' then away.team_name
        end as half_time_leader,
        facts.half_time_lead,
        facts.half_time_leader_final_margin,
        case matches.full_time_result
            when 'H' then home.team_name
            when 'A' then away.team_name
        end as winner,

        scores.action_score,
        scores.thriller_score,
        scores.twists_score,
        scores.openness_score,
        scores.fun_score_before_limit,
        scores.fun_score,
        scores.is_limited
    from scores
    inner join facts on scores.match_id = facts.match_id
    inner join matches on scores.match_id = matches.match_id
    inner join team_names as home on matches.home_team = home.source_team_name
    inner join team_names as away on matches.away_team = away.source_team_name
)

select * from final

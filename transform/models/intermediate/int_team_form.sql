-- Form of each team just before each match, played or upcoming: one row per match and team.
-- Every average stops at the match before, so nothing here leaks the result.
with

-- an upcoming match has no goals, no shots and no fun score yet
matches as (
    select
        match_id, match_date, home_team, away_team,
        home_goals, away_goals, home_shots_on_target, away_shots_on_target
    from {{ ref('stg_football_data__matches') }}

    union all

    select
        match_id, match_date, home_team, away_team,
        null as home_goals, null as away_goals,
        null as home_shots_on_target, null as away_shots_on_target
    from {{ ref('int_upcoming_matches') }}
),

scores as (
    select * from {{ ref('fct_match_fun_score') }}
),

team_names as (
    select * from {{ ref('team_names') }} where source = 'football_data'
),

-- each match twice, seen by each team
team_matches as (
    select
        match_id,
        match_date,
        home_team as source_team_name,
        true as is_home,
        home_goals as goals_scored,
        away_goals as goals_conceded,
        home_shots_on_target as shots_on_target_for,
        away_shots_on_target as shots_on_target_against
    from matches

    union all

    select
        match_id,
        match_date,
        away_team as source_team_name,
        false as is_home,
        away_goals as goals_scored,
        home_goals as goals_conceded,
        away_shots_on_target as shots_on_target_for,
        home_shots_on_target as shots_on_target_against
    from matches
),

named as (
    select
        team_matches.match_id,
        team_matches.match_date,
        team_names.team_name as team,
        team_matches.is_home,
        scores.fun_score,
        -- a match without fun score was awarded or is still to come: it says nothing about form
        case when scores.match_id is not null then team_matches.match_date end as played_date,
        case when scores.match_id is not null then team_matches.goals_scored end
            as goals_scored,
        case when scores.match_id is not null then team_matches.goals_conceded end
            as goals_conceded,
        case when scores.match_id is not null then team_matches.shots_on_target_for end
            as shots_on_target_for,
        case when scores.match_id is not null then team_matches.shots_on_target_against end
            as shots_on_target_against,
        lag(team_matches.match_date) over (
            partition by team_names.team_name order by team_matches.match_date
        ) as previous_match_date
    from team_matches
    inner join team_names on team_matches.source_team_name = team_names.source_team_name
    left join scores on team_matches.match_id = scores.match_id
),

-- a long break starts a new spell: the club was in another division
spells as (
    select
        *,
        sum(
            case
                when {{ dbt.datediff('previous_match_date', 'match_date', 'day') }}
                    > {{ var('form_restart_days') }} then 1
                else 0
            end
        ) over (
            partition by team order by match_date
            rows between unbounded preceding and current row
        ) as spell
    from named
),

final as (
    select
        match_id,
        team,
        is_home,
        match_date,
        count(played_date) over previous_matches as form_matches,
        max(played_date) over previous_matches as last_form_match_date,
        avg(goals_scored) over previous_matches as avg_goals_scored,
        avg(goals_conceded) over previous_matches as avg_goals_conceded,
        avg(shots_on_target_for) over previous_matches as avg_shots_on_target_for,
        avg(shots_on_target_against) over previous_matches as avg_shots_on_target_against,
        avg(fun_score) over previous_matches as avg_fun_score
    from spells
    window previous_matches as (
        partition by team, spell order by match_date
        rows between {{ var('form_window_matches') }} preceding and 1 preceding
    )
)

select * from final

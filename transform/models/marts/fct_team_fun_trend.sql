-- One row per team and match, with the average fun score of its latest matches: the trend that
-- the dashboard draws.
with

matches as (
    select * from {{ ref('fct_match_dashboard') }}
),

teams as (
    select match_id, league_name, season, match_date, match_name, fun_score, home_team as team
    from matches
    union all
    select match_id, league_name, season, match_date, match_name, fun_score, away_team as team
    from matches
),

dated as (
    select
        *,
        lag(match_date) over (partition by team order by match_date) as previous_match_date
    from teams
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
    from dated
),

final as (
    select
        match_id,
        team,
        league_name,
        season,
        match_date,
        match_name,
        fun_score,
        spell,
        -- no trend before there are enough matches
        case
            when count(*) over latest_matches = {{ var('trend_window_matches') }}
                then avg(fun_score) over latest_matches
        end as trend_fun_score
    from spells
    window latest_matches as (
        partition by team, spell order by match_date
        rows between {{ var('trend_window_matches') - 1 }} preceding and current row
    )
)

select * from final

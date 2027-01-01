-- Each match has two teams: none may be lost or counted twice
with

trend as (
    select match_id, count(distinct team) as teams, count(*) as trend_rows
    from {{ ref('fct_team_fun_trend') }}
    group by match_id
)

select matches.match_id, trend.teams, trend.trend_rows
from {{ ref('fct_match_dashboard') }} as matches
left join trend on matches.match_id = trend.match_id
where trend.teams is null or trend.teams != 2 or trend.trend_rows != 2

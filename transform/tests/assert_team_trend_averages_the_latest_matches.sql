-- Recompute the trend without a window: the average of the latest matches of the same spell
with

numbered as (
    select
        *,
        row_number() over (partition by team, spell order by match_date) as match_number
    from {{ ref('fct_team_fun_trend') }}
),

recomputed as (
    select
        latest.match_id,
        latest.team,
        latest.match_number,
        latest.trend_fun_score,
        avg(earlier.fun_score) as expected
    from numbered as latest
    inner join numbered as earlier
        on latest.team = earlier.team
        and latest.spell = earlier.spell
        and earlier.match_number between latest.match_number - {{ var('trend_window_matches') - 1 }}
            and latest.match_number
    group by latest.match_id, latest.team, latest.match_number, latest.trend_fun_score
)

select *
from recomputed
where (match_number < {{ var('trend_window_matches') }} and trend_fun_score is not null)
    or (match_number >= {{ var('trend_window_matches') }}
        and (trend_fun_score is null or abs(trend_fun_score - expected) > 0.0001))

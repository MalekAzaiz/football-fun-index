-- The 10 most and 10 least fun matches, for docs/fun-score.md. Ties: most recent first.
-- Run from transform/: uv run dbt show --select fun_score_top_bottom --limit 20
with

ranked as (
    select
        *,
        row_number() over (order by fun_score desc, match_date desc, match_id) as top_rank,
        row_number() over (order by fun_score, match_date desc, match_id) as bottom_rank
    from {{ ref('fct_match_fun_score') }}
)

select
    case when top_rank <= 10 then 'top' else 'bottom' end as list,
    least(top_rank, bottom_rank) as position,
    matches.season,
    matches.home_team,
    concat(matches.home_goals, '-', matches.away_goals) as score,
    matches.away_team,
    concat(matches.home_goals_half_time, '-', matches.away_goals_half_time) as half_time,
    round(action_score) as action,
    round(thriller_score) as thriller,
    round(twists_score) as twists,
    round(openness_score) as openness,
    round(fun_score, 1) as fun_score
from ranked
inner join {{ ref('stg_football_data__matches') }} as matches using (match_id)
where top_rank <= 10 or bottom_rank <= 10
order by list desc, position

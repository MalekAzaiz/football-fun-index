-- One row per scored match, with everything the dashboard shows.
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

final as (
    select
        scores.match_id,
        matches.league_name,
        matches.season,
        matches.match_date,
        matches.home_team,
        matches.away_team,
        concat(
            matches.home_team, ' ', matches.home_goals, '-', matches.away_goals, ' ',
            matches.away_team
        ) as match_name,
        concat(matches.home_goals_half_time, '-', matches.away_goals_half_time)
            as half_time_score,

        -- facts behind "why this score"
        facts.total_goals,
        matches.home_shots_on_target,
        matches.away_shots_on_target,
        case matches.half_time_result
            when 'H' then matches.home_team
            when 'A' then matches.away_team
        end as half_time_leader,
        facts.half_time_lead,
        facts.half_time_leader_final_margin,
        case matches.full_time_result
            when 'H' then matches.home_team
            when 'A' then matches.away_team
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
)

select * from final

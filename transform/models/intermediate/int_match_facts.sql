-- One row per match: what happened, in facts a fan would use to say how fun it was.
-- Facts only: weights and the score itself come later (fct_match_fun_score).
with

matches as (
    select * from {{ ref('stg_football_data__matches') }}
),

margins as (
    select
        *,
        -- positive = home team ahead
        home_goals - away_goals as full_time_margin,
        home_goals_half_time - away_goals_half_time as half_time_margin,
        -- bookmakers' odds include a profit margin: 1/odds add up to more than 1
        1 / odds_home_win + 1 / odds_draw + 1 / odds_away_win as implied_probability_total
    from matches
),

-- the match seen by the team leading at half-time (nulls if level at half-time)
half_time_leader as (
    select
        *,
        abs(half_time_margin) as half_time_lead,
        case half_time_result
            when 'H' then full_time_margin
            when 'A' then -full_time_margin
        end as half_time_leader_final_margin,
        case half_time_result
            when 'H' then 1 / odds_home_win / implied_probability_total
            when 'A' then 1 / odds_away_win / implied_probability_total
        end as half_time_leader_pre_match_probability
    from margins
),

final as (
    select
        -- keys and context
        match_id,
        match_label,
        season_code,
        league_code,
        match_date,

        -- goals
        home_goals + away_goals as total_goals,
        abs(full_time_margin) as goal_margin,
        least(home_goals, away_goals) as weaker_side_goals,
        home_goals > 0 and away_goals > 0 as both_teams_scored,

        -- drama: only the half-time and full-time scores are known, not the goal minutes
        home_goals + away_goals - home_goals_half_time - away_goals_half_time
            as second_half_goals,
        half_time_lead,
        half_time_leader_final_margin,
        half_time_leader_pre_match_probability,
        -- extending a lead is not a turnaround; beating the leader counts one more
        case
            when half_time_result = 'D' and full_time_result = 'D' then 0
            when half_time_result = 'D' then 1
            when half_time_leader_final_margin >= half_time_lead then 0
            when half_time_leader_final_margin >= 0
                then half_time_lead - half_time_leader_final_margin
            when half_time_leader_final_margin < 0 then half_time_lead + 1
        end as turnaround_goals,
        abs(full_time_margin - half_time_margin) as second_half_swing,
        half_time_result <> full_time_result as result_changed_after_half_time,
        (half_time_result = 'H' and full_time_result = 'A')
        or (half_time_result = 'A' and full_time_result = 'H') as is_comeback_win,

        -- chances
        home_shots + away_shots as total_shots,
        home_shots_on_target + away_shots_on_target as total_shots_on_target,
        least(home_shots_on_target, away_shots_on_target) as weaker_side_shots_on_target,

        -- discipline
        home_red_cards + away_red_cards as total_red_cards,

        -- surprise: how likely the winner was to win before kickoff (null for a draw)
        case full_time_result
            when 'H' then 1 / odds_home_win / implied_probability_total
            when 'A' then 1 / odds_away_win / implied_probability_total
        end as winner_pre_match_probability

    from half_time_leader
)

select * from final

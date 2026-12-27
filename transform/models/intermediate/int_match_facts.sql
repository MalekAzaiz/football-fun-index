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

    from margins
)

select * from final

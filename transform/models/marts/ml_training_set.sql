-- Training set: one row per match with a fun score. What is known before kickoff (odds and
-- form of both teams), plus the label. Missing odds or form stay null.
with

scores as (
    select * from {{ ref('fct_match_fun_score') }}
),

-- 1/odds add up to more than 1: the excess is the bookmaker margin
odds as (
    select
        match_id,
        odds_home_win,
        odds_draw,
        odds_away_win,
        odds_over_2_5_goals,
        1 / odds_home_win + 1 / odds_draw + 1 / odds_away_win as result_total,
        1 / odds_over_2_5_goals + 1 / odds_under_2_5_goals as goals_total
    from {{ ref('stg_football_data__matches') }}
),

form as (
    select * from {{ ref('int_team_form') }}
),

final as (
    select
        -- identifies the match, not features
        scores.match_id,
        scores.match_label,
        scores.season_code,
        scores.match_date,

        -- context
        scores.league_code,

        -- odds, as probabilities without the bookmaker margin
        1 / odds.odds_home_win / odds.result_total as home_win_probability,
        1 / odds.odds_draw / odds.result_total as draw_probability,
        1 / odds.odds_away_win / odds.result_total as away_win_probability,
        1 / odds.odds_over_2_5_goals / odds.goals_total as over_2_5_goals_probability,

        -- form of the home team
        home_form.form_matches as home_form_matches,
        home_form.avg_goals_scored as home_avg_goals_scored,
        home_form.avg_goals_conceded as home_avg_goals_conceded,
        home_form.avg_shots_on_target_for as home_avg_shots_on_target_for,
        home_form.avg_shots_on_target_against as home_avg_shots_on_target_against,
        home_form.avg_fun_score as home_avg_fun_score,

        -- form of the away team
        away_form.form_matches as away_form_matches,
        away_form.avg_goals_scored as away_avg_goals_scored,
        away_form.avg_goals_conceded as away_avg_goals_conceded,
        away_form.avg_shots_on_target_for as away_avg_shots_on_target_for,
        away_form.avg_shots_on_target_against as away_avg_shots_on_target_against,
        away_form.avg_fun_score as away_avg_fun_score,

        -- label, known only after the match
        scores.fun_score
    from scores
    inner join odds on scores.match_id = odds.match_id
    inner join form as home_form
        on scores.match_id = home_form.match_id and home_form.is_home
    inner join form as away_form
        on scores.match_id = away_form.match_id and not away_form.is_home
)

select * from final

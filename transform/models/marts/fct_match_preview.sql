-- What was known before kickoff, one row per match, played or upcoming: the numbers the
-- model uses, for the dashboard to show. The percentiles are only for display: they tell if
-- a number is high compared with the other teams.
{% set averages = [
    'goals_scored', 'goals_conceded', 'shots_on_target_for', 'shots_on_target_against',
    'fun_score',
] %}

with

features as (
    select * from {{ ref('int_pre_match_features') }}
),

form as (
    select
        team_form.match_id,
        team_form.is_home,
        {% for average in averages %}
        -- rounded so that equal averages are ranked as equal
        round(team_form.avg_{{ average }}, 9) as {{ average }},
        {% endfor %}
        -- same seasons as the fun score (ADR 0004); a team with few matches is ranked, but
        -- the others are not ranked against it
        features.season_code in ('{{ var("fun_score_reference_seasons") | join("', '") }}')
        and team_form.form_matches = {{ var('form_window_matches') }} as is_reference
    from {{ ref('int_team_form') }} as team_form
    inner join features on team_form.match_id = features.match_id
),

percentiles as (
    select
        match_id,
        is_home,
        {% for average in averages %}
        case when {{ average }} is not null then {{ reference_percentile(average) }} end
            as {{ average }}_percentile{{ "," if not loop.last }}
        {% endfor %}
    from form
),

final as (
    select
        features.match_id,

        features.home_win_probability,
        features.draw_probability,
        features.away_win_probability,
        features.over_2_5_goals_probability

        {% for side in ['home', 'away'] %}
        , features.{{ side }}_form_matches
        {% for average in averages %}
        , features.{{ side }}_avg_{{ average }}
        , {{ side }}_percentiles.{{ average }}_percentile as {{ side }}_{{ average }}_percentile
        {% endfor %}
        {% endfor %}
    from features
    inner join percentiles as home_percentiles
        on features.match_id = home_percentiles.match_id and home_percentiles.is_home
    inner join percentiles as away_percentiles
        on features.match_id = away_percentiles.match_id and not away_percentiles.is_home
)

select * from final

-- Fun score v1 (ADR 0004): how entertaining each match was, from 0 to 100.
-- The average of four categories, ranked against a frozen set of reference seasons.
with

facts as (
    select
        *,
        season_code in ('{{ var("fun_score_reference_seasons") | join("', '") }}') as is_reference,
        -- a clear leader at half-time, and the gap was never closed to 1 goal or less
        half_time_lead >= 2
        and coalesce(half_time_leader_pre_match_probability, 1) >= 0.35
        and half_time_leader_final_margin >= 2 as is_decided_at_half_time
    from {{ ref('int_match_facts') }}
    -- an awarded match has no half-time score and no shots: it cannot be scored
    where half_time_lead is not null and weaker_side_shots_on_target is not null
),

categories as (
    select
        *,
        {{ reference_percentile('total_goals') }} as action_score,
        (
            {{ reference_percentile('-goal_margin') }}
            + {{ reference_percentile('weaker_side_goals') }}
        ) / 2 as thriller_score,
        {{ reference_percentile('turnaround_goals') }} as twists_score,
        {{ reference_percentile('weaker_side_shots_on_target') }} as openness_score
    from facts
),

averaged as (
    select
        *,
        -- rounded so that equal averages are ranked as equal
        round((action_score + thriller_score + twists_score + openness_score) / 4, 9)
            as category_average
    from categories
),

ranked as (
    select
        *,
        {{ reference_percentile('category_average') }} as fun_score_before_limit
    from averaged
),

final as (
    select
        match_id,
        match_label,
        season_code,
        league_code,
        match_date,
        action_score,
        thriller_score,
        twists_score,
        openness_score,
        fun_score_before_limit,
        case
            when is_decided_at_half_time then least(fun_score_before_limit, 50)
            else fun_score_before_limit
        end as fun_score,
        is_decided_at_half_time and fun_score_before_limit > 50 as is_limited,
        'v1' as fun_score_version
    from ranked
)

select * from final

with
source as (
    select * from {{ source('football_data', 'matches') }}
),

with_file_info as (
    select
        *,
        -- .../<season>/<league>/<snapshot>.csv
        {{ extract_group('filename', '([0-9]{4})[^0-9A-Z][0-9A-Z]+[^0-9A-Z][0-9TZ-]+[.]csv$') }} as season_code,
        {{ extract_group('filename', '[^0-9A-Z]([0-9A-Z]+)[^0-9A-Z][0-9TZ-]+[.]csv$') }} as league_code,
        {{ football_data_snapshot_at() }} as snapshot_at
    from source
),

latest_snapshot as (
    select *
    from with_file_info
    qualify snapshot_at = max(snapshot_at) over (partition by season_code, league_code)
),

final as (

    select
        -- keys
        {{ football_data_match_id() }} as match_id,
        {{ football_data_match_label() }} as match_label,

        -- context
        season_code,
        concat('20', left(season_code, 2), '/', right(season_code, 2)) as season,
        league_code,
        {{ football_data_league_name() }} as league_name,
        {{ parse_day('Date', '%d/%m/%Y') }} as match_date,
        {{ parse_hour('Time') }} as kickoff_time_uk,
        HomeTeam as home_team,
        AwayTeam as away_team,

        -- result
        cast(FTHG as integer) as home_goals,
        cast(FTAG as integer) as away_goals,
        FTR as full_time_result,
        cast(HTHG as integer) as home_goals_half_time,
        cast(HTAG as integer) as away_goals_half_time,
        HTR as half_time_result,

        -- match stats
        cast(HS as integer) as home_shots,
        cast({{ raw_column('AS') }} as integer) as away_shots,
        cast(HST as integer) as home_shots_on_target,
        cast(AST as integer) as away_shots_on_target,
        cast(HC as integer) as home_corners,
        cast(AC as integer) as away_corners,
        cast(HF as integer) as home_fouls,
        cast(AF as integer) as away_fouls,
        cast(HY as integer) as home_yellow_cards,
        cast(AY as integer) as away_yellow_cards,
        cast(HR as integer) as home_red_cards,
        cast(AR as integer) as away_red_cards,

        -- pre-match odds: market average, before closing
        cast(AvgH as {{ type_double() }}) as odds_home_win,
        cast(AvgD as {{ type_double() }}) as odds_draw,
        cast(AvgA as {{ type_double() }}) as odds_away_win,
        cast({{ raw_column('Avg>2.5') }} as {{ type_double() }}) as odds_over_2_5_goals,
        cast({{ raw_column('Avg<2.5') }} as {{ type_double() }}) as odds_under_2_5_goals,

        -- lineage
        snapshot_at

    from latest_snapshot

)

select * from final

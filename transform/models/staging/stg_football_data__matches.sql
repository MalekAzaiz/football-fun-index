with
source as (
    select * from {{ source('football_data', 'matches') }}
),

with_file_info as (
    select
        *,
        regexp_extract(filename, '(\d{4})[/\\](\w+)[/\\]([^/\\]+)\.csv$', 1) as season_code,
        regexp_extract(filename, '(\d{4})[/\\](\w+)[/\\]([^/\\]+)\.csv$', 2) as league_code,
        strptime(
            regexp_extract(filename, '(\d{4})[/\\](\w+)[/\\]([^/\\]+)\.csv$', 3),
            '%Y-%m-%dT%H%M%SZ'
        ) as snapshot_at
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
        md5(concat_ws('|', season_code, league_code, HomeTeam, AwayTeam)) as match_id,
        concat(
            '20', left(season_code, 2), '/', right(season_code, 2), ' ',
            league_code, ' · ', HomeTeam, ' v ', AwayTeam
        ) as match_label,

        -- context
        season_code,
        concat('20', left(season_code, 2), '/', right(season_code, 2)) as season,
        league_code,
        case league_code
            when 'E0' then 'Premier League'
            when 'SP1' then 'La Liga'
            when 'D1' then 'Bundesliga'
            when 'I1' then 'Serie A'
            when 'F1' then 'Ligue 1'
            when 'D1' then 'Bundesliga'
            when 'I1' then 'Serie A'
            when 'F1' then 'Ligue 1'
        end as league_name,
        strptime(Date, '%d/%m/%Y')::date as match_date,
        cast(Time as time) as kickoff_time_uk,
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
        cast("AS" as integer) as away_shots,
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
        cast(AvgH as double) as odds_home_win,
        cast(AvgD as double) as odds_draw,
        cast(AvgA as double) as odds_away_win,
        cast("Avg>2.5" as double) as odds_over_2_5_goals,
        cast("Avg<2.5" as double) as odds_under_2_5_goals,

        -- lineage
        snapshot_at

    from latest_snapshot

)

select * from final

-- Matches announced for the next few days, with their odds. Same names and ids as results.
with

source as (
    select
        *,
        strptime(
            regexp_extract(filename, '([^/\\]+)\.csv$', 1), '%Y-%m-%dT%H%M%SZ'
        ) as snapshot_at
    from {{ source('football_data', 'fixtures') }}
),

-- the latest file first, the leagues after: an older file must never fill a gap
latest_snapshot as (
    select *
    from source
    qualify snapshot_at = max(snapshot_at) over ()
),

dated as (
    select
        *,
        Div as league_code,
        strptime(Date, '%d/%m/%Y')::date as match_date
    from latest_snapshot
    where Div in ('E0', 'SP1', 'D1', 'I1', 'F1')
),

-- the file has no season: a season runs from July to June
with_season as (
    select
        *,
        concat(
            strftime(match_date - interval 6 month, '%y'),
            strftime(match_date + interval 6 month, '%y')
        ) as season_code
    from dated
),

final as (
    select
        {{ football_data_match_id() }} as match_id,
        {{ football_data_match_label() }} as match_label,
        season_code,
        league_code,
        {{ football_data_league_name() }} as league_name,
        match_date,
        cast(Time as time) as kickoff_time_uk,
        HomeTeam as home_team,
        AwayTeam as away_team,

        -- pre-match odds: market average, the same columns as for past matches
        cast(AvgH as double) as odds_home_win,
        cast(AvgD as double) as odds_draw,
        cast(AvgA as double) as odds_away_win,
        cast("Avg>2.5" as double) as odds_over_2_5_goals,
        cast("Avg<2.5" as double) as odds_under_2_5_goals,

        snapshot_at
    from with_season
)

select * from final

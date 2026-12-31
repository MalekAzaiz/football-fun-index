-- Matches announced for the next few days, with their odds. Same names and ids as results.
with

source as (
    select
        *,
        {{ football_data_snapshot_at() }} as snapshot_at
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
        {{ parse_day('Date', '%d/%m/%Y') }} as match_date
    from latest_snapshot
    where Div in ('E0', 'SP1', 'D1', 'I1', 'F1')
),

-- the file has no season: a season runs from July to June
first_year as (
    select
        *,
        extract(year from match_date)
        - case when extract(month from match_date) < 7 then 1 else 0 end as season_first_year
    from dated
),

with_season as (
    select
        *,
        concat(
            right(cast(season_first_year as {{ dbt.type_string() }}), 2),
            right(cast(season_first_year + 1 as {{ dbt.type_string() }}), 2)
        ) as season_code
    from first_year
),

final as (
    select
        {{ football_data_match_id() }} as match_id,
        {{ football_data_match_label() }} as match_label,
        season_code,
        league_code,
        {{ football_data_league_name() }} as league_name,
        match_date,
        {{ parse_hour('Time') }} as kickoff_time_uk,
        HomeTeam as home_team,
        AwayTeam as away_team,

        -- pre-match odds: market average, the same columns as for past matches
        cast(AvgH as {{ type_double() }}) as odds_home_win,
        cast(AvgD as {{ type_double() }}) as odds_draw,
        cast(AvgA as {{ type_double() }}) as odds_away_win,
        cast({{ raw_column('Avg>2.5') }} as {{ type_double() }}) as odds_over_2_5_goals,
        cast({{ raw_column('Avg<2.5') }} as {{ type_double() }}) as odds_under_2_5_goals,

        snapshot_at
    from with_season
)

select * from final

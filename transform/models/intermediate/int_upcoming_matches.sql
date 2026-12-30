-- Fixtures still to be played, as far as the results we have can tell.
with

fixtures as (
    select * from {{ ref('stg_football_data__fixtures') }}
),

matches as (
    select * from {{ ref('stg_football_data__matches') }}
),

last_results as (
    select team, max(match_date) as last_match_date
    from (
        select home_team as team, match_date from matches
        union all
        select away_team as team, match_date from matches
    ) as team_matches
    group by team
),

final as (
    select fixtures.*
    from fixtures
    left join matches on fixtures.match_id = matches.match_id
    left join last_results as home_last on fixtures.home_team = home_last.team
    left join last_results as away_last on fixtures.away_team = away_last.team
    where
        matches.match_id is null
        -- a team has a later result: this fixture was postponed, its date is wrong
        and fixtures.match_date > coalesce(home_last.last_match_date, date '1900-01-01')
        and fixtures.match_date > coalesce(away_last.last_match_date, date '1900-01-01')
)

select * from final

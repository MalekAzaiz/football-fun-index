# transform/

The dbt project: it turns the raw CSV snapshots into clean, tested tables in DuckDB
(layers 2-4: staging, label, features).

## Run it
From anywhere in the repo:

```
uv run poe dbt-debug   # check the project, the profile and the DuckDB connection
uv run poe transform   # dbt build: build every model and run every test
```

Both tasks run dbt from inside `transform/`, so the relative paths below resolve from
here. To run other dbt commands, `cd transform` first, e.g.
`uv run dbt show --inline "select count(*) from {{ source('football_data', 'matches') }}"`.

## How it is set up (ADR 0005)
- `dbt_project.yml` - what to build. Models are views by default; staging models are
  tables, so the raw CSVs are read once per build instead of once per test. Marts are tables
  too: they are what the next layers read.
- `profiles.yml` - where to build it: target `dev` writes to `../data/warehouse.duckdb`.
  The profile is in the repo because it holds no secrets; a fresh clone works as is.
- `models/staging/sources.yml` - the raw input. The source `football_data.matches` is a
  DuckDB `read_csv` over every snapshot in `../data/raw/football_data/*/*/*.csv`: nothing
  is copied, the raw files stay the single source of truth. All columns are text and a
  `filename` column holds the season, league and snapshot; staging types them and keeps
  only the latest snapshot.
- `seeds/team_names.csv` - the official name of each team, for every spelling a source uses.
  When a club is new, the build fails and names it: add its row, then rebuild.

The database file is gitignored: it is rebuilt from the raw files by `poe transform`.

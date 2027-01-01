"""Load the dashboard tables from DuckDB, then filter and rank its matches."""

import os
from pathlib import Path

import duckdb
import pandas as pd

DEFAULT_WAREHOUSE = Path(__file__).resolve().parents[2] / "data" / "warehouse.duckdb"


class WarehouseNotReady(Exception):
    """The database or one of its dashboard tables does not exist yet."""


class WarehouseBusy(Exception):
    """The database cannot be opened now, usually because dbt is writing to it."""


def warehouse_path() -> Path:
    """Return the DuckDB file to read: `WAREHOUSE_PATH`, or the one built by dbt."""
    return Path(os.environ.get("WAREHOUSE_PATH", DEFAULT_WAREHOUSE))


def load_matches(path: Path) -> pd.DataFrame:
    """Read every past match."""
    return _read_table(path, "fct_match_dashboard")


def load_previews(path: Path) -> pd.DataFrame:
    """Read what was known before each match, past or upcoming, by match id."""
    return _read_table(path, "fct_match_preview").set_index("match_id")


def load_team_trends(path: Path) -> pd.DataFrame:
    """Read the matches of each team, with the trend of its fun score."""
    return _read_table(path, "fct_team_fun_trend")


def load_last_run(path: Path) -> pd.Timestamp:
    """Return when the tables were built, in UK time."""
    started = _read_table(path, "fct_last_data_run")["started_at_utc"].iloc[0]
    return started.tz_localize("UTC").tz_convert("Europe/London")


def _read_table(path: Path, table: str) -> pd.DataFrame:
    """Read a whole table, then close the file at once: an open file could block dbt."""
    if not path.is_file():
        raise WarehouseNotReady(f"no database at {path}")
    try:
        with duckdb.connect(str(path), read_only=True) as connection:
            return connection.execute(f"select * from {table}").df()
    except duckdb.CatalogException as error:
        raise WarehouseNotReady(f"no table {table} in {path}") from error
    except duckdb.IOException as error:
        raise WarehouseBusy(f"cannot open {path}") from error


def filter_matches(
    matches: pd.DataFrame,
    league: str | None = None,
    season: str | None = None,
    team: str | None = None,
    opponent: str | None = None,
) -> pd.DataFrame:
    """Keep the matches that fit every given filter. Teams match at home or away."""
    keep = pd.Series(True, index=matches.index)
    if league is not None:
        keep &= matches["league_name"] == league
    if season is not None:
        keep &= matches["season"] == season
    for name in (team, opponent):
        if name is not None:
            keep &= (matches["home_team"] == name) | (matches["away_team"] == name)
    return matches[keep]


def rank_by_fun(matches: pd.DataFrame) -> pd.DataFrame:
    """Sort by fun score, most fun first, and add `rank`. Equal scores share a rank."""
    ranks = matches["fun_score"].rank(method="min", ascending=False).astype(int)
    return matches.assign(rank=ranks).sort_values(
        ["rank", "match_date", "match_id"], ascending=[True, False, True]
    )

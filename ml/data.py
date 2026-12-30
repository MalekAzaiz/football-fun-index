"""Load the training set and the upcoming matches from DuckDB, and split by season."""

import os
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

DEFAULT_WAREHOUSE = Path(__file__).resolve().parents[1] / "data" / "warehouse.duckdb"


@dataclass(frozen=True)
class Split:
    """Learn from some seasons, evaluate on a later one."""

    train_seasons: tuple[str, ...]
    eval_season: str


VALIDATION_SPLITS = (
    Split(("2122",), "2223"),
    Split(("2122", "2223"), "2324"),
    Split(("2122", "2223", "2324"), "2425"),
)
TEST_SPLIT = Split(("2122", "2223", "2324", "2425"), "2526")
# The season still being played: same training seasons as the test, so the same model
CHECK_SPLIT = Split(TEST_SPLIT.train_seasons, "2627")


def warehouse_path() -> Path:
    """Return the DuckDB file to read: `WAREHOUSE_PATH`, or the one built by dbt."""
    return Path(os.environ.get("WAREHOUSE_PATH", DEFAULT_WAREHOUSE))


def load_training_set(path: Path) -> pd.DataFrame:
    """Read `ml_training_set`, always in the same order so that runs are repeatable."""
    with duckdb.connect(str(path), read_only=True) as connection:
        return connection.execute(
            "select * from ml_training_set order by match_date, match_id"
        ).df()


def load_upcoming(path: Path) -> pd.DataFrame:
    """Read the matches to predict: the columns of the training set, without the label."""
    with duckdb.connect(str(path), read_only=True) as connection:
        return connection.execute(
            "select * from ml_upcoming_matches order by match_date, match_id"
        ).df()


def split_matches(matches: pd.DataFrame, split: Split) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the matches to learn from and the matches to evaluate on."""
    train = matches[matches["season_code"].isin(split.train_seasons)]
    evaluation = matches[matches["season_code"] == split.eval_season]
    missing = {*split.train_seasons, split.eval_season} - set(matches["season_code"])
    if missing:
        raise ValueError(f"no matches for seasons {sorted(missing)}")
    if train["match_date"].max() >= evaluation["match_date"].min():
        raise ValueError(f"training matches are not all before season {split.eval_season}")
    return train, evaluation

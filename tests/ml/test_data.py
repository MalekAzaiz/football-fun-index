from pathlib import Path

import duckdb
import pandas as pd
import pytest

from ml.data import (
    CHECK_SPLIT,
    TEST_SPLIT,
    VALIDATION_SPLITS,
    Split,
    load_training_set,
    load_upcoming,
    split_matches,
)
from ml.features import make_features


@pytest.mark.parametrize("split", [*VALIDATION_SPLITS, TEST_SPLIT, CHECK_SPLIT])
def test_training_matches_come_before_the_evaluation(matches: pd.DataFrame, split: Split) -> None:
    train, evaluation = split_matches(matches, split)
    assert train["match_date"].max() < evaluation["match_date"].min()
    assert set(train["season_code"]) == set(split.train_seasons)
    assert set(evaluation["season_code"]) == {split.eval_season}


def test_validation_never_uses_the_test_seasons() -> None:
    used = {
        season
        for split in VALIDATION_SPLITS
        for season in (*split.train_seasons, split.eval_season)
    }
    assert not used & {TEST_SPLIT.eval_season, CHECK_SPLIT.eval_season}


def test_training_on_a_later_season_is_refused(matches: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="not all before"):
        split_matches(matches, Split(("2526",), "2425"))


def test_missing_season_is_refused(matches: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="2021"):
        split_matches(matches, Split(("2021",), "2425"))


def test_load_is_sorted(matches: pd.DataFrame, tmp_path: Path) -> None:
    path = tmp_path / "warehouse.duckdb"
    shuffled = matches.sample(frac=1, random_state=0)
    with duckdb.connect(str(path)) as connection:
        connection.register("shuffled", shuffled)
        connection.execute("create table ml_training_set as select * from shuffled")
    loaded = load_training_set(path)
    assert loaded["match_id"].tolist() == matches["match_id"].tolist()


@pytest.mark.parametrize("count", [3, 0])
def test_upcoming_matches_are_ready_for_the_model(
    matches: pd.DataFrame, tmp_path: Path, count: int
) -> None:
    """An empty table is normal: there is no match on some days."""
    path = tmp_path / "warehouse.duckdb"
    upcoming = matches.drop(columns="fun_score").head(count)
    with duckdb.connect(str(path)) as connection:
        connection.register("upcoming", upcoming)
        connection.execute("create table ml_upcoming_matches as select * from upcoming")
    features = make_features(load_upcoming(path))
    assert len(features) == count
    assert features.dtypes.equals(make_features(matches).dtypes)

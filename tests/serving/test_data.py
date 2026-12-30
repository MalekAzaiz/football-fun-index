"""Loading, filtering and ranking the matches of the dashboard."""

from pathlib import Path

import duckdb
import pandas as pd
import pytest

from serving.dashboard.data import (
    WarehouseBusy,
    WarehouseNotReady,
    filter_matches,
    load_matches,
    load_previews,
    rank_by_fun,
    warehouse_path,
)


@pytest.fixture
def matches(warehouse: Path) -> pd.DataFrame:
    return load_matches(warehouse)


def ids(matches: pd.DataFrame) -> set[str]:
    return set(matches["match_id"])


def test_path_defaults_to_the_repo_warehouse(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WAREHOUSE_PATH", raising=False)
    repo = Path(__file__).resolve().parents[2]
    assert warehouse_path() == repo / "data" / "warehouse.duckdb"


def test_path_can_be_replaced(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("WAREHOUSE_PATH", str(tmp_path / "other.duckdb"))
    assert warehouse_path() == tmp_path / "other.duckdb"


def test_load_leaves_the_file_free_for_writing(warehouse: Path) -> None:
    assert len(load_matches(warehouse)) == 6
    with duckdb.connect(str(warehouse)) as connection:
        connection.execute("create table written_after_loading (id integer)")


def test_missing_file_is_not_created(tmp_path: Path) -> None:
    path = tmp_path / "missing.duckdb"
    with pytest.raises(WarehouseNotReady):
        load_matches(path)
    assert not path.exists()


@pytest.mark.parametrize("load", [load_matches, load_previews])
def test_missing_table(load, tmp_path: Path) -> None:
    path = tmp_path / "empty.duckdb"
    duckdb.connect(str(path)).close()
    with pytest.raises(WarehouseNotReady):
        load(path)


def test_previews_are_found_by_match(warehouse: Path) -> None:
    assert load_previews(warehouse).loc["villa", "home_avg_goals_scored"] == 3.0


def test_locked_file(warehouse: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def locked(*args: object, **kwargs: object) -> None:
        raise duckdb.IOException("file is already open in another process")

    monkeypatch.setattr(duckdb, "connect", locked)
    with pytest.raises(WarehouseBusy):
        load_matches(warehouse)


def test_no_filter_keeps_every_match(matches: pd.DataFrame) -> None:
    assert len(filter_matches(matches)) == 6


def test_team_plays_home_or_away(matches: pd.DataFrame) -> None:
    assert ids(filter_matches(matches, team="Chelsea")) == {"spurs", "tie old", "tie new"}


def test_opponent_in_both_directions(matches: pd.DataFrame) -> None:
    found = filter_matches(matches, team="Chelsea", opponent="Arsenal")
    assert ids(found) == {"tie old", "tie new"}


def test_league_and_season_combine(matches: pd.DataFrame) -> None:
    found = filter_matches(matches, league="La Liga", season="2025/26")
    assert ids(found) == {"draw", "dull"}


def test_equal_scores_share_a_rank() -> None:
    matches = pd.DataFrame(
        {
            "match_id": ["d", "b", "a", "c"],
            "fun_score": [70.0, 80.0, 90.0, 80.0],
            "match_date": pd.to_datetime(["2026-01-01", "2025-01-01", "2024-01-01", "2026-01-01"]),
        }
    )
    ranked = rank_by_fun(matches)
    assert list(ranked["match_id"]) == ["a", "c", "b", "d"]
    assert list(ranked["rank"]) == [1, 2, 2, 4]


def test_ranking_no_match(matches: pd.DataFrame) -> None:
    assert rank_by_fun(matches.iloc[0:0]).empty

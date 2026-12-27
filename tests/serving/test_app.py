"""The two dashboard pages, run by Streamlit's own test tool on an invented database."""

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from serving.dashboard.data import load_matches
from serving.dashboard.explain import explain_score

APP = Path(__file__).resolve().parents[2] / "serving" / "dashboard" / "app.py"
SLOW_FIRST_RUN = 30  # seconds


@pytest.fixture(autouse=True)
def app_reads_test_warehouse(warehouse: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("WAREHOUSE_PATH", str(warehouse))
    st.cache_data.clear()
    yield
    st.cache_data.clear()


def open_app() -> AppTest:
    return AppTest.from_file(str(APP), default_timeout=SLOW_FIRST_RUN).run()


def open_find_match() -> AppTest:
    def page() -> None:
        from serving.dashboard.app import find_match_page

        find_match_page()

    return AppTest.from_function(page, default_timeout=SLOW_FIRST_RUN).run()


def texts(app: AppTest) -> str:
    """Every text on the page, in one string."""
    elements = [*app.title, *app.subheader, *app.markdown, *app.caption, *app.info, *app.error]
    return "\n".join(element.value for element in elements)


def choose(app: AppTest, label: str, value: str) -> AppTest:
    box = next(box for box in app.selectbox if box.label == label)
    return box.select(value).run()


def options(app: AppTest, label: str) -> list[str]:
    return next(box for box in app.selectbox if box.label == label).options


def test_app_opens_on_the_ranking() -> None:
    app = open_app()
    assert not app.exception
    assert app.title[0].value == "Most fun matches"
    table = app.dataframe[0].value
    assert list(table["rank"]) == [1, 2, 2, 4, 5, 6]
    assert table["match_name"].iloc[0] == "Tottenham 3-4 Chelsea"


def test_ranking_restarts_within_the_filters() -> None:
    app = choose(open_app(), "League", "La Liga")
    table = app.dataframe[0].value
    assert list(table["match_name"]) == [
        "Levante 2-4 Barcelona",
        "Sevilla 1-1 Levante",
        "Barcelona 1-0 Sevilla",
    ]
    assert list(table["rank"]) == [1, 2, 3]


def selected(app: AppTest, label: str) -> str | None:
    return next(box for box in app.selectbox if box.label == label).value


def test_choosing_a_league_keeps_the_team() -> None:
    app = choose(open_app(), "Team", "Barcelona")
    app = choose(app, "League", "La Liga")
    assert selected(app, "Team") == "Barcelona"
    assert len(app.dataframe[0].value) == 2


def test_choosing_another_league_drops_a_team_that_is_not_in_it() -> None:
    app = choose(open_app(), "Team", "Barcelona")
    app = choose(app, "League", "Premier League")
    assert not app.exception
    assert selected(app, "Team") is None
    assert len(app.dataframe[0].value) == 3


def test_changing_the_team_keeps_the_season() -> None:
    app = choose(open_find_match(), "Team", "Chelsea")
    app = choose(app, "Season", "2025/26")
    app = choose(app, "Team", "Sevilla")
    assert selected(app, "Season") == "2025/26"


def test_filters_without_any_match() -> None:
    app = choose(open_app(), "Season", "2024/25")
    app = choose(app, "Team", "Sevilla")
    assert not app.exception
    assert not app.dataframe
    assert "No match fits these filters." in texts(app)


def test_find_match_starts_with_a_team() -> None:
    app = open_find_match()
    assert not app.exception
    assert not app.dataframe
    assert "Choose a team to see its matches." in texts(app)


def test_find_match_lists_the_newest_first() -> None:
    app = choose(open_find_match(), "Team", "Chelsea")
    assert list(app.dataframe[0].value["match_name"]) == [
        "Arsenal 2-1 Chelsea",
        "Chelsea 2-1 Arsenal",
        "Tottenham 3-4 Chelsea",
    ]


def test_opponents_are_teams_the_team_played() -> None:
    app = choose(open_find_match(), "Team", "Chelsea")
    assert options(app, "Opponent") == ["Arsenal", "Tottenham"]
    app = choose(app, "Opponent", "Tottenham")
    assert list(app.dataframe[0].value["match_name"]) == ["Tottenham 3-4 Chelsea"]


def test_match_details(warehouse: Path) -> None:
    def details() -> None:
        from serving.dashboard.app import get_matches, show_match

        matches = get_matches()
        show_match(matches[matches["match_id"] == "levante"].iloc[0])

    app = AppTest.from_function(details, default_timeout=SLOW_FIRST_RUN).run()
    assert not app.exception
    assert app.subheader[0].value == "Levante 2-4 Barcelona"
    assert "La Liga, 13 September 2026, half-time 0-2" in texts(app)
    assert app.metric[0].value == "50.0"
    for category, score in {"Action": 95, "Thriller": 59, "Twists": 28, "Openness": 96}.items():
        assert f"{category}: **{score}**" in texts(app)
    matches = load_matches(warehouse)
    levante = matches[matches["match_id"] == "levante"].iloc[0]
    assert explain_score(levante) in texts(app)


def test_missing_database(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("WAREHOUSE_PATH", str(tmp_path / "missing.duckdb"))
    app = open_app()
    assert not app.exception
    assert "uv run poe ingest" in texts(app)
    assert "uv run poe transform" in texts(app)


def test_locked_database(monkeypatch: pytest.MonkeyPatch) -> None:
    def locked(*args: object, **kwargs: object) -> None:
        raise duckdb.IOException("file is already open in another process")

    monkeypatch.setattr(duckdb, "connect", locked)
    app = open_app()
    assert not app.exception
    assert "The database is being updated. Try again in a few seconds." in texts(app)


@pytest.mark.parametrize("open_page", [open_app, open_find_match])
def test_pages_credit_the_source_and_link_the_definition(open_page) -> None:
    page = texts(open_page())
    assert "https://www.football-data.co.uk" in page
    assert "docs/decisions/0004-fun-score-definition.md" in page

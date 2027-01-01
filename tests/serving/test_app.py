"""The dashboard pages, run by Streamlit's own test tool on an invented database."""

import tomllib
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from serving.dashboard import app as dashboard
from serving.dashboard.data import load_matches
from serving.dashboard.explain import explain_score
from serving.dashboard.upcoming import ApiNotReady

APP = Path(__file__).resolve().parents[2] / "serving" / "dashboard" / "app.py"
SLOW_FIRST_RUN = 30  # seconds


@pytest.fixture(autouse=True)
def app_reads_test_warehouse(warehouse: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("WAREHOUSE_PATH", str(warehouse))
    monkeypatch.delenv("APP_COMMIT", raising=False)
    monkeypatch.setattr(dashboard, "load_training_text", lambda url: "Model trained today.")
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


def choose(app: AppTest, label: str, value: str | date) -> AppTest:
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
    form, chances = (element.proto.body for element in app.get("html"))
    assert "Levante: higher than about 42% of teams" in form
    assert "Barcelona 82%" in chances
    assert "3 goals or more: **75%**" in texts(app)


def test_match_without_form_or_odds() -> None:
    def details() -> None:
        from serving.dashboard.app import get_matches, show_match

        matches = get_matches()
        show_match(matches[matches["match_id"] == "spurs"].iloc[0])

    app = AppTest.from_function(details, default_timeout=SLOW_FIRST_RUN).run()
    assert not app.exception
    assert len(app.get("html")) == 1  # the form, but no chances
    assert "Few earlier matches (Tottenham: 0 of 5)" in texts(app)
    assert "No odds for this match." in texts(app)


def test_match_without_preview() -> None:
    def details() -> None:
        from serving.dashboard.app import get_matches, show_match

        matches = get_matches()
        show_match(matches[matches["match_id"] == "dull"].iloc[0])

    app = AppTest.from_function(details, default_timeout=SLOW_FIRST_RUN).run()
    assert not app.exception
    assert not app.get("html")
    assert "No team form for this match yet." in texts(app)


def upcoming_matches() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "match_id": ["villa", "serie a"],
            "league": ["Premier League", "Serie A"],
            "home_team": ["Aston Villa", "Roma"],
            "away_team": ["Liverpool", "Lazio"],
            "kickoff": [pd.Timestamp("2026-12-30 20:15"), pd.NaT],
            "predicted_fun_score": [61.7, 50.0],
            "match_name": ["Aston Villa v Liverpool", "Roma v Lazio"],
            "rank": [1, 2],
        }
    )


def open_upcoming(monkeypatch: pytest.MonkeyPatch, answer: pd.DataFrame | Exception) -> AppTest:
    def load(url: str) -> pd.DataFrame:
        if isinstance(answer, Exception):
            raise answer
        return answer

    def page() -> None:
        from serving.dashboard.app import upcoming_page

        upcoming_page()

    monkeypatch.setattr(dashboard, "load_upcoming", load)
    return AppTest.from_function(page, default_timeout=SLOW_FIRST_RUN).run()


def test_upcoming_matches_are_ranked_and_filtered(monkeypatch: pytest.MonkeyPatch) -> None:
    app = open_upcoming(monkeypatch, upcoming_matches())
    assert not app.exception
    names = ["Aston Villa v Liverpool", "Roma v Lazio"]
    assert list(app.dataframe[0].value["match_name"]) == names
    app = choose(app, "League", "Serie A")
    assert list(app.dataframe[0].value["match_name"]) == names[1:]
    assert list(app.dataframe[0].value["rank"]) == [2]  # the rank among all the matches


def test_footer_shows_the_data_run_and_the_version(monkeypatch: pytest.MonkeyPatch) -> None:
    app = open_app()
    assert ", updated 1 July 2026, 18:01 UK time. " in texts(app)
    version = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"][
        "version"
    ]
    assert f" Version {version}." in texts(app)
    monkeypatch.setenv("APP_COMMIT", "66b299c")
    link = "https://github.com/MalekAzaiz/football-fun-index/tree/66b299c"
    assert f"[Version {version}]({link})." in texts(app.run())


def test_tables_built_before_the_run_date_existed(warehouse: Path) -> None:
    with duckdb.connect(str(warehouse)) as connection:
        connection.execute("drop table fct_last_data_run")
    app = open_app()
    assert not app.exception
    assert "updated" not in texts(app)
    assert "football-data.co.uk). " in texts(app)


def test_training_date_is_shown_if_the_api_gives_it(monkeypatch: pytest.MonkeyPatch) -> None:
    assert "Model trained today." in texts(open_upcoming(monkeypatch, upcoming_matches()))

    def refuse(url: str) -> str:
        raise ApiNotReady("no answer")

    monkeypatch.setattr(dashboard, "load_training_text", refuse)
    st.cache_data.clear()
    app = open_upcoming(monkeypatch, upcoming_matches())
    assert not app.exception
    assert len(app.dataframe[0].value) == 2
    assert "Model trained" not in texts(app)


def test_upcoming_filters_combine(monkeypatch: pytest.MonkeyPatch) -> None:
    app = open_upcoming(monkeypatch, upcoming_matches())
    assert options(app, "Day") == ["Wed 30 Dec"]  # no day for the match without a kickoff time
    app = choose(app, "Day", date(2026, 12, 30))
    assert list(app.dataframe[0].value["match_name"]) == ["Aston Villa v Liverpool"]
    app = choose(app, "Team", "Liverpool")
    assert list(app.dataframe[0].value["match_name"]) == ["Aston Villa v Liverpool"]
    app = choose(app, "Team", "Roma")
    assert not app.exception
    assert "No match fits these filters." in texts(app)


def test_upcoming_teams_follow_the_league(monkeypatch: pytest.MonkeyPatch) -> None:
    app = choose(open_upcoming(monkeypatch, upcoming_matches()), "League", "Serie A")
    assert options(app, "Team") == ["Lazio", "Roma"]


def test_clicked_upcoming_match_shows_form_and_odds(monkeypatch: pytest.MonkeyPatch) -> None:
    # Streamlit's test tool cannot click a table row: this stands for a click on the first
    monkeypatch.setattr(dashboard, "_pick_match", lambda matches, columns, key: matches.iloc[0])
    app = open_upcoming(monkeypatch, upcoming_matches())
    assert not app.exception
    assert app.metric[0].value == "61.7"
    assert "Premier League, 30 December 2026, 20:15 UK time" in texts(app)
    form, chances = (element.proto.body for element in app.get("html"))
    assert "Aston Villa: higher than about 98% of teams" in form
    assert "Liverpool 38%" in chances
    assert "Few earlier matches (Liverpool: 4 of 5)" in texts(app)


def test_upcoming_match_without_time_or_form(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dashboard, "_pick_match", lambda matches, columns, key: matches.iloc[1])
    app = open_upcoming(monkeypatch, upcoming_matches())
    assert not app.exception
    assert "Serie A, kickoff time not known yet" in texts(app)
    assert "No team form for this match yet." in texts(app)


def test_no_upcoming_match(monkeypatch: pytest.MonkeyPatch) -> None:
    app = open_upcoming(monkeypatch, upcoming_matches().iloc[0:0])
    assert not app.exception
    assert "No upcoming match for now." in texts(app)


def test_api_off(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    app = open_upcoming(monkeypatch, ApiNotReady("Run `uv run poe api`."))
    assert not app.exception
    assert "Please try again" in app.error[0].value
    assert "uv run" not in texts(app)
    assert "uv run poe api" in caplog.text


def test_missing_database(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("WAREHOUSE_PATH", str(tmp_path / "missing.duckdb"))
    app = open_app()
    assert not app.exception
    assert "The data is not ready yet." in texts(app)
    assert "uv run" not in texts(app)
    assert "uv run poe transform" in caplog.text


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

"""Asking the API for the upcoming matches. No real call: `requests.get` is replaced."""

from datetime import UTC, date, datetime

import pandas as pd
import pytest
import requests

from serving.api.schemas import Prediction, ServedModel
from serving.dashboard.upcoming import (
    ApiNotReady,
    api_url,
    filter_upcoming,
    load_training_text,
    load_upcoming,
)

URL = "http://api.test"


def answer(
    monkeypatch: pytest.MonkeyPatch, content: str, status: int = 200, path: str = "/upcoming"
) -> None:
    def get(url: str, **options: object) -> requests.Response:
        assert url == f"{URL}{path}"
        response = requests.Response()
        response.status_code = status
        response._content = content.encode()
        return response

    monkeypatch.setattr(requests, "get", get)


def prediction(match_id: str, kickoff: str | None, fun: float) -> str:
    """Write a match as the API does, so a change of its format breaks these tests."""
    return Prediction(
        match_id=match_id,
        league="Premier League",
        home_team="Aston Villa",
        away_team="Liverpool",
        kickoff=kickoff and datetime.fromisoformat(kickoff),
        predicted_fun_score=fun,
    ).model_dump_json()


def test_matches_have_a_name_a_rank_and_a_uk_kickoff(monkeypatch: pytest.MonkeyPatch) -> None:
    winter = prediction("winter", "2026-12-30T20:15:00+00:00", 61.7)
    summer = prediction("summer", "2027-08-14T15:00:00+01:00", 50.0)
    no_time = prediction("no time", None, 50.0)
    answer(monkeypatch, f"[{winter}, {summer}, {no_time}]")
    matches = load_upcoming(URL)
    assert list(matches["match_id"]) == ["winter", "summer", "no time"]
    assert list(matches["rank"]) == [1, 2, 2]
    assert matches["match_name"].iloc[0] == "Aston Villa v Liverpool"
    assert matches["kickoff"].iloc[0] == pd.Timestamp("2026-12-30 20:15")
    assert matches["kickoff"].iloc[1] == pd.Timestamp("2027-08-14 15:00")
    assert pd.isna(matches["kickoff"].iloc[2])


def test_no_match(monkeypatch: pytest.MonkeyPatch) -> None:
    answer(monkeypatch, "[]")
    matches = load_upcoming(URL)
    assert matches.empty
    assert "rank" in matches


def test_api_without_model_says_why(monkeypatch: pytest.MonkeyPatch) -> None:
    answer(monkeypatch, '{"detail": "No model yet."}', status=503)
    with pytest.raises(ApiNotReady, match="No model yet"):
        load_upcoming(URL)


@pytest.mark.parametrize(
    ("content", "status"), [("not found", 404), ("<html>", 200), ("<html>", 503), ("{}", 503)]
)
def test_another_program_answers(
    monkeypatch: pytest.MonkeyPatch, content: str, status: int
) -> None:
    answer(monkeypatch, content, status)
    with pytest.raises(ApiNotReady, match="uv run poe api"):
        load_upcoming(URL)


def test_api_off(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(url: str, **options: object) -> None:
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(requests, "get", refuse)
    with pytest.raises(ApiNotReady, match="uv run poe api"):
        load_upcoming(URL)


def test_address_can_be_replaced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("API_URL", raising=False)
    assert api_url() == "http://127.0.0.1:8000"
    monkeypatch.setenv("API_URL", "http://api:8000/")
    assert api_url() == "http://api:8000"


SATURDAY, SUNDAY = date(2027, 1, 2), date(2027, 1, 3)


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        ({}, ["brest", "lille", "villa", "no time"]),
        ({"league": "Ligue 1"}, ["brest", "lille"]),
        ({"day": SATURDAY}, ["brest", "villa"]),
        ({"team": "Marseille"}, ["brest"]),  # away
        ({"team": "Lille"}, ["lille"]),  # home
        ({"league": "Ligue 1", "day": SATURDAY, "team": "Brest"}, ["brest"]),
        ({"day": SUNDAY, "team": "Brest"}, []),
    ],
)
def test_filters(filters: dict[str, object], expected: list[str]) -> None:
    matches = pd.DataFrame(
        {
            "match_id": ["brest", "lille", "villa", "no time"],
            "league": ["Ligue 1", "Ligue 1", "Premier League", "Serie A"],
            "home_team": ["Brest", "Lille", "Aston Villa", "Roma"],
            "away_team": ["Marseille", "Strasbourg", "Liverpool", "Lazio"],
            # late on Saturday is still Saturday
            "kickoff": pd.to_datetime(
                ["2027-01-02 23:59", "2027-01-03 00:00", "2027-01-02 12:30", None]
            ),
        }
    )
    assert list(filter_upcoming(matches, **filters)["match_id"]) == expected


def test_training_text_uses_the_uk_day(monkeypatch: pytest.MonkeyPatch) -> None:
    model = ServedModel(
        version="3",
        trained_at=datetime(2026, 6, 30, 23, 30, tzinfo=UTC),  # already 1 July in the UK
        matches=9671,
        last_match_date=date(2026, 6, 28),
    )
    answer(monkeypatch, model.model_dump_json(), path="/model")
    assert load_training_text(URL) == "Model trained 1 July 2026 on 9,671 matches."


@pytest.mark.parametrize(("content", "status"), [("not found", 404), ("[]", 200), ("{}", 200)])
def test_no_training_date(monkeypatch: pytest.MonkeyPatch, content: str, status: int) -> None:
    answer(monkeypatch, content, status, path="/model")
    with pytest.raises(ApiNotReady):
        load_training_text(URL)

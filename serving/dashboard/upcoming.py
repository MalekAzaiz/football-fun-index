"""Ask the prediction API for the upcoming matches (ADR 0010)."""

import os
from datetime import date

import pandas as pd
import requests

# not "localhost": Windows first tries its IPv6 address, which costs two seconds per call
DEFAULT_API_URL = "http://127.0.0.1:8000"
TIMEOUT = (5, 30)  # seconds to connect, then to answer: the first request loads the model
COLUMNS = ["match_id", "league", "home_team", "away_team", "kickoff", "predicted_fun_score"]


class ApiNotReady(Exception):
    """The API gives no predictions. The message is for the log: it says what to do."""


def api_url() -> str:
    """Return the address of the API: `API_URL`, or this computer."""
    return os.environ.get("API_URL", DEFAULT_API_URL).rstrip("/")


def load_upcoming(url: str) -> pd.DataFrame:
    """Return the matches still to come, the most fun first, with their rank and UK kickoff."""
    try:
        response = requests.get(f"{url}/upcoming", timeout=TIMEOUT)
        if response.status_code == 503:  # the API runs, but misses its model or its data
            raise ApiNotReady(response.json()["detail"])
        response.raise_for_status()
        matches = pd.DataFrame(response.json(), columns=COLUMNS)
    except (requests.RequestException, KeyError, ValueError) as error:
        raise ApiNotReady(
            "The prediction API does not answer. Run `uv run poe api` in another terminal, "
            "then reload this page."
        ) from error

    kickoff = pd.to_datetime(matches["kickoff"], utc=True)
    ranks = matches["predicted_fun_score"].rank(method="min", ascending=False)
    return matches.assign(
        # Streamlit would move a time zone to the one of the browser: keep plain UK time
        kickoff=kickoff.dt.tz_convert("Europe/London").dt.tz_localize(None),
        match_name=matches["home_team"] + " v " + matches["away_team"],
        rank=ranks.astype(int),
    )


def load_training_text(url: str) -> str:
    """Say when the model that makes the predictions was trained, and on how many matches."""
    try:
        response = requests.get(f"{url}/model", timeout=TIMEOUT)
        response.raise_for_status()
        model = response.json()
        trained = pd.Timestamp(model["trained_at"]).tz_convert("Europe/London")
        return f"Model trained {trained.day} {trained:%B %Y} on {model['matches']:,} matches."
    except (requests.RequestException, KeyError, TypeError, ValueError) as error:
        raise ApiNotReady("The prediction API does not say when its model was trained.") from error


def filter_upcoming(
    matches: pd.DataFrame,
    league: str | None = None,
    day: date | None = None,
    team: str | None = None,
) -> pd.DataFrame:
    """Keep the matches that fit every given filter. Ranks do not change.

    A match without a known kickoff has no day.
    """
    keep = pd.Series(True, index=matches.index)
    if league is not None:
        keep &= matches["league"] == league
    if day is not None:
        keep &= matches["kickoff"].dt.date == day
    if team is not None:
        keep &= (matches["home_team"] == team) | (matches["away_team"] == team)
    return matches[keep]

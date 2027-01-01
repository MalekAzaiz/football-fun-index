"""The API on an invented warehouse, with a simple fake model."""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from functools import lru_cache
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from ml.features import NUMERIC_FEATURES
from ml.tracking import Training
from serving.api import main

# id, UK date and time, chance of 3 goals or more: the fake model turns it into the score
MATCHES = [
    ("winter", "2026-12-30", "20:00", 0.5),
    ("summer", "2027-08-14", "15:00", 0.7),
    ("no time", "2027-01-02", None, 0.6),
]
BEFORE_ALL = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)


class FakeModel:
    def predict(self, features: pd.DataFrame) -> np.ndarray:
        assert len(features) > 0  # like scikit-learn, which refuses an empty table
        return features["over_2_5_goals_probability"].to_numpy() * 100


def write_warehouse(path: Path, matches: list[tuple]) -> None:
    features = pd.DataFrame({name: [0.5] * len(MATCHES) for name in NUMERIC_FEATURES})
    features["match_id"] = [match[0] for match in MATCHES]
    features["match_date"] = pd.to_datetime([match[1] for match in MATCHES])
    features["league_code"] = "E0"
    features["over_2_5_goals_probability"] = [match[3] for match in MATCHES]
    shown = pd.DataFrame(MATCHES, columns=["match_id", "day", "uk_time", "chance"])
    kept = [match[0] for match in matches]
    with duckdb.connect(str(path)) as connection:
        connection.register("features", features[features["match_id"].isin(kept)])
        connection.register("shown", shown[shown["match_id"].isin(kept)])
        connection.execute("create table ml_upcoming_matches as select * from features")
        connection.execute(
            """create table fct_upcoming_matches as select match_id,
            'Premier League' as league_name, 'Home' as home_team, 'Away' as away_team,
            cast(day as date) as match_date, cast(uk_time as time) as kickoff_time_uk
            from shown"""
        )


@pytest.fixture
def path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "warehouse.duckdb"
    monkeypatch.setenv("WAREHOUSE_PATH", str(path))
    return path


@pytest.fixture
def client() -> Iterator[TestClient]:
    main.app.dependency_overrides = {
        main.get_model: FakeModel,
        main.get_now: lambda: BEFORE_ALL,
    }
    yield TestClient(main.app)
    main.app.dependency_overrides = {}


def upcoming_ids(client: TestClient, now: datetime) -> list[str]:
    main.app.dependency_overrides[main.get_now] = lambda: now
    return [match["match_id"] for match in client.get("/upcoming").json()]


def test_upcoming_is_ranked_by_predicted_fun(path: Path, client: TestClient) -> None:
    write_warehouse(path, MATCHES)
    answer = client.get("/upcoming")
    assert answer.status_code == 200
    assert [(m["match_id"], m["predicted_fun_score"]) for m in answer.json()] == [
        ("summer", 70.0),
        ("no time", 60.0),
        ("winter", 50.0),
    ]


def test_matches_are_hidden_at_kickoff_in_winter_and_summer(path: Path, client: TestClient) -> None:
    write_warehouse(path, MATCHES)
    assert "winter" in upcoming_ids(client, datetime(2026, 12, 30, 19, 59, tzinfo=UTC))
    assert "winter" not in upcoming_ids(client, datetime(2026, 12, 30, 20, 0, tzinfo=UTC))
    # 15:00 in the UK is 14:00 UTC in summer
    assert "summer" in upcoming_ids(client, datetime(2027, 8, 14, 13, 59, tzinfo=UTC))
    assert "summer" not in upcoming_ids(client, datetime(2027, 8, 14, 14, 0, tzinfo=UTC))


def test_predict_one_match(path: Path, client: TestClient) -> None:
    write_warehouse(path, MATCHES)
    assert client.get("/predict/winter").json() == {
        "match_id": "winter",
        "league": "Premier League",
        "home_team": "Home",
        "away_team": "Away",
        "kickoff": "2026-12-30T20:00:00Z",
        "predicted_fun_score": 50.0,
    }
    assert client.get("/predict/no time").json()["kickoff"] is None
    assert client.get("/predict/unknown").status_code == 404


def test_scores_stay_on_the_scale(path: Path, client: TestClient) -> None:
    class Extreme:
        def predict(self, features: pd.DataFrame) -> np.ndarray:
            return np.array([-5.0, 50.0, 130.0])

    write_warehouse(path, MATCHES)
    main.app.dependency_overrides[main.get_model] = Extreme
    scores = [match["predicted_fun_score"] for match in client.get("/upcoming").json()]
    assert scores == [100.0, 50.0, 0.0]


def test_no_upcoming_match_is_an_empty_list(path: Path, client: TestClient) -> None:
    write_warehouse(path, [])
    answer = client.get("/upcoming")
    assert (answer.status_code, answer.json()) == (200, [])


def test_a_new_version_is_served_without_a_restart(
    path: Path, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Constant:
        def __init__(self, score: float) -> None:
            self.score = score

        def predict(self, features: pd.DataFrame) -> np.ndarray:
            return np.full(len(features), self.score)

    loaded = []

    def load(folder: Path, version: str) -> Constant:
        loaded.append(version)
        return Constant(float(version) * 10)

    write_warehouse(path, MATCHES)
    del main.app.dependency_overrides[main.get_model]
    monkeypatch.setattr(main, "load_once", lru_cache(maxsize=1)(load))
    for served, score in (("1", 10.0), ("1", 10.0), ("2", 20.0), ("1", 10.0)):
        monkeypatch.setattr(main, "served_version", lambda folder, served=served: served)
        assert client.get("/predict/winter").json()["predicted_fun_score"] == score
    assert loaded == ["1", "2", "1"]  # an unchanged version is not loaded again


def test_missing_warehouse_or_model_is_a_503(
    path: Path, client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    answer = client.get("/upcoming")
    assert answer.status_code == 503
    assert "The data is not ready" in answer.json()["detail"]
    assert "uv run" not in answer.text
    assert "poe transform" in caplog.text

    del main.app.dependency_overrides[main.get_model]
    answer = client.get("/upcoming")
    assert answer.status_code == 503
    assert "No model yet" in answer.json()["detail"]
    assert "poe fit" in caplog.text
    assert not (path.parent / "mlflow").exists()


def test_model_says_when_it_was_trained(path: Path, client: TestClient) -> None:
    assert client.get("/model").status_code == 503  # no model saved yet
    main.app.dependency_overrides[main.get_training] = lambda: Training(
        version="3",
        trained_at=datetime(2027, 1, 5, 7, 2, tzinfo=UTC),
        matches=9700,
        last_match_date=date(2027, 1, 4),
    )
    assert client.get("/model").json() == {
        "version": "3",
        "trained_at": "2027-01-05T07:02:00Z",
        "matches": 9700,
        "last_match_date": "2027-01-04",
    }

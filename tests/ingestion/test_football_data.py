"""Tests for the football-data.co.uk ingestion. The network is replaced by a fake session."""

from pathlib import Path

import pytest
import requests

from ingestion import football_data

CSV_BODY = b"\xef\xbb\xbfDiv,Date,HomeTeam,AwayTeam,FTHG,FTAG\nE0,15/08/2025,A,B,1,0\n"


class FakeResponse:
    """Minimal stand-in for `requests.Response`."""

    def __init__(self, status_code: int, content: bytes = b"") -> None:
        self.status_code = status_code
        self.content = content

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    """Returns the queued outcomes in order (a response or an exception) and logs calls."""

    def __init__(self, outcomes: list[FakeResponse | Exception]) -> None:
        self.outcomes = list(outcomes)
        self.calls: list[str] = []

    def get(self, url: str, timeout: float) -> FakeResponse:
        self.calls.append(url)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Make backoff and politeness delays instant; record the requested waits."""
    waits: list[float] = []
    monkeypatch.setattr(football_data.time, "sleep", waits.append)
    return waits


def test_csv_url() -> None:
    assert football_data.csv_url("2122", "E0") == "https://football-data.co.uk/mmz4281/2122/E0.csv"


def test_existing_file_is_skipped_without_http_call(tmp_path: Path) -> None:
    dest = tmp_path / "E0.csv"
    dest.write_bytes(b"already here")
    session = FakeSession([])

    assert football_data.download_file(session, "http://x/E0.csv", dest) is False
    assert session.calls == []
    assert dest.read_bytes() == b"already here"


def test_retries_on_server_error_then_succeeds(tmp_path: Path, no_sleep: list[float]) -> None:
    session = FakeSession([FakeResponse(503), FakeResponse(200, CSV_BODY)])
    dest = tmp_path / "E0.csv"

    assert football_data.download_file(session, "http://x/E0.csv", dest) is True
    assert len(session.calls) == 2
    assert no_sleep == [1.0]
    assert dest.read_bytes() == CSV_BODY


def test_retries_on_connection_error(tmp_path: Path) -> None:
    session = FakeSession([requests.ConnectionError("down"), FakeResponse(200, CSV_BODY)])

    assert football_data.download_file(session, "http://x/E0.csv", tmp_path / "E0.csv")
    assert len(session.calls) == 2


def test_gives_up_after_max_attempts_and_writes_nothing(
    tmp_path: Path, no_sleep: list[float]
) -> None:
    session = FakeSession([FakeResponse(500)] * football_data.MAX_ATTEMPTS)
    dest = tmp_path / "E0.csv"

    with pytest.raises(RuntimeError, match="after 4 attempts"):
        football_data.download_file(session, "http://x/E0.csv", dest)
    assert no_sleep == [1.0, 2.0, 4.0]  # exponential backoff
    assert list(tmp_path.iterdir()) == []  # no file, no leftover .tmp


def test_client_error_is_not_retried(tmp_path: Path) -> None:
    session = FakeSession([FakeResponse(404)])

    with pytest.raises(requests.HTTPError):
        football_data.download_file(session, "http://x/E0.csv", tmp_path / "E0.csv")
    assert len(session.calls) == 1


def test_non_csv_body_is_rejected(tmp_path: Path) -> None:
    session = FakeSession([FakeResponse(200, b"<html>Not found</html>")])

    with pytest.raises(ValueError, match="did not return a match CSV"):
        football_data.download_file(session, "http://x/E0.csv", tmp_path / "E0.csv")
    assert list(tmp_path.iterdir()) == []


def test_ingest_is_idempotent(tmp_path: Path) -> None:
    seasons, leagues = ["2122", "2223"], ["E0", "D1"]
    session = FakeSession([FakeResponse(200, CSV_BODY)] * 4)

    first = football_data.ingest(tmp_path, seasons, leagues, session)
    assert first == football_data.IngestResult(downloaded=4, skipped=0)
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.csv")) == [
        "2122/D1.csv",
        "2122/E0.csv",
        "2223/D1.csv",
        "2223/E0.csv",
    ]

    second = football_data.ingest(tmp_path, seasons, leagues, FakeSession([]))
    assert second == football_data.IngestResult(downloaded=0, skipped=4)

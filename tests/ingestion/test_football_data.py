"""Tests for the football-data.co.uk ingestion. The network is replaced by a fake session."""

from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
import requests

from ingestion import football_data

CSV_BODY = b"\xef\xbb\xbfDiv,Date,HomeTeam,AwayTeam,FTHG,FTAG\nE0,15/08/2025,A,B,1,0\n"
CSV_BODY_UPDATED = CSV_BODY + b"E0,16/08/2025,C,D,2,2\n"
NOW = datetime(2026, 10, 24, 15, 30, 0, tzinfo=UTC)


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


def test_snapshot_name_is_utc_and_windows_safe() -> None:
    paris_summer = timezone(timedelta(hours=2))
    local = datetime(2026, 10, 24, 17, 30, 0, tzinfo=paris_summer)

    assert football_data.snapshot_name(local) == "2026-10-24T153000Z.csv"


def test_latest_snapshot_picks_newest_and_ignores_tmp(tmp_path: Path) -> None:
    assert football_data.latest_snapshot(tmp_path) is None
    for name in ["2026-10-20T090000Z.csv", "2026-10-24T153000Z.csv", "2026-10-25T000000Z.csv.tmp"]:
        (tmp_path / name).write_bytes(b"x")

    assert football_data.latest_snapshot(tmp_path) == tmp_path / "2026-10-24T153000Z.csv"


def test_first_download_saves_a_snapshot(tmp_path: Path) -> None:
    session = FakeSession([FakeResponse(200, CSV_BODY)])

    assert football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW) is True
    assert (tmp_path / "2026-10-24T153000Z.csv").read_bytes() == CSV_BODY


def test_identical_content_saves_nothing(tmp_path: Path) -> None:
    (tmp_path / "2026-10-20T090000Z.csv").write_bytes(CSV_BODY)
    session = FakeSession([FakeResponse(200, CSV_BODY)])

    assert football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW) is False
    assert [p.name for p in tmp_path.iterdir()] == ["2026-10-20T090000Z.csv"]


def test_changed_content_adds_a_snapshot_and_keeps_the_old_one(tmp_path: Path) -> None:
    old = tmp_path / "2026-10-20T090000Z.csv"
    old.write_bytes(CSV_BODY)
    session = FakeSession([FakeResponse(200, CSV_BODY_UPDATED)])

    assert football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW) is True
    assert old.read_bytes() == CSV_BODY  # raw is never modified
    assert (tmp_path / "2026-10-24T153000Z.csv").read_bytes() == CSV_BODY_UPDATED


def test_existing_snapshot_is_never_overwritten(tmp_path: Path) -> None:
    (tmp_path / "2026-10-24T153000Z.csv").write_bytes(CSV_BODY)
    session = FakeSession([FakeResponse(200, CSV_BODY_UPDATED)])

    with pytest.raises(FileExistsError):
        football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW)
    assert (tmp_path / "2026-10-24T153000Z.csv").read_bytes() == CSV_BODY


def test_retries_on_server_error_then_succeeds(tmp_path: Path, no_sleep: list[float]) -> None:
    session = FakeSession([FakeResponse(503), FakeResponse(200, CSV_BODY)])

    assert football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW) is True
    assert len(session.calls) == 2
    assert no_sleep == [1.0]
    assert (tmp_path / "2026-10-24T153000Z.csv").read_bytes() == CSV_BODY


def test_retries_on_connection_error(tmp_path: Path) -> None:
    session = FakeSession([requests.ConnectionError("down"), FakeResponse(200, CSV_BODY)])

    assert football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW)
    assert len(session.calls) == 2


def test_gives_up_after_max_attempts_and_writes_nothing(
    tmp_path: Path, no_sleep: list[float]
) -> None:
    session = FakeSession([FakeResponse(500)] * football_data.MAX_ATTEMPTS)

    with pytest.raises(RuntimeError, match="after 4 attempts"):
        football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW)
    assert no_sleep == [1.0, 2.0, 4.0]  # exponential backoff
    assert list(tmp_path.iterdir()) == []  # no file, no leftover .tmp


def test_client_error_is_not_retried(tmp_path: Path) -> None:
    session = FakeSession([FakeResponse(404)])

    with pytest.raises(requests.HTTPError):
        football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW)
    assert len(session.calls) == 1


def test_non_csv_body_is_rejected(tmp_path: Path) -> None:
    session = FakeSession([FakeResponse(200, b"<html>Not found</html>")])

    with pytest.raises(ValueError, match="did not return a match CSV"):
        football_data.save_snapshot(session, "http://x/E0.csv", tmp_path, NOW)
    assert list(tmp_path.iterdir()) == []


def test_ingest_is_idempotent(tmp_path: Path) -> None:
    seasons, leagues = ["2122", "2223"], ["E0", "D1"]
    session = FakeSession([FakeResponse(200, CSV_BODY)] * 4)

    first = football_data.ingest(tmp_path, seasons, leagues, session, now=NOW)
    assert first == football_data.IngestResult(saved=4, unchanged=0, skipped=0)
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.csv")) == [
        "2122/D1/2026-10-24T153000Z.csv",
        "2122/E0/2026-10-24T153000Z.csv",
        "2223/D1/2026-10-24T153000Z.csv",
        "2223/E0/2026-10-24T153000Z.csv",
    ]

    # Closed seasons with a snapshot: no HTTP call at all.
    later = NOW + timedelta(days=1)
    second = football_data.ingest(tmp_path, seasons, leagues, FakeSession([]), now=later)
    assert second == football_data.IngestResult(saved=0, unchanged=0, skipped=4)


def test_ingest_refreshes_open_seasons_only(tmp_path: Path) -> None:
    seasons, leagues, open_seasons = ["2122", "2627"], ["E0"], frozenset({"2627"})
    football_data.ingest(
        tmp_path,
        seasons,
        leagues,
        FakeSession([FakeResponse(200, CSV_BODY)] * 2),
        open_seasons,
        NOW,
    )

    # Open season unchanged: one request, nothing saved; closed season: no request.
    session = FakeSession([FakeResponse(200, CSV_BODY)])
    result = football_data.ingest(
        tmp_path, seasons, leagues, session, open_seasons, NOW + timedelta(days=1)
    )
    assert result == football_data.IngestResult(saved=0, unchanged=1, skipped=1)
    assert session.calls == [football_data.csv_url("2627", "E0")]

    # Open season changed after the weekend: a second snapshot next to the first.
    session = FakeSession([FakeResponse(200, CSV_BODY_UPDATED)])
    result = football_data.ingest(
        tmp_path, seasons, leagues, session, open_seasons, NOW + timedelta(days=2)
    )
    assert result == football_data.IngestResult(saved=1, unchanged=0, skipped=1)
    assert [p.name for p in sorted((tmp_path / "2627" / "E0").iterdir())] == [
        "2026-10-24T153000Z.csv",
        "2026-10-26T153000Z.csv",
    ]


def test_fixtures_are_saved_only_when_they_change(tmp_path: Path) -> None:
    bodies = [CSV_BODY, CSV_BODY, CSV_BODY_UPDATED]
    session = FakeSession([FakeResponse(200, body) for body in bodies])

    saved = [
        football_data.ingest_fixtures(tmp_path, session, NOW + timedelta(days=day))
        for day in range(3)
    ]
    assert saved == [True, False, True]
    assert session.calls == [football_data.FIXTURES_URL] * 3
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.csv")) == [
        "fixtures/2026-10-24T153000Z.csv",
        "fixtures/2026-10-26T153000Z.csv",
    ]


def test_fixtures_error_page_is_refused(tmp_path: Path) -> None:
    session = FakeSession([FakeResponse(200, b"<html>Not found</html>")])

    with pytest.raises(ValueError, match="did not return a match CSV"):
        football_data.ingest_fixtures(tmp_path, session, NOW)
    assert list(tmp_path.iterdir()) == []


def test_open_seasons_are_in_scope() -> None:
    assert set(football_data.SEASONS) >= football_data.OPEN_SEASONS

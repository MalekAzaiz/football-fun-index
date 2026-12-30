"""Download match results, stats and odds from football-data.co.uk.

Each download is saved unchanged as a dated snapshot,
`data/raw/football_data/<season>/<league>/<YYYY-MM-DDTHHMMSSZ>.csv` (UTC), and only if
its content differs from the latest snapshot. Raw files are never overwritten (ADR 0003).

Closed seasons are skipped without any request once a snapshot exists. Seasons in
OPEN_SEASONS are downloaded on every run and compared. Choosing the latest snapshot is
dbt's job, not ingestion's.

The matches of the next few days come from one more file, saved the same way in
`data/raw/football_data/fixtures/` (ADR 0008).
"""

import argparse
import logging
import os
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

BASE_URL = os.getenv("FOOTBALL_DATA_BASE_URL") or "https://football-data.co.uk/mmz4281"
FIXTURES_URL = os.getenv("FOOTBALL_DATA_FIXTURES_URL") or "https://football-data.co.uk/fixtures.csv"
RAW_DIR = Path(
    os.getenv("FOOTBALL_DATA_RAW_DIR")
    or Path(__file__).resolve().parents[1] / "data" / "raw" / "football_data"
)
# football-data.co.uk league codes for the European big 5.
LEAGUES = {
    "E0": "Premier League",
    "SP1": "La Liga",
    "D1": "Bundesliga",
    "I1": "Serie A",
    "F1": "Ligue 1",
}
# Season codes as used in the source URLs: "2122" is 2021/22.
SEASONS = ["2122", "2223", "2324", "2425", "2526", "2627"]
# Seasons still being played: their file changes, so they are re-downloaded every run.
# Remove a season from here once it is finished.
OPEN_SEASONS: frozenset[str] = frozenset({"2627"})

MAX_ATTEMPTS = 4
BACKOFF_SECONDS = 1.0  # waits 1 s, 2 s, 4 s between attempts
DELAY_BETWEEN_CALLS_SECONDS = 1.0
TIMEOUT_SECONDS = 30
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class IngestResult:
    """What a run did per league season.

    saved: new snapshot written; unchanged: downloaded but identical to the latest
    snapshot; skipped: closed season already on disk, no request made.
    """

    saved: int
    unchanged: int
    skipped: int


def csv_url(season: str, league: str) -> str:
    """Return the download URL of one league season."""
    return f"{BASE_URL}/{season}/{league}.csv"


def fetch_with_retry(session: requests.Session, url: str) -> bytes:
    """GET `url` and return the body, retrying transient failures with backoff.

    Connection errors, timeouts, 429 and 5xx are retried up to MAX_ATTEMPTS times.
    Other HTTP errors (e.g. 404) are raised at once: retrying would not help.
    """
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = session.get(url, timeout=TIMEOUT_SECONDS)
        except (requests.ConnectionError, requests.Timeout) as error:
            failure = f"{type(error).__name__}"
        else:
            if response.status_code not in RETRYABLE_STATUS:
                response.raise_for_status()
                return response.content
            failure = f"HTTP {response.status_code}"

        if attempt == MAX_ATTEMPTS:
            raise RuntimeError(f"giving up on {url} after {attempt} attempts ({failure})")
        wait = BACKOFF_SECONDS * 2 ** (attempt - 1)
        logger.warning("%s on %s, retrying in %.0f s", failure, url, wait)
        time.sleep(wait)
    raise AssertionError("unreachable")


def is_match_csv(content: bytes) -> bool:
    """Return True if `content` looks like a football-data.co.uk match file.

    Guards against saving an HTML error page served with status 200.
    """
    return content.removeprefix(b"\xef\xbb\xbf").startswith(b"Div,")


def snapshot_name(now: datetime) -> str:
    """Return the file name of a snapshot taken at `now`, e.g. `2026-10-24T153000Z.csv`.

    UTC avoids daylight-saving ambiguity; no colons keeps it valid on Windows; the format
    sorts as plain text, so the newest snapshot is the last name.
    """
    return now.astimezone(UTC).strftime("%Y-%m-%dT%H%M%SZ") + ".csv"


def latest_snapshot(folder: Path) -> Path | None:
    """Return the newest snapshot in `folder`, or None if there is none.

    Leftover `.csv.tmp` files from an interrupted run do not match and are ignored.
    """
    snapshots = sorted(folder.glob("*.csv"))
    return snapshots[-1] if snapshots else None


def save_snapshot(session: requests.Session, url: str, folder: Path, now: datetime) -> bool:
    """Download `url` and save it in `folder` as a new snapshot if its content changed.

    The body is written to a temporary file and then renamed, so an interrupted run
    never leaves a partial snapshot. Returns True if a snapshot was saved, False if the
    download was identical to the latest snapshot.
    """
    content = fetch_with_retry(session, url)
    if not is_match_csv(content):
        raise ValueError(f"{url} did not return a match CSV")

    latest = latest_snapshot(folder)
    if latest is not None and latest.read_bytes() == content:
        logger.debug("unchanged %s (same as %s)", url, latest.name)
        return False

    dest = folder / snapshot_name(now)
    if dest.exists():  # raw files are never overwritten
        raise FileExistsError(f"{dest} already exists with different content")
    folder.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_bytes(content)
    tmp.replace(dest)
    logger.info("saved %s (%d bytes)", dest, len(content))
    return True


def ingest(
    raw_dir: Path = RAW_DIR,
    seasons: list[str] = SEASONS,
    leagues: list[str] | None = None,
    session: requests.Session | None = None,
    open_seasons: frozenset[str] = OPEN_SEASONS,
    now: datetime | None = None,
) -> IngestResult:
    """Save a new snapshot of every league season that is missing or has changed.

    All snapshots of one run share the same timestamp (`now`, default: the current time).
    """
    leagues = leagues if leagues is not None else list(LEAGUES)
    session = session or requests.Session()
    now = now or datetime.now(UTC)
    saved = unchanged = skipped = 0
    for season in seasons:
        for league in leagues:
            folder = raw_dir / season / league
            if season not in open_seasons and latest_snapshot(folder) is not None:
                logger.debug("skip %s (closed season, snapshot present)", folder)
                skipped += 1
                continue
            if save_snapshot(session, csv_url(season, league), folder, now):
                saved += 1
            else:
                unchanged += 1
            time.sleep(DELAY_BETWEEN_CALLS_SECONDS)  # be polite to the server
    logger.info(
        "football-data.co.uk: saved %d, unchanged %d, skipped %d", saved, unchanged, skipped
    )
    return IngestResult(saved=saved, unchanged=unchanged, skipped=skipped)


def ingest_fixtures(
    raw_dir: Path = RAW_DIR,
    session: requests.Session | None = None,
    now: datetime | None = None,
) -> bool:
    """Save a new snapshot of the upcoming matches, all leagues in one file, if it changed."""
    session = session or requests.Session()
    saved = save_snapshot(session, FIXTURES_URL, raw_dir / "fixtures", now or datetime.now(UTC))
    logger.info("football-data.co.uk fixtures: %s", "saved" if saved else "unchanged")
    return saved


def main() -> None:
    """Command-line entry point (`uv run poe ingest`)."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    parser = argparse.ArgumentParser(description="Ingest football data from football-data.co.uk")
    parser.add_argument(
        "--seasons",
        nargs="+",
        default=SEASONS,
        help="one or more seasons to ingest (default is all seasons).",
    )
    parser.add_argument(
        "--leagues",
        nargs="+",
        default=None,
        choices=list(LEAGUES),
        help="one or more leagues to ingest (default is all leagues).",
    )
    args = parser.parse_args()
    ingest(seasons=args.seasons, leagues=args.leagues)
    ingest_fixtures()


if __name__ == "__main__":
    main()

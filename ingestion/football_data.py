"""Download match results, stats and odds from football-data.co.uk.

One CSV per league and season is saved unchanged to
`data/raw/football_data/<season>/<league>.csv`. The run is idempotent: files already on
disk are skipped, so a second run downloads nothing. All seasons in scope are finished,
so a file on disk never goes stale.
"""

import logging
import time
from dataclasses import dataclass
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://football-data.co.uk/mmz4281"
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "football_data"

# football-data.co.uk league codes for the European big 5.
LEAGUES = {
    "E0": "Premier League",
    "SP1": "La Liga",
    "D1": "Bundesliga",
    "I1": "Serie A",
    "F1": "Ligue 1",
}
# Season codes as used in the source URLs: "2122" is 2021/22.
SEASONS = ["2122", "2223", "2324", "2425", "2526"]

MAX_ATTEMPTS = 4
BACKOFF_SECONDS = 1.0  # waits 1 s, 2 s, 4 s between attempts
DELAY_BETWEEN_CALLS_SECONDS = 1.0
TIMEOUT_SECONDS = 30
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class IngestResult:
    """How many files a run downloaded and how many it skipped."""

    downloaded: int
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


def download_file(session: requests.Session, url: str, dest: Path) -> bool:
    """Download `url` to `dest` unless it already exists.

    The body is written to a temporary file and then renamed, so an interrupted run
    never leaves a partial file that a later run would wrongly skip.
    Returns True if a download happened, False if the file was skipped.
    """
    if dest.exists():
        logger.debug("skip %s (already present)", dest)
        return False

    content = fetch_with_retry(session, url)
    if not is_match_csv(content):
        raise ValueError(f"{url} did not return a match CSV")

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_bytes(content)
    tmp.replace(dest)
    logger.info("downloaded %s (%d bytes)", dest, len(content))
    return True


def ingest(
    raw_dir: Path = RAW_DIR,
    seasons: list[str] = SEASONS,
    leagues: list[str] | None = None,
    session: requests.Session | None = None,
) -> IngestResult:
    """Download every league season CSV that is not on disk yet."""
    leagues = leagues if leagues is not None else list(LEAGUES)
    session = session or requests.Session()
    downloaded = skipped = 0
    for season in seasons:
        for league in leagues:
            dest = raw_dir / season / f"{league}.csv"
            if download_file(session, csv_url(season, league), dest):
                downloaded += 1
                time.sleep(DELAY_BETWEEN_CALLS_SECONDS)  # be polite to the server
            else:
                skipped += 1
    logger.info("football-data.co.uk: downloaded %d, skipped %d", downloaded, skipped)
    return IngestResult(downloaded=downloaded, skipped=skipped)


def main() -> None:
    """Command-line entry point (`uv run poe ingest`)."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ingest()


if __name__ == "__main__":
    main()

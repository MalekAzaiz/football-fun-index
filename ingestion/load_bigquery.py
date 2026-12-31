"""Copy the raw CSV snapshots to BigQuery, for the dbt target `prod` (ADR 0013).

`python -m ingestion.load_bigquery`, with `GCP_PROJECT` set. DuckDB reads the CSV files where they
are; BigQuery cannot read files on this computer. Every value stays text, as in the files: types
are the job of dbt. Each run replaces both tables, so nothing is ever there twice.
"""

import csv
import logging
import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from ingestion.football_data import RAW_DIR

logger = logging.getLogger(__name__)

DATASET = "raw"
LOCATION = "EU"
# Table name -> snapshots to load, the same files as in transform/models/staging/sources.yml
TABLES = {"matches": "[0-9]*/*/*.csv", "fixtures": "fixtures/*.csv"}


def column_name(name: str) -> str:
    """Rename the columns BigQuery refuses: `Avg>2.5` becomes `Avg_over_2_5`."""
    return name.replace(">2.5", "_over_2_5").replace("<2.5", "_under_2_5")


def read_snapshots(raw_dir: Path, pattern: str) -> list[dict[str, str]]:
    """Read every row of the matching files, plus its file name. Empty cells are left out."""
    rows = []
    for path in sorted(raw_dir.glob(pattern)):
        with path.open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                filled = {column_name(name): value for name, value in row.items() if name and value}
                if filled:
                    rows.append({**filled, "filename": path.relative_to(raw_dir).as_posix()})
    return rows


def column_names(rows: Iterable[dict[str, str]]) -> list[str]:
    """List every column once, in order: older seasons do not have the same ones."""
    return list(dict.fromkeys(name for row in rows for name in row))


def load_table(client: Any, table: str, rows: list[dict[str, str]]) -> None:
    """Replace a table with these rows, all columns as text. If it fails, the old table stays."""
    from google.cloud import bigquery

    config = bigquery.LoadJobConfig(
        schema=[bigquery.SchemaField(name, "STRING") for name in column_names(rows)],
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    client.load_table_from_json(rows, f"{DATASET}.{table}", job_config=config).result()


def main() -> None:
    """Command-line entry point (`uv run poe load-bigquery`)."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    project = os.getenv("GCP_PROJECT")
    if not project:
        raise SystemExit("Set GCP_PROJECT in .env: the ID of your Google Cloud project.")
    tables = {table: read_snapshots(RAW_DIR, pattern) for table, pattern in TABLES.items()}
    for table, rows in tables.items():
        if not rows:
            raise SystemExit(f"No snapshot for `{table}` in {RAW_DIR}: run `uv run poe ingest`.")

    # imported here: only this command needs the optional group `bigquery`
    from google.cloud import bigquery

    client = bigquery.Client(
        project=project, location=LOCATION, client_options={"quota_project_id": project}
    )
    client.create_dataset(DATASET, exists_ok=True)
    for table, rows in tables.items():
        load_table(client, table, rows)
        logger.info("loaded %s.%s.%s: %d rows", project, DATASET, table, len(rows))


if __name__ == "__main__":
    main()

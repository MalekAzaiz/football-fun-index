"""The loader for BigQuery, on small files and without network."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from ingestion import load_bigquery
from ingestion.load_bigquery import TABLES, column_names, load_table, read_snapshots


@pytest.fixture
def raw_dir(tmp_path: Path) -> Path:
    files = {
        "2122/E0/2026-01-01T000000Z.csv": "Div,HomeTeam,AS,Avg>2.5\nE0,Arsenal,7,1.9\n",
        # another season: a new column, an empty cell, an empty line, a byte order mark
        "2526/SP1/2026-01-02T000000Z.csv": "\ufeffDiv,HomeTeam,HxG\nSP1,Málaga,\n,,\nSP1,Betis,1\n",
        "fixtures/2026-01-03T000000Z.csv": "Div,HomeTeam,Avg<2.5\nE0,Fulham,2.1\n",
    }
    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return tmp_path


def test_rows_stay_text_and_say_which_file_they_come_from(raw_dir: Path) -> None:
    rows = read_snapshots(raw_dir, TABLES["matches"])
    first, second = "2122/E0/2026-01-01T000000Z.csv", "2526/SP1/2026-01-02T000000Z.csv"
    assert rows == [
        {"Div": "E0", "HomeTeam": "Arsenal", "AS": "7", "Avg_over_2_5": "1.9", "filename": first},
        {"Div": "SP1", "HomeTeam": "Málaga", "filename": second},
        {"Div": "SP1", "HomeTeam": "Betis", "HxG": "1", "filename": second},
    ]
    assert column_names(rows) == ["Div", "HomeTeam", "AS", "Avg_over_2_5", "filename", "HxG"]


def test_fixtures_are_a_separate_table(raw_dir: Path) -> None:
    rows = read_snapshots(raw_dir, TABLES["fixtures"])
    assert [(row["HomeTeam"], row["Avg_under_2_5"]) for row in rows] == [("Fulham", "2.1")]


def test_a_load_replaces_the_table_with_text_columns() -> None:
    pytest.importorskip("google.cloud.bigquery", reason="optional group `bigquery`")
    client = MagicMock()
    load_table(client, "matches", [{"Div": "E0"}, {"Div": "E0", "FTHG": "2"}])
    (_, table), config = client.load_table_from_json.call_args
    assert table == "raw.matches"
    assert config["job_config"].write_disposition == "WRITE_TRUNCATE"
    assert [(f.name, f.field_type) for f in config["job_config"].schema] == [
        ("Div", "STRING"),
        ("FTHG", "STRING"),
    ]
    client.load_table_from_json.return_value.result.assert_called_once()  # waits, or raises


def test_nothing_is_sent_without_a_project_or_without_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(load_bigquery, "RAW_DIR", tmp_path)
    monkeypatch.delenv("GCP_PROJECT", raising=False)
    with pytest.raises(SystemExit, match="GCP_PROJECT"):
        load_bigquery.main()
    monkeypatch.setenv("GCP_PROJECT", "test")
    with pytest.raises(SystemExit, match="poe ingest"):
        load_bigquery.main()

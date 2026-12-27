"""A small invented warehouse for the dashboard tests."""

from pathlib import Path

import duckdb
import pytest

COLUMNS = """
    match_id, league_name, season, match_date, home_team, away_team, match_name,
    half_time_score, total_goals, home_shots_on_target, away_shots_on_target,
    half_time_leader, half_time_lead, half_time_leader_final_margin, winner,
    action_score, thriller_score, twists_score, openness_score,
    fun_score_before_limit, fun_score, is_limited
"""

# Two real matches, then four invented ones. "tie old" and "tie new" have equal fun scores.
ROWS = """
    ('spurs', 'Premier League', '2024/25', date '2024-12-08', 'Tottenham', 'Chelsea',
     'Tottenham 3-4 Chelsea', '2-1', 7, 5, 8, 'Tottenham', 1, -1, 'Chelsea',
     98.4, 77.2, 96.5, 88.9, 99.5, 99.5, false),
    ('levante', 'La Liga', '2026/27', date '2026-09-13', 'Levante', 'Barcelona',
     'Levante 2-4 Barcelona', '0-2', 6, 7, 6, 'Barcelona', 2, 2, 'Barcelona',
     95.3, 58.7, 27.7, 95.8, 85.7, 50.0, true),
    ('tie old', 'Premier League', '2025/26', date '2025-10-04', 'Chelsea', 'Arsenal',
     'Chelsea 2-1 Arsenal', '0-0', 3, 4, 3, null, 0, null, 'Chelsea',
     58.0, 60.0, 74.0, 55.0, 70.0, 70.0, false),
    ('tie new', 'Premier League', '2026/27', date '2026-10-03', 'Arsenal', 'Chelsea',
     'Arsenal 2-1 Chelsea', '0-0', 3, 3, 4, null, 0, null, 'Arsenal',
     58.0, 60.0, 74.0, 55.0, 70.0, 70.0, false),
    ('draw', 'La Liga', '2025/26', date '2025-11-01', 'Sevilla', 'Levante',
     'Sevilla 1-1 Levante', '1-1', 2, 2, 2, null, 0, null, null,
     35.0, 76.0, 28.0, 31.0, 40.0, 40.0, false),
    ('dull', 'La Liga', '2025/26', date '2025-12-06', 'Barcelona', 'Sevilla',
     'Barcelona 1-0 Sevilla', '1-0', 1, 3, 0, 'Barcelona', 1, 1, 'Barcelona',
     15.0, 39.0, 28.0, 2.0, 0.2, 0.2, false)
"""


@pytest.fixture
def warehouse(tmp_path: Path) -> Path:
    """Path of a DuckDB file holding six matches in `fct_match_dashboard`."""
    path = tmp_path / "warehouse.duckdb"
    with duckdb.connect(str(path)) as connection:
        connection.execute(
            f"create table fct_match_dashboard as select * from (values {ROWS}) as t ({COLUMNS})"
        )
    return path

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

PREVIEW_COLUMNS = """
    match_id, home_win_probability, draw_probability, away_win_probability,
    over_2_5_goals_probability,
    home_form_matches, home_avg_goals_scored, home_avg_goals_conceded,
    home_avg_shots_on_target_for, home_avg_shots_on_target_against, home_avg_fun_score,
    home_goals_scored_percentile, home_goals_conceded_percentile,
    home_shots_on_target_for_percentile, home_shots_on_target_against_percentile,
    home_fun_score_percentile,
    away_form_matches, away_avg_goals_scored, away_avg_goals_conceded,
    away_avg_shots_on_target_for, away_avg_shots_on_target_against, away_avg_fun_score,
    away_goals_scored_percentile, away_goals_conceded_percentile,
    away_shots_on_target_for_percentile, away_shots_on_target_against_percentile,
    away_fun_score_percentile
"""

# A past match, an upcoming one, and one without odds whose home team has no form
PREVIEW_ROWS = """
    ('levante', 0.065, 0.119, 0.816, 0.748,
     5, 1.2, 1.4, 4.2, 6.0, 43.94, 42.0, 54.0, 48.0, 90.0, 35.0,
     5, 3.6, 1.0, 8.0, 3.0, 46.71, 99.6, 28.0, 99.0, 14.0, 43.0),
    ('villa', 0.372, 0.248, 0.380, 0.657,
     5, 3.0, 0.8, 5.6, 3.2, 52.46, 97.8, 16.0, 82.4, 18.0, 59.3,
     4, 1.0, 1.2, 6.0, 4.6, 45.79, 28.8, 41.0, 88.0, 60.0, 40.1),
    ('spurs', null, null, null, null,
     0, null, null, null, null, null, null, null, null, null, null,
     5, 2.0, 1.0, 5.0, 4.0, 60.0, 82.0, 28.0, 70.0, 42.0, 79.0)
"""


@pytest.fixture
def warehouse(tmp_path: Path) -> Path:
    """Path of a DuckDB file holding six past matches, and the preview of three matches."""
    path = tmp_path / "warehouse.duckdb"
    with duckdb.connect(str(path)) as connection:
        connection.execute(
            f"create table fct_match_dashboard as select * from (values {ROWS}) as t ({COLUMNS})"
        )
        connection.execute(
            "create table fct_match_preview as "
            f"select * from (values {PREVIEW_ROWS}) as t ({PREVIEW_COLUMNS})"
        )
        # invented trends: Sevilla has too few matches to have one
        connection.execute("""
            create table fct_team_fun_trend as
            select
                match_id, team, league_name, season, match_date, match_name, fun_score, 0 as spell,
                case when team != 'Sevilla' then fun_score end as trend_fun_score
            from (
                select *, home_team as team from fct_match_dashboard
                union all
                select *, away_team as team from fct_match_dashboard
            )
        """)
        connection.execute(
            "create table fct_last_data_run as "
            "select timestamp '2026-07-01 17:01:30' as started_at_utc"
        )
    return path

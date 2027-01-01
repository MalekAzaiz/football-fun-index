"""Tests of the page that ranks the teams."""

from pathlib import Path

import pandas as pd
from PIL import Image

from serving.dashboard.teams import (
    LOGO_FOLDER,
    clicked_team,
    listed_teams,
    load_logos,
    rank_teams,
    spread,
    team_matches,
    trend_points,
)

TEAMS = pd.DataFrame(
    [
        ("Lens", "2024/25", "2025-05-01", 40.0, None),
        ("Lens", "2025/26", "2025-09-01", 60.0, 50.0),
        ("Lens", "2025/26", "2025-09-08", 80.0, 60.0),
        ("Nice", "2024/25", "2025-05-01", 50.0, 52.0),
        ("Nice", "2025/26", "2025-09-01", 50.0, 51.0),
        ("Metz", "2025/26", "2025-09-08", 90.0, None),
    ],
    columns=["team", "season", "match_date", "fun_score", "trend_fun_score"],
)
BOTH = ["2024/25", "2025/26"]


def test_each_match_counts_the_same_and_teams_missing_a_season_are_left_out() -> None:
    ranking = rank_teams(TEAMS, BOTH)
    assert list(ranking["team"]) == ["Lens", "Nice"]
    assert list(ranking["avg_fun_score"]) == [60.0, 50.0]
    assert list(ranking["matches"]) == [3, 2]


def test_a_shorter_period_ranks_the_teams_that_played_it() -> None:
    assert list(rank_teams(TEAMS, ["2025/26"])["team"]) == ["Metz", "Lens", "Nice"]


def test_only_matches_with_a_trend_are_drawn_in_the_order_of_the_ranking() -> None:
    points = trend_points(TEAMS, BOTH, ["Nice", "Lens", "Metz"])
    assert list(points["team"]) == ["Nice", "Nice", "Lens", "Lens"]
    assert list(points["trend_fun_score"]) == [52.0, 51.0, 50.0, 60.0]
    assert list(trend_points(TEAMS, ["2024/25"], ["Lens", "Nice"])["team"]) == ["Nice"]


def test_matches_of_a_team_are_its_most_fun_or_its_latest() -> None:
    old = pd.DataFrame([("Lens", "2024/25", "2025-04-01", 99.0)], columns=TEAMS.columns[:4])
    teams = pd.concat([TEAMS, old])
    best = team_matches(teams, BOTH, "Lens", latest=False, count=2)
    assert list(best["fun_score"]) == [99.0, 80.0]
    latest = team_matches(teams, BOTH, "Lens", latest=True, count=2)
    assert list(latest["match_date"]) == ["2025-09-08", "2025-09-01"]
    in_period = team_matches(teams, ["2025/26"], "Lens", latest=False, count=5)
    assert list(in_period["fun_score"]) == [80.0, 60.0]


def test_the_list_has_ten_teams_and_the_chosen_one() -> None:
    names = [f"team {rank}" for rank in range(1, 16)]
    ranking = pd.DataFrame({"rank": range(1, 16), "team": names})
    assert list(listed_teams(ranking, "team 3", calmest=False)["team"]) == names[:10]
    assert list(listed_teams(ranking, "team 12", calmest=False)["rank"]) == [*range(1, 11), 12]
    assert list(listed_teams(ranking, "team 12", calmest=True)["rank"]) == list(range(15, 5, -1))


def test_two_close_names_are_moved_apart_and_keep_their_order() -> None:
    assert spread([60.0, 50.0], gap=3) == [60.0, 50.0]
    assert spread([60.0, 61.0], gap=3) == [59.0, 62.0]
    assert spread([61.0, 60.0], gap=3) == [62.0, 59.0]
    assert spread([60.0], gap=3) == [60.0]


def test_a_click_gives_its_team_and_an_empty_click_gives_none() -> None:
    assert clicked_team({"selection": {"clicked": [{"team": "Lens"}]}}) == "Lens"
    assert clicked_team({"selection": {"clicked": []}}) is None
    assert clicked_team({"selection": {}}) is None


def test_each_logo_has_the_official_name_of_a_team() -> None:
    names = set(pd.read_csv("transform/seeds/team_names.csv")["team_name"])
    logos = {path.stem for path in LOGO_FOLDER.glob("*.png")}
    assert logos
    assert logos <= names


def test_logos_are_optional(tmp_path: Path) -> None:
    assert load_logos(tmp_path / "missing") == {}
    Image.new("RGBA", (20, 40), "navy").save(tmp_path / "Lens.png")
    assert load_logos(tmp_path)["Lens"].startswith("data:image/png;base64,")

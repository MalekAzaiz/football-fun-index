"""The "why this score" text says only what the facts show."""

from typing import Any

import pytest

from serving.dashboard.explain import explain_score

NAN = float("nan")


def match(**changes: Any) -> dict[str, Any]:
    """A 0-0 between A and B with no shot on target, changed by the given facts."""
    facts = {
        "total_goals": 0,
        "home_shots_on_target": 0,
        "away_shots_on_target": 0,
        "half_time_leader": None,
        "half_time_lead": 0,
        "half_time_leader_final_margin": None,
        "winner": None,
        "fun_score_before_limit": 40.0,
        "is_limited": False,
    }
    return facts | changes


def test_leader_lost() -> None:
    tottenham_chelsea = match(
        total_goals=7,
        home_shots_on_target=5,
        away_shots_on_target=8,
        half_time_leader="Tottenham",
        half_time_lead=1,
        half_time_leader_final_margin=-1,
        winner="Chelsea",
    )
    assert explain_score(tottenham_chelsea) == (
        "7 goals. Tottenham led at half-time but lost. The team with fewer shots on target had 5."
    )


def test_limited_score() -> None:
    levante_barcelona = match(
        total_goals=6,
        home_shots_on_target=7,
        away_shots_on_target=6,
        half_time_leader="Barcelona",
        half_time_lead=2,
        half_time_leader_final_margin=2,
        winner="Barcelona",
        fun_score_before_limit=85.7,
        is_limited=True,
    )
    assert explain_score(levante_barcelona) == (
        "6 goals. Barcelona led at half-time and won. "
        "The team with fewer shots on target had 6. "
        "Barcelona led by 2 at half-time and won by 2, "
        "so the score is limited to 50 (86 without the limit)."
    )


def test_comeback_that_fell_short() -> None:
    union_bochum = match(
        half_time_leader="Bochum",
        half_time_lead=3,
        half_time_leader_final_margin=1,
        winner="Bochum",
    )
    assert "Bochum led by 3 at half-time but won by only 1." in explain_score(union_bochum)


def test_leader_was_caught() -> None:
    caught = match(half_time_leader="A", half_time_lead=2, half_time_leader_final_margin=0)
    assert "A led at half-time but the match ended level." in explain_score(caught)


@pytest.mark.parametrize("empty", [None, NAN])
def test_level_at_half_time_then_a_winner(empty: float | None) -> None:
    level = match(half_time_leader=empty, half_time_leader_final_margin=empty, winner="B")
    assert "Level at half-time, then B won." in explain_score(level)


@pytest.mark.parametrize("empty", [None, NAN])
def test_level_at_half_time_and_at_the_end(empty: float | None) -> None:
    level = match(half_time_leader=empty, half_time_leader_final_margin=empty, winner=empty)
    assert "Level at half-time and at the end." in explain_score(level)


@pytest.mark.parametrize(("goals", "text"), [(0, "No goals."), (1, "1 goal."), (2, "2 goals.")])
def test_goals(goals: int, text: str) -> None:
    assert explain_score(match(total_goals=goals)).startswith(text)


@pytest.mark.parametrize(
    ("home", "away", "text"),
    [
        (5, 5, "Both teams had 5 shots on target."),
        (1, 1, "Both teams had 1 shot on target."),
        (0, 0, "Neither team had a shot on target."),
        (0, 3, "One team had no shot on target."),
        (4, 2, "The team with fewer shots on target had 2."),
    ],
)
def test_chances(home: int, away: int, text: str) -> None:
    shots = match(home_shots_on_target=home, away_shots_on_target=away)
    assert explain_score(shots).endswith(text)

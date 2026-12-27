"""Explain a fun score in plain words, using only facts from the data."""

from collections.abc import Mapping
from typing import Any


def explain_score(match: Mapping[str, Any]) -> str:
    """Return a few sentences saying why the match got its fun score.

    `match` is one row of `fct_match_dashboard`. The source has only the half-time and final
    scores, so the text never says what happened in between.
    """
    sentences = [_goals(match), _story(match), _chances(match)]
    if match["is_limited"]:
        sentences.append(_limit(match))
    return " ".join(sentences)


def _goals(match: Mapping[str, Any]) -> str:
    goals = int(match["total_goals"])
    if goals == 0:
        return "No goals."
    return "1 goal." if goals == 1 else f"{goals} goals."


def _story(match: Mapping[str, Any]) -> str:
    if match["half_time_lead"] == 0:
        # an empty winner is None or NaN, depending on how the row was read
        if isinstance(match["winner"], str):
            return f"Level at half-time, then {match['winner']} won."
        return "Level at half-time and at the end."
    leader, margin = match["half_time_leader"], match["half_time_leader_final_margin"]
    if 0 < margin < match["half_time_lead"]:
        return (
            f"{leader} led by {int(match['half_time_lead'])} at half-time "
            f"but won by only {int(margin)}."
        )
    if margin > 0:
        return f"{leader} led at half-time and won."
    if margin == 0:
        return f"{leader} led at half-time but the match ended level."
    return f"{leader} led at half-time but lost."


def _chances(match: Mapping[str, Any]) -> str:
    fewer, more = sorted([int(match["home_shots_on_target"]), int(match["away_shots_on_target"])])
    if more == 0:
        return "Neither team had a shot on target."
    if fewer == 0:
        return "One team had no shot on target."
    if fewer == more:
        return f"Both teams had {fewer} {'shot' if fewer == 1 else 'shots'} on target."
    return f"The team with fewer shots on target had {fewer}."


def _limit(match: Mapping[str, Any]) -> str:
    return (
        f"{match['half_time_leader']} led by {int(match['half_time_lead'])} at half-time and "
        f"won by {int(match['half_time_leader_final_margin'])}, so the score is limited to 50 "
        f"({match['fun_score_before_limit']:.0f} without the limit)."
    )

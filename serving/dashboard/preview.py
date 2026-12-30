"""Prepare what was known before a match: the form of both teams and the odds."""

from collections.abc import Mapping
from typing import Any

import pandas as pd

FULL_FORM = 5  # matches behind an average, see `form_window_matches` in dbt
FORM = {
    "Goals scored": "goals_scored",
    "Goals conceded": "goals_conceded",
    "Shots on target": "shots_on_target_for",
    "Shots on target faced": "shots_on_target_against",
    "Fun score": "fun_score",
}
MISSING = "-"


def compare_form(preview: Mapping[str, Any], home_team: str, away_team: str) -> pd.DataFrame:
    """Return one row per number and team: the average, and how it ranks among all teams.

    `preview` is one row of `fct_match_preview`.
    """
    rows = []
    for name, column in FORM.items():
        for side, team in (("home", home_team), ("away", away_team)):
            average = preview[f"{side}_avg_{column}"]
            percentile = preview[f"{side}_{column}_percentile"]
            missing = pd.isna(average)
            rows.append(
                {
                    "number": name,
                    "side": side,
                    "team": team,
                    "average": MISSING if missing else f"{average:.1f}",
                    "percentile": 0.0 if missing else float(percentile),
                    "rank": "" if missing else f"{percentile:.0f}%",
                    "meaning": "no earlier match"
                    if missing
                    else f"higher than about {percentile:.0f}% of teams",
                }
            )
    return pd.DataFrame(rows)


def warn_short_form(preview: Mapping[str, Any], home_team: str, away_team: str) -> str | None:
    """Name the teams whose averages rest on few matches, or return None."""
    short = [
        f"{team}: {int(count)} of {FULL_FORM}"
        for team, count in (
            (home_team, preview["home_form_matches"]),
            (away_team, preview["away_form_matches"]),
        )
        if count < FULL_FORM
    ]
    if not short:
        return None
    return f"Few earlier matches ({', '.join(short)}): a bar can be missing or extreme."


def result_chances(
    preview: Mapping[str, Any], home_team: str, away_team: str
) -> pd.DataFrame | None:
    """Return the chance of each result, which add up to 1, or None without odds."""
    if pd.isna(preview["home_win_probability"]):
        return None
    return pd.DataFrame(
        {
            "side": ["home", "draw", "away"],
            "result": [home_team, "Draw", away_team],
            "chance": [
                float(preview[f"{column}_probability"])
                for column in ("home_win", "draw", "away_win")
            ],
        }
    )

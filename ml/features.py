"""The features of the model: one definition, shared by training and prediction."""

import pandas as pd

LEAGUES = ["D1", "E0", "F1", "I1", "SP1"]

MATCH_FEATURES = [
    "home_win_probability",
    "draw_probability",
    "away_win_probability",
    "over_2_5_goals_probability",
]
FORM_FEATURES = [
    "form_matches",
    "avg_goals_scored",
    "avg_goals_conceded",
    "avg_shots_on_target_for",
    "avg_shots_on_target_against",
    "avg_fun_score",
]
NUMERIC_FEATURES = MATCH_FEATURES + [
    f"{side}_{feature}" for side in ("home", "away") for feature in FORM_FEATURES
]
CATEGORICAL_FEATURES = ["league_code"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def make_features(matches: pd.DataFrame) -> pd.DataFrame:
    """Keep only the features, with fixed types. Missing odds or form stay missing."""
    unknown = set(matches["league_code"]) - set(LEAGUES)
    if unknown:
        raise ValueError(f"unknown leagues: {sorted(unknown)}")
    features = matches[NUMERIC_FEATURES].astype("float64")
    features["league_code"] = pd.Categorical(matches["league_code"], categories=LEAGUES)
    return features

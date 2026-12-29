"""An invented training set: six small seasons where the odds partly explain the fun score."""

import numpy as np
import pandas as pd
import pytest

from ml.features import LEAGUES, NUMERIC_FEATURES

SEASONS = ["2122", "2223", "2324", "2425", "2526", "2627"]


@pytest.fixture
def matches() -> pd.DataFrame:
    random = np.random.default_rng(1)
    seasons = []
    for index, season in enumerate(SEASONS):
        size = 200
        frame = pd.DataFrame({name: random.uniform(0.1, 0.9, size) for name in NUMERIC_FEATURES})
        frame["match_id"] = [f"{season}-{number}" for number in range(size)]
        frame["match_label"] = "Team A 1-0 Team B"
        frame["season_code"] = season
        start = pd.Timestamp(2021 + index, 8, 15)
        frame["match_date"] = [start + pd.Timedelta(days=number) for number in range(size)]
        frame["league_code"] = random.choice(LEAGUES, size)
        noise = random.normal(0, 5, size)
        frame["fun_score"] = 100 * frame["over_2_5_goals_probability"] + noise
        # like the real table: some teams have no form, some matches no odds
        frame.loc[:5, "home_avg_fun_score"] = np.nan
        frame.loc[3:4, "draw_probability"] = np.nan
        seasons.append(frame)
    return pd.concat(seasons, ignore_index=True)

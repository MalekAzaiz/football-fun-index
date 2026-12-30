"""Predict the fun score of the upcoming matches."""

from datetime import datetime, time
from pathlib import Path
from typing import Protocol
from zoneinfo import ZoneInfo

import duckdb
import numpy as np
import pandas as pd

from ml.data import load_upcoming
from ml.features import make_features
from serving.api.schemas import Prediction

UK = ZoneInfo("Europe/London")


class WarehouseNotReady(Exception):
    """The tables are missing, or dbt is writing to the database."""


class Model(Protocol):
    """Anything that predicts fun scores from features."""

    def predict(self, features: pd.DataFrame) -> np.ndarray: ...


def predict_upcoming(warehouse: Path, model: Model) -> list[Prediction]:
    """Predict every match without a result, the most fun first."""
    try:
        features = load_upcoming(warehouse)
        with duckdb.connect(str(warehouse), read_only=True) as connection:
            shown = connection.execute("select * from fct_upcoming_matches").df()
    except (duckdb.IOException, duckdb.CatalogException) as error:
        raise WarehouseNotReady(f"cannot read the upcoming matches in {warehouse}") from error
    if features.empty:  # normal on some days, but models refuse to predict nothing
        return []

    # a straight line can leave the scale of the score
    features["predicted"] = np.clip(model.predict(make_features(features)), 0, 100)
    matches = shown.merge(features[["match_id", "predicted"]], on="match_id")
    matches = matches.sort_values(["predicted", "match_id"], ascending=[False, True])
    return [
        Prediction(
            match_id=match.match_id,
            league=match.league_name,
            home_team=match.home_team,
            away_team=match.away_team,
            kickoff=_kickoff(match.match_date, match.kickoff_time_uk),
            predicted_fun_score=round(match.predicted, 1),
        )
        for match in matches.itertuples()
    ]


def is_still_to_come(prediction: Prediction, now: datetime) -> bool:
    """Tell if the match has not kicked off. Without a known time, it is kept."""
    return prediction.kickoff is None or prediction.kickoff > now


def _kickoff(day: pd.Timestamp, uk_time: time | None) -> datetime | None:
    """Join date and time; the UK time zone takes care of summer time."""
    return None if pd.isna(uk_time) else datetime.combine(day.date(), uk_time, tzinfo=UK)

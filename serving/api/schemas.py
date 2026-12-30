"""What the API answers."""

from datetime import datetime

from pydantic import BaseModel, Field


class Prediction(BaseModel):
    """An upcoming match and how fun it should be."""

    match_id: str
    league: str = Field(examples=["Premier League"])
    home_team: str
    away_team: str
    kickoff: datetime | None = Field(description="With its UK offset. Null if not known yet.")
    predicted_fun_score: float = Field(
        ge=0, le=100, description="From 0 to 100. Predictions stay close to the average, 50."
    )

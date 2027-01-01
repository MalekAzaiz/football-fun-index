"""The prediction API: `uv run poe api`, then http://localhost:8000/docs."""

import logging
from dataclasses import asdict
from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from ml.data import warehouse_path
from ml.tracking import (
    ModelNotReady,
    Training,
    load_model,
    load_training,
    served_version,
    tracking_folder,
)
from serving.api.predictions import (
    Model,
    WarehouseNotReady,
    is_still_to_come,
    predict_upcoming,
)
from serving.api.schemas import Prediction, ServedModel

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Football Fun Index",
    description="How fun will the next matches be? Data: https://www.football-data.co.uk",
)


# Keeps the last model loaded. A failure is not remembered.
load_once = lru_cache(maxsize=1)(load_model)


def get_model() -> Model:
    """Return the model to serve. It is loaded again only when its version changes."""
    folder = tracking_folder(warehouse_path())
    return load_once(folder, served_version(folder))


def get_training() -> Training:
    """Return when the model to serve was trained."""
    folder = tracking_folder(warehouse_path())
    return load_training(folder, served_version(folder))


def get_now() -> datetime:
    """Return the current time. Tests replace it."""
    return datetime.now(UTC)


def get_predictions(model: Annotated[Model, Depends(get_model)]) -> list[Prediction]:
    """Read the tables again on each request: new fixtures appear without a restart."""
    return predict_upcoming(warehouse_path(), model)


Predictions = Annotated[list[Prediction], Depends(get_predictions)]


@app.exception_handler(ModelNotReady)
@app.exception_handler(WarehouseNotReady)
def not_ready(request: Request, error: Exception) -> JSONResponse:
    """Tell the visitor to come back, and the log what to run."""
    if isinstance(error, ModelNotReady):
        detail, command = "No model yet. Try again later.", "fit"
    else:
        detail, command = "The data is not ready. Try again in a minute.", "transform"
    logger.error("%s: run `uv run poe %s`", error, command)
    return JSONResponse(status_code=503, content={"detail": detail})


@app.get("/upcoming")
def upcoming(
    predictions: Predictions, now: Annotated[datetime, Depends(get_now)]
) -> list[Prediction]:
    """List the matches that have not kicked off, the most fun first."""
    return [prediction for prediction in predictions if is_still_to_come(prediction, now)]


@app.get("/model")
def served_model(training: Annotated[Training, Depends(get_training)]) -> ServedModel:
    """Tell when the model that makes the predictions was trained."""
    return ServedModel(**asdict(training))


@app.get("/predict/{match_id}", responses={404: {"description": "Not an upcoming match"}})
def predict(match_id: str, predictions: Predictions) -> Prediction:
    """Predict one match. It stays available after kickoff, until its result arrives."""
    for prediction in predictions:
        if prediction.match_id == match_id:
            return prediction
    raise HTTPException(status_code=404, detail="No upcoming match with this id.")

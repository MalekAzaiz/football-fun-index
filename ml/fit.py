"""Train the model to serve on every played match, and save it in MLflow.

`python -m ml.fit`. How good the model is was measured before, by `ml.train` (ADR 0007): here
no match is kept aside, so there is nothing left to evaluate it on.
"""

import logging

import pandas as pd
from sklearn.base import BaseEstimator

from ml.data import load_training_set, warehouse_path
from ml.features import make_features
from ml.models import LINEAR, make_model
from ml.tracking import save_served_model, tracking_folder

SERVED_MODEL = LINEAR  # ADR 0009

logger = logging.getLogger(__name__)


def fit(matches: pd.DataFrame) -> BaseEstimator:
    """Train the model to serve on all the given matches."""
    return make_model(SERVED_MODEL).fit(make_features(matches), matches["fun_score"])


def main() -> None:
    """Command-line entry point (`uv run poe fit`)."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    warehouse = warehouse_path()
    matches = load_training_set(warehouse)
    last_match = matches["match_date"].max().date()
    params = {"model": SERVED_MODEL, "matches": len(matches), "last_match_date": last_match}
    saved = save_served_model(fit(matches), params, tracking_folder(warehouse))
    logger.info(
        "saved version %s: %s, %d matches up to %s", saved, SERVED_MODEL, len(matches), last_match
    )


if __name__ == "__main__":
    main()

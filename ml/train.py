"""Train and evaluate the fun score models.

`python -m ml.train` compares the models on the validation seasons.
`python -m ml.train --final` also opens the test season, once the choices are made.
"""

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

import mlflow
import pandas as pd

from ml.data import (
    CHECK_SPLIT,
    TEST_SPLIT,
    VALIDATION_SPLITS,
    Split,
    load_training_set,
    split_matches,
    warehouse_path,
)
from ml.evaluate import gain_over_baseline, mean_absolute_error
from ml.features import make_features
from ml.models import BASELINE, BOOSTING_COMMON, BOOSTING_SETTINGS, LINEAR, MODEL_NAMES, make_model

LABEL = "fun_score"
EXPERIMENT = "fun-score"

logger = logging.getLogger(__name__)


def evaluate_split(matches: pd.DataFrame, split: Split, names: Sequence[str]) -> pd.DataFrame:
    """Train each model on the split; return one row per model, compared with the baseline."""
    train, evaluation = split_matches(matches, split)
    predictions = {
        name: make_model(name)
        .fit(make_features(train), train[LABEL])
        .predict(make_features(evaluation))
        for name in dict.fromkeys([BASELINE, *names])
    }
    rows = []
    for name, predicted in predictions.items():
        gain = gain_over_baseline(
            evaluation["match_date"], evaluation[LABEL], predicted, predictions[BASELINE]
        )
        rows.append(
            {
                "season": split.eval_season,
                "model": name,
                "matches": len(evaluation),
                "mae": mean_absolute_error(evaluation[LABEL], predicted),
                "gain": gain.value,
                "gain_low": gain.low,
                "gain_high": gain.high,
            }
        )
    return pd.DataFrame(rows)


def validate(matches: pd.DataFrame) -> pd.DataFrame:
    """Compare every model on the validation seasons."""
    return pd.concat(
        [evaluate_split(matches, split, MODEL_NAMES) for split in VALIDATION_SPLITS],
        ignore_index=True,
    )


def choose_boosting(validation: pd.DataFrame) -> str:
    """Return the boosting setting with the lowest average error over the validation seasons."""
    average = validation.groupby("model")["mae"].mean()
    return str(average[list(BOOSTING_SETTINGS)].idxmin())


def evaluate_final(matches: pd.DataFrame, boosting: str) -> pd.DataFrame:
    """Evaluate the chosen boosting on the test season, then on the season being played."""
    names = [BASELINE, LINEAR, boosting]
    return pd.concat(
        [evaluate_split(matches, split, names) for split in (TEST_SPLIT, CHECK_SPLIT)],
        ignore_index=True,
    )


def log_run(name: str, results: pd.DataFrame, boosting: str, folder: Path) -> None:
    """Save the results in the local MLflow database, kept in `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(f"sqlite:///{folder.as_posix()}/mlflow.db")
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT, artifact_location=(folder / "artifacts").as_uri())
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=name):
        mlflow.log_param("chosen_boosting", boosting)
        mlflow.log_params({**BOOSTING_COMMON, **BOOSTING_SETTINGS[boosting]})
        for row in results.itertuples():
            for metric in ("mae", "gain", "gain_low", "gain_high"):
                mlflow.log_metric(f"{row.season}/{row.model}/{metric}", getattr(row, metric))
        mlflow.log_table(results, "results.json")


def main(argv: Sequence[str] | None = None) -> None:
    """Run the validation and, with `--final`, the test."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", help="also open the test season")
    args = parser.parse_args(argv)

    warehouse = warehouse_path()
    tracking = warehouse.parent / "mlflow"
    matches = load_training_set(warehouse)
    validation = validate(matches)
    boosting = choose_boosting(validation)
    logger.info("validation seasons:\n%s", validation.round(3).to_string(index=False))
    average = validation.groupby("model", sort=False)[["mae", "gain"]].mean()
    logger.info("average over the validation seasons:\n%s", average.round(3).to_string())
    logger.info("chosen boosting: %s", boosting)
    log_run("validation", validation, boosting, tracking)

    if args.final:
        final = evaluate_final(matches, boosting)
        logger.info("test season, then current season:\n%s", final.round(3).to_string(index=False))
        log_run("final", final, boosting, tracking)


if __name__ == "__main__":
    main()

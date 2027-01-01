"""Where runs and models are kept: a local MLflow, in a folder next to the warehouse."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from importlib.metadata import version
from pathlib import Path

import mlflow
from sklearn.base import BaseEstimator

EXPERIMENT = "fun-score"
MODEL_NAME = "fun-score"
# The version to serve. Moving this label to another version changes the model of the API.
SERVED_ALIAS = "served"


class ModelNotReady(Exception):
    """No model has been saved yet."""


@dataclass(frozen=True)
class Training:
    """When a saved version was trained, and on what."""

    version: str
    trained_at: datetime
    matches: int
    last_match_date: date


def tracking_folder(warehouse: Path) -> Path:
    """Return the MLflow folder that goes with a warehouse file."""
    return warehouse.parent / "mlflow"


def connect(folder: Path) -> None:
    """Point MLflow to `folder`, and create the experiment the first time."""
    folder.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(f"sqlite:///{folder.as_posix()}/mlflow.db")
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT, artifact_location=(folder / "artifacts").as_uri())
    mlflow.set_experiment(EXPERIMENT)


def save_served_model(model: BaseEstimator, params: dict[str, object], folder: Path) -> str:
    """Save `model` as a new version and serve it. Older versions are kept."""
    connect(folder)
    with mlflow.start_run(run_name="fit"):
        mlflow.log_params(params)
        info = mlflow.sklearn.log_model(
            model,
            name="model",
            registered_model_name=MODEL_NAME,
            # what loading needs; without this, MLflow lists every package of the project
            pip_requirements=[
                f"{name}=={version(name)}" for name in ("scikit-learn", "pandas", "skops")
            ],
            # the file format refuses types it does not know: this one is only a column type
            skops_trusted_types=["numpy.dtype"],
        )
    saved = str(info.registered_model_version)
    mlflow.MlflowClient().set_registered_model_alias(MODEL_NAME, SERVED_ALIAS, saved)
    return saved


def served_version(folder: Path) -> str:
    """Return the number of the version to serve."""
    if not (folder / "mlflow.db").is_file():  # MLflow would create an empty database
        raise ModelNotReady(f"no MLflow database in {folder}")
    connect(folder)
    try:
        found = mlflow.MlflowClient().get_model_version_by_alias(MODEL_NAME, SERVED_ALIAS)
    except mlflow.MlflowException as error:
        raise ModelNotReady(f"no model to serve in {folder}") from error
    return str(found.version)


def load_model(folder: Path, version_number: str) -> BaseEstimator:
    """Load one saved version."""
    connect(folder)
    try:
        return mlflow.sklearn.load_model(f"models:/{MODEL_NAME}/{version_number}")
    except mlflow.MlflowException as error:
        raise ModelNotReady(f"cannot load version {version_number} in {folder}") from error


def load_training(folder: Path, version_number: str) -> Training:
    """Return when a saved version was trained, without loading the model."""
    connect(folder)
    client = mlflow.MlflowClient()
    try:
        saved = client.get_model_version(MODEL_NAME, version_number)
        params = client.get_run(saved.run_id).data.params
    except mlflow.MlflowException as error:
        raise ModelNotReady(f"cannot read version {version_number} in {folder}") from error
    return Training(
        version=version_number,
        trained_at=datetime.fromtimestamp(saved.creation_timestamp / 1000, tz=UTC),
        matches=int(params["matches"]),
        last_match_date=date.fromisoformat(params["last_match_date"]),
    )

from datetime import UTC, datetime, timedelta
from pathlib import Path

import duckdb
import mlflow
import numpy as np
import pandas as pd
import pytest

from ml import fit
from ml.features import make_features
from ml.tracking import (
    MODEL_NAME,
    ModelNotReady,
    load_model,
    load_training,
    served_version,
)


def test_saved_model_predicts_the_same_and_the_newest_is_served(
    matches: pd.DataFrame, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "warehouse.duckdb"
    monkeypatch.setenv("WAREHOUSE_PATH", str(path))
    folder = tmp_path / "mlflow"
    with pytest.raises(ModelNotReady):
        served_version(folder)

    for played in (matches.head(600), matches):  # new results arrive between the two
        with duckdb.connect(str(path)) as connection:
            connection.register("played", played)
            connection.execute("create or replace table ml_training_set as select * from played")
        fit.main()
        features = make_features(matches)
        np.testing.assert_allclose(
            load_model(folder, served_version(folder)).predict(features),
            fit.fit(played).predict(features),
        )
        training = load_training(folder, served_version(folder))
        assert training.matches == len(played)
        assert training.last_match_date == played["match_date"].max().date()
        assert abs(datetime.now(UTC) - training.trained_at) < timedelta(minutes=5)
    assert len(mlflow.MlflowClient().search_model_versions(f"name='{MODEL_NAME}'")) == 2

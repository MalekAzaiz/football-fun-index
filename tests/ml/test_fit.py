from pathlib import Path

import duckdb
import mlflow
import numpy as np
import pandas as pd
import pytest

from ml import fit
from ml.features import make_features
from ml.tracking import MODEL_NAME, ModelNotReady, load_served_model


def test_saved_model_predicts_the_same_and_the_newest_is_served(
    matches: pd.DataFrame, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "warehouse.duckdb"
    monkeypatch.setenv("WAREHOUSE_PATH", str(path))
    with pytest.raises(ModelNotReady):
        load_served_model(tmp_path / "mlflow")

    for played in (matches.head(600), matches):  # new results arrive between the two
        with duckdb.connect(str(path)) as connection:
            connection.register("played", played)
            connection.execute("create or replace table ml_training_set as select * from played")
        fit.main()
        features = make_features(matches)
        np.testing.assert_allclose(
            load_served_model(tmp_path / "mlflow").predict(features),
            fit.fit(played).predict(features),
        )
    assert len(mlflow.MlflowClient().search_model_versions(f"name='{MODEL_NAME}'")) == 2

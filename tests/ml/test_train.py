from pathlib import Path

import duckdb
import mlflow
import pandas as pd
import pytest

from ml import train
from ml.models import BASELINE, BOOSTING_SETTINGS, LINEAR, MODEL_NAMES
from ml.tracking import EXPERIMENT


def test_validation_finds_the_signal(matches: pd.DataFrame) -> None:
    validation = train.validate(matches)
    assert len(validation) == 3 * len(MODEL_NAMES)
    others = validation[validation["model"] != BASELINE]
    assert (others["gain_low"] > 0).all()


def test_boosting_is_chosen_on_the_average() -> None:
    names = list(BOOSTING_SETTINGS)
    rows = [(LINEAR, 1.0), (names[0], 10.0), (names[0], 30.0)]
    rows += [(name, 19.0) for name in names[1:2] * 2] + [(name, 25.0) for name in names[2:]]
    assert train.choose_boosting(pd.DataFrame(rows, columns=["model", "mae"])) == names[1]


@pytest.mark.parametrize("final", [False, True])
def test_full_run_opens_the_test_only_on_request_and_logs(
    matches: pd.DataFrame, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, final: bool
) -> None:
    path = tmp_path / "warehouse.duckdb"
    with duckdb.connect(str(path)) as connection:
        connection.register("matches", matches)
        connection.execute("create table ml_training_set as select * from matches")
    monkeypatch.setenv("WAREHOUSE_PATH", str(path))
    opened = []
    original = train.split_matches

    def spy(frame: pd.DataFrame, split: train.Split) -> tuple[pd.DataFrame, pd.DataFrame]:
        opened.append(split.eval_season)
        return original(frame, split)

    monkeypatch.setattr(train, "split_matches", spy)
    train.main(["--final"] if final else [])
    assert opened == ["2223", "2324", "2425"] + (["2526", "2627"] if final else [])

    runs = mlflow.search_runs(experiment_names=[EXPERIMENT])
    names = ["final", "validation"] if final else ["validation"]
    assert sorted(runs["tags.mlflow.runName"]) == names
    assert (tmp_path / "mlflow" / "mlflow.db").is_file()
    assert (runs["params.chosen_boosting"].isin(BOOSTING_SETTINGS)).all()
    assert runs["metrics.2425/baseline/mae"].notna().sum() == 1
    if final:
        assert runs["metrics.2526/baseline/mae"].notna().sum() == 1

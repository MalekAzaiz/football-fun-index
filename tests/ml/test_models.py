import numpy as np
import pandas as pd
import pytest

from ml.features import make_features
from ml.models import BASELINE, MODEL_NAMES, make_model


@pytest.mark.parametrize("name", MODEL_NAMES)
def test_model_accepts_gaps_and_is_repeatable(matches: pd.DataFrame, name: str) -> None:
    features = make_features(matches)
    first, second = (
        make_model(name).fit(features, matches["fun_score"]).predict(features) for _ in range(2)
    )
    assert np.isfinite(first).all()
    np.testing.assert_array_equal(first, second)


def test_baseline_predicts_the_training_mean(matches: pd.DataFrame) -> None:
    features = make_features(matches)
    predicted = make_model(BASELINE).fit(features, matches["fun_score"]).predict(features)
    np.testing.assert_allclose(predicted, matches["fun_score"].mean())

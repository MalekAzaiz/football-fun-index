"""The models to compare. The list is short and fixed in advance: no endless tuning."""

from sklearn.base import RegressorMixin
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.features import CATEGORICAL_FEATURES, NUMERIC_FEATURES

BASELINE = "baseline"
LINEAR = "linear"

# Small and medium trees, each learning from squared or absolute errors
BOOSTING_SETTINGS: dict[str, dict[str, object]] = {
    "boosting_small_squared": {"max_leaf_nodes": 4, "loss": "squared_error"},
    "boosting_small_absolute": {"max_leaf_nodes": 4, "loss": "absolute_error"},
    "boosting_medium_squared": {"max_leaf_nodes": 15, "loss": "squared_error"},
    "boosting_medium_absolute": {"max_leaf_nodes": 15, "loss": "absolute_error"},
}
# Cautious on purpose, because the signal is weak: small steps, large leaves
BOOSTING_COMMON: dict[str, object] = {
    "learning_rate": 0.05,
    "max_iter": 100,
    "min_samples_leaf": 50,
    "early_stopping": False,
    "random_state": 0,
}
MODEL_NAMES = [BASELINE, LINEAR, *BOOSTING_SETTINGS]


def make_model(name: str) -> RegressorMixin | Pipeline:
    """Build an untrained model from its name."""
    if name == BASELINE:
        return DummyRegressor(strategy="mean")
    if name == LINEAR:
        return _make_linear()
    return HistGradientBoostingRegressor(
        categorical_features="from_dtype", **BOOSTING_COMMON, **BOOSTING_SETTINGS[name]
    )


def _make_linear() -> Pipeline:
    """Ridge regression. Gaps are filled with averages learned from the training data only."""
    prepare = ColumnTransformer(
        [
            ("numeric", make_pipeline(SimpleImputer(), StandardScaler()), NUMERIC_FEATURES),
            ("categorical", OneHotEncoder(), CATEGORICAL_FEATURES),
        ]
    )
    return make_pipeline(prepare, Ridge(alpha=1.0))

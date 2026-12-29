import numpy as np
import pandas as pd
import pytest

from ml.evaluate import gain_over_baseline, mean_absolute_error


def test_mean_absolute_error() -> None:
    assert mean_absolute_error(pd.Series([10.0, 50.0]), np.array([20.0, 30.0])) == 15.0


def test_gain_is_the_error_saved() -> None:
    dates = pd.Series(pd.to_datetime(["2025-01-04", "2025-01-11", "2025-01-18"]))
    actual = pd.Series([10.0, 20.0, 30.0])
    # the model is always 1 point off, the baseline 4 points
    gain = gain_over_baseline(dates, actual, actual.to_numpy() + 1, actual.to_numpy() - 4)
    assert (gain.value, gain.low, gain.high) == pytest.approx((3.0, 3.0, 3.0))


def test_interval_redraws_whole_weeks() -> None:
    """Saturday and Sunday cancel out: by week the gain is always 0, by match it is not."""
    saturdays = pd.date_range("2025-01-04", periods=20, freq="7D")
    dates = pd.Series(saturdays.append(saturdays + pd.Timedelta(days=1)))
    actual = pd.Series(np.zeros(40))
    predicted = np.array([1.0] * 20 + [3.0] * 20)
    gain = gain_over_baseline(dates, actual, predicted, np.full(40, 2.0))
    assert (gain.value, gain.low, gain.high) == pytest.approx((0.0, 0.0, 0.0))

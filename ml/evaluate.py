"""Measure a model: its mean absolute error, and its gain over the baseline."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Gain:
    """Points of error saved compared with the baseline, with a 95% confidence interval."""

    value: float
    low: float
    high: float


def mean_absolute_error(actual: pd.Series, predicted: np.ndarray) -> float:
    """Average distance between the real and the predicted fun score, in points."""
    return float(np.mean(np.abs(actual.to_numpy() - predicted)))


def gain_over_baseline(
    match_dates: pd.Series,
    actual: pd.Series,
    predicted: np.ndarray,
    baseline: np.ndarray,
    resamples: int = 5000,
    seed: int = 0,
) -> Gain:
    """Compare both models on the same matches (positive: the model is better).

    The interval redraws whole weeks (Monday to Sunday), not single matches, because the
    matches of a week are not fully independent.
    """
    truth = actual.to_numpy()
    saved = np.abs(truth - baseline) - np.abs(truth - predicted)
    week = match_dates.dt.to_period("W-SUN").to_numpy()
    weeks = pd.DataFrame({"week": week, "saved": saved}).groupby("week")["saved"]
    total, count = weeks.sum().to_numpy(), weeks.count().to_numpy()

    random = np.random.default_rng(seed)
    drawn = random.integers(0, len(total), size=(resamples, len(total)))
    gains = total[drawn].sum(axis=1) / count[drawn].sum(axis=1)
    low, high = np.percentile(gains, [2.5, 97.5])
    return Gain(float(saved.mean()), float(low), float(high))

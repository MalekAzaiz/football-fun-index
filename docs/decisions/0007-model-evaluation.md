# 0007 - Model evaluation: validate on three seasons, test once

- Date: 2026-12-29
- Status: accepted

## Context
The model predicts the fun score of a match before kickoff. The features are only weakly
linked to it: on the training seasons, the best correlation we measured is about 0.10. We
expect a gain of a few tenths of a point on an error of about 24, so an unlucky or careless
evaluation could easily hide it, or invent it.

## Decision
- **Metric:** mean absolute error (MAE), in fun score points. It is easy to explain.
- **Baseline:** always predict the mean fun score of the training seasons.
- **Validation:** three splits in time order. Each one learns from all the seasons before
  the season it evaluates: 2022/23, 2023/24, then 2024/25. One season alone is too noisy to
  choose between models. A random split would let the model learn from the future.
- **Models:** the baseline, a ridge regression, and gradient boosting (scikit-learn) with
  four settings fixed in advance. The boosting setting with the lowest average MAE is kept.
- **Test:** 2025/26, opened once with `uv run poe train --final`, after training on 2021/22
  to 2024/25. The task succeeds if the chosen boosting has a lower MAE than the baseline.
- **Extra check:** the same model on 2026/27, still being played. It is reported apart,
  because the season is short and its numbers change with each ingestion.
- **Uncertainty:** the gain over the baseline comes with a 95% confidence interval. It
  redraws whole weeks, because matches of the same week are not fully independent. If the
  interval includes zero, we say so.
- **Missing odds or form:** boosting handles them itself. The ridge regression gets averages
  learned from its training seasons only.

## Consequences
- **Known limit, accepted:** past fun scores are ranked against 2021/22 to 2025/26 (ADR
  0004), so the scale used on early matches includes later seasons. It is a fixed ruler: it
  says nothing about the result of a match. 2026/27 did not help build it, which makes the
  extra check cleaner.
- The first validation split learns from one season only, and early matches of 2021/22 have
  little or no form. Results are reported per season, not only as an average.
- If the test disappoints, we report it. We do not tune again on 2025/26.
- LightGBM is not needed: scikit-learn's boosting is similar, and about 9,000 matches is
  small.

## Results (added after the test, 2026-12-29)
MAE in fun score points; gain over the baseline with its 95% interval.

| Season | Baseline | Boosting (chosen) | Linear |
|---|---|---|---|
| 2025/26, test | 24.37 | 24.33, gain 0.04 (-0.17 to 0.25) | 24.28, gain 0.10 (-0.14 to 0.33) |
| 2026/27 so far, extra check | 24.58 | 24.30, gain 0.29 (-0.04 to 0.58) | 24.14, gain 0.44 (0.05 to 0.81) |

- The chosen boosting beats the baseline on the test, but the interval includes zero: this
  could be luck. Odds and recent form say very little about how fun a match will be.
- The linear model did better than the chosen boosting in four of the five seasons. Which
  model to serve is decided in Phase 4. Choosing the linear one would rely partly on these
  test results, so only matches played after 2026-12-29 could check that choice fairly.

# 0009 - Serve the linear model, from the MLflow registry

- Date: 2026-12-30
- Status: accepted

## Context
The API needs one trained model. ADR 0007 compared a ridge regression and gradient boosting:
both beat the baseline by a few tenths of a point at most, and often by less than luck could
explain.

## Decision
- **Model:** the ridge regression. It did better than the chosen boosting in four of the five
  seasons, and it is simpler and easier to explain.
- **Training:** `uv run poe fit` learns from every played match, including the current season.
  The scores in ADR 0007 remain the reference: with no match kept aside, this final model
  cannot be evaluated.
- **Storage:** each `fit` saves a new version in the local MLflow registry. The label `served`
  marks the one the API loads, so going back to an older version means moving a label.
- **File format:** skops, the default of MLflow. Unlike pickle, it refuses to load types it
  does not know, so a model file cannot run hidden code.
- **Predictions on request:** the API reads the upcoming matches each time, so new fixtures
  appear without a restart. There are only a few matches, so this is fast enough.

## Consequences
- **Known limit:** this choice relies partly on the 2025/26 test results, so they are no longer
  a fair test of it. Only matches played after 2026-12-29 can be. Fixtures keep their id once
  played, which makes that check possible.
- Predictions stay close to the average. The ranking says more than the exact number, and even
  the ranking is only slightly better than chance.
- After a new `fit`, the API must be restarted to load the new version. (No longer true since
  [ADR 0012](0012-airflow.md).)
- The registry stores local file paths. Docker (T4.4) will need its own way to reach the model.

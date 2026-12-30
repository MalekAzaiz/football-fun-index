# 0010 - The dashboard gets its predictions from the API

- Date: 2026-12-30
- Status: accepted

## Context
The dashboard now ranks the upcoming matches by predicted fun. It could load the model itself,
or ask the prediction API (T4.2).

## Decision
- **Predictions come from the API** (`GET /upcoming`). The model, its features and the rule that
  hides started matches stay in one place, and the dashboard does not need MLflow.
- **Team form and odds come from the warehouse,** like the other dashboard data. The table
  `fct_match_preview` covers past and upcoming matches, so both show the same block.
- **Form is shown with percentiles,** next to the real averages. Splitting a bar between the two
  teams would hide that both numbers are high. They use the method and reference seasons of the
  fun score (ADR 0004), and only the dashboard reads them: they are not features.
- **The address is a setting:** `API_URL`, this computer by default. In Docker (T4.4) it will be
  the name of the API service.

## Consequences
- The upcoming page needs `uv run poe api` in another terminal. Without it, the page says what
  to run, and the past matches still work.
- The dashboard shows what the model uses, not the weight of each number in a prediction.
- Past matches show no predicted score: the model learned from them, so it would look better
  than it is.

# Football Fun Index

[![CI](https://github.com/MalekAzaiz/football-fun-index/actions/workflows/ci.yml/badge.svg)](https://github.com/MalekAzaiz/football-fun-index/actions/workflows/ci.yml)

**How fun will this match be?** This project gives every football match a fun score from 0 to
100, then predicts that score before kickoff. It covers the five biggest European leagues since
2021/22: more than 9,600 matches, from the raw files to an API and a dashboard.

**Try it: [dashboard](https://dashboard-xslfwifhxa-ew.a.run.app) and [API](https://api-xslfwifhxa-ew.a.run.app/docs)**.
The first page can take several seconds: the app sleeps when nobody uses it.

![Upcoming matches ranked by predicted fun, with the form of both teams](docs/images/upcoming.png)
*The matches of 1 to 4 January 2027, ranked before kickoff.*

![Ten teams ranked from most to least fun, next to the chart of one team](docs/images/teams.png)
*The most fun teams of the 2026/27 season so far, in the Premier League and La Liga.*

## What it shows
| Skill | In this project |
|---|---|
| **Ingestion** | [Dated snapshots](ingestion/football_data.py) that are never overwritten. Running it again stores nothing twice. |
| **Data modelling** | [dbt](transform/models) in three layers (staging, intermediate, marts), on DuckDB and [BigQuery](docs/decisions/0013-bigquery-target.md) with the same models. |
| **Data quality** | [dbt tests](transform/tests), including one that proves team form uses only earlier matches. |
| **Machine learning** | [Evaluation in time order](ml/evaluate.py) against a simple baseline, with a confidence interval. Runs and model versions are kept in MLflow. |
| **Serving** | A [FastAPI](serving/api) prediction service, and a [Streamlit](serving/dashboard) dashboard that calls it. |
| **Orchestration** | Two [Airflow DAGs](orchestration/dags): new data twice a day, a new model every week. |
| **Infrastructure** | The Google Cloud resources are described with [Terraform](infra/terraform): scheduled Cloud Run jobs refresh the data and the model, and two public services show them. Service accounts have few rights and no key. |
| **Delivery** | [Docker Compose](docker-compose.yml) starts everything. [GitHub Actions](.github/workflows/ci.yml) runs the tests, the dbt build and the Docker build, then puts each new version online, [without a stored key](docs/decisions/0017-deployment.md). |

Each design choice has a short [decision record](docs/decisions/) that says why.

## How fun is defined
No football dataset has a "fun" column, so the project builds one. The score averages four
categories, each ranked against 8,907 past matches:

| Category | Question | Tottenham 3-4 Chelsea, 2024/25 |
|---|---|---|
| **Action** | Were there many goals? | 98 |
| **Thriller** | Was the result close? | 77 |
| **Twists** | Did the match turn around after half-time? | 96 |
| **Openness** | Did both teams have shots on target? | 89 |
| **Fun score** | More fun than what share of matches? | **99.5** |

A match decided by half-time that never came back to life cannot score above 50.

![The score of Tottenham 3-4 Chelsea, explained by category](docs/images/past-match.png)

The definition was compared with 42 matches rated by hand: the rank correlation is 0.80. This is
optimistic, because the same matches helped to choose the formula. See the
[full definition](docs/decisions/0004-fun-score-definition.md) and the
[most and least fun matches](docs/fun-score.md).

## Results
The model knows only what is known before kickoff: the recent form of both teams and the
bookmaker odds. The baseline always predicts the average score. The numbers are the average error,
in fun score points, on matches the models never saw:

| Season | Baseline | Boosting | Linear |
|---|---|---|---|
| 2025/26, the test | 24.37 | 24.33 | 24.28 |
| 2026/27 up to 27 December, extra check | 24.58 | 24.30 | 24.14 |

**The models barely beat the baseline.** Boosting was chosen before the test, and its gain is only
0.04 points (95% interval: -0.17 to 0.25), so it could be luck. Form and odds say very little about
how fun a match will be. The ranking is a light hint, and the dashboard says so.

What makes this result trustworthy:
- The rules were [written down before the test](docs/decisions/0007-model-evaluation.md), and the
  test season was opened once.
- Nothing was tuned again after a disappointing result.
- The API serves the linear model: it did better in four of the five seasons, and it is simpler.
  That choice relies partly on the test results, so only
  [later matches can check it fairly](docs/decisions/0009-served-model.md).

## Architecture
```mermaid
flowchart TD
    A[football-data.co.uk] --> B[Ingestion<br/>Python]
    B --> C[(Raw CSV<br/>snapshots)]
    C --> D[dbt on DuckDB<br/>clean, score, features]
    D --> E[Training<br/>scikit-learn]
    E --> F[(MLflow<br/>model versions)]
    F --> G[FastAPI<br/>predictions]
    D --> G
    G --> H[Streamlit<br/>dashboard]
    D --> H
```
Data flows one way: each layer reads only the output of the layers before it. Airflow can run it on
a schedule: ingestion and dbt twice a day, training every week.

## Quickstart
With Docker, one command downloads the data, trains the model and starts everything:
```bash
docker compose up
```
The first run takes several minutes. Then open:
- the dashboard: http://localhost:8501
- the API: http://localhost:8000/docs
- MLflow: http://localhost:5000

Between two match days, the list of upcoming matches can be empty. To refresh the fixtures and the
model, run the command again. To do it on a schedule, add Airflow, on http://localhost:8080:
```bash
docker compose --profile airflow up
```
If a port is taken, set `API_PORT`, `DASHBOARD_PORT`, `MLFLOW_PORT` or `AIRFLOW_PORT`.

Without Docker, with [uv](https://docs.astral.sh/uv/), step by step:
```bash
uv sync
uv run poe check       # lint + tests
uv run poe ingest      # download the raw CSV snapshots
uv run poe transform   # dbt build: models and tests in DuckDB
uv run poe train       # compare the models on past seasons
uv run poe fit         # train the model to serve on every played match
uv run poe api         # predictions for the next matches, on http://localhost:8000/docs
uv run poe dashboard   # past matches, teams and upcoming matches, or double-click dashboard.bat
```
Keep the API running in its own terminal: the dashboard asks it for the upcoming matches.

## Next steps
Not built yet, and planned in the [roadmap](docs/ROADMAP.md):
- **Live fun-o-meter:** the score minute by minute during a match, with Redpanda (Kafka API).

## Built with Claude Code
I built this project with **Claude Code** as a pair programmer, under an explicit workflow: a
roadmap of small tasks with acceptance criteria, a plan approved before any code, and tests on
every change. The [progress log](docs/PROGRESS.md) tells what was done and checked at each step.

## Data and license
Match results, statistics and odds come from
[football-data.co.uk](https://www.football-data.co.uk). Why this source: see
[ADR 0002](docs/decisions/0002-data-source-football-data.md).

The code is under the [MIT license](LICENSE). The data is not included, and stays under the terms
of its source.

The [club logos](serving/dashboard/logos) are trademarks of their clubs, and the MIT license does
not cover them. They only help to recognise the teams: this project has no link with the clubs. The
files come from [football-logos](https://github.com/luukhopman/football-logos). A club that wants
its logo removed can open an issue.

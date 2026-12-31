# 0011 - Run everything with Docker Compose

- Date: 2026-12-30
- Status: accepted

## Context
Someone who clones the project should see predictions with one command. That needs data, tables
and a model before the API and the dashboard can start. The model registry also stores absolute
file paths (ADR 0009), so a model trained on one computer cannot be loaded from another place.

## Decision
- **`docker compose up` does it all.** A `pipeline` service downloads the data, builds the tables
  and trains the model, then stops. The API, the dashboard and MLflow start only if it succeeds.
- **One image for the four services.** They share the same code and packages.
- **One shared volume for the data and the models.** The model is trained and loaded at the same
  path, inside Docker, so the stored paths are right. It is separate from the local `data/`.
- **A failed download does not stop a refresh.** If there is already data, the pipeline continues
  with it. The first run needs the connection.
- **Careful defaults:** the services do not run as root, the ports are open on this computer only,
  and `.dockerignore` lets nothing in unless it is listed, so no data and no `.env`.

## Consequences
- Running `docker compose up` again refreshes the fixtures and saves a new model version. An API
  that is still running shows the new fixtures, but keeps its model until it restarts (no longer
  true since [ADR 0012](0012-airflow.md)). Doing this on a schedule comes with Airflow (T5.1).
- The image is large, about 2 GB: every service carries the packages of the others. One image per
  service would be smaller, but there would be four to maintain.
- A shared volume works on one machine only. In the cloud, the warehouse moves to BigQuery (T5.2)
  and the services will need another way to reach the model.

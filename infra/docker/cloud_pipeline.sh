#!/bin/sh
# The scheduled run on Google Cloud (ADR 0015): `sh cloud_pipeline.sh [--retrain]`.
# Works on a copy of the bucket, because DuckDB and SQLite need a real disk. The results are
# copied back only if every step passed, so a failed run leaves the online data as it was.
set -e

bucket="${BUCKET_DIR:-/mnt/bucket}"

cp -r "$bucket/." data/

python -m ingestion.football_data
(cd transform && dbt build)
if [ "$1" = "--retrain" ] || [ ! -f data/mlflow/mlflow.db ]; then
    python -m ml.fit
fi

# Raw snapshots and saved models never change: only the new ones are copied. The two databases
# go last, so that they never point to a file that is not there yet.
mkdir -p "$bucket/raw" "$bucket/mlflow/artifacts"
cp -r --update=none data/raw/. "$bucket/raw/"
cp -r --update=none data/mlflow/artifacts/. "$bucket/mlflow/artifacts/"
cp data/mlflow/mlflow.db "$bucket/mlflow/mlflow.db"
cp data/warehouse.duckdb "$bucket/warehouse.duckdb"
echo "The new data is online."

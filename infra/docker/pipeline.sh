#!/bin/sh
# Download the data, build the tables, train the model. Run by `docker compose up`.
set -e

if ! python -m ingestion.football_data; then
    if [ ! -f data/warehouse.duckdb ]; then
        echo "ERROR: the download failed and there is no data yet. Check the connection and retry."
        exit 1
    fi
    echo "WARNING: the download failed. Continuing with the data already here."
fi

(cd transform && dbt build)
python -m ml.fit

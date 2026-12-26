#!/usr/bin/env bash
# Rebuild the dashboard's data from the source CSVs: load -> model and test -> export.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
export DBT_PROFILES_DIR=dbt DBT_PROJECT_DIR=dbt DBT_TARGET_PATH="$PWD/build/target" DBT_LOG_PATH="$PWD/build/logs"
export ATLAS_DB="$PWD/build/atlas.duckdb"
python pipeline/load.py
dbt build          # runs every model and test; stops here if a test fails
python pipeline/export.py
python -m pytest -q tests

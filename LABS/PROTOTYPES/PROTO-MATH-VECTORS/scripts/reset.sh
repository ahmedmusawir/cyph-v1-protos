#!/usr/bin/env bash
# Resets ONLY this prototype: drops and rebuilds schema pmv in the dedicated local
# database, then reloads the fixtures. The guard verifies the endpoint before
# connecting and the server/database identity before the DROP. It never touches
# the PostgreSQL service, another database or another schema.
set -euo pipefail
. "$(dirname "$0")/guard.sh"
pmv_guard
cd "$PMV_ROOT"
sha256sum --quiet -c fixtures/FIXTURES_SHA256.txt || { echo "Fixture files do not match fixtures/FIXTURES_SHA256.txt" >&2; exit 2; }
"${PMV_PSQL[@]}" -c 'DROP SCHEMA IF EXISTS pmv CASCADE'
for f in 00_schema 10_half_even 20_calc_row 30_calc_set 40_float8 50_load; do
  "${PMV_PSQL[@]}" -f "sql/$f.sql"
done
echo "Schema pmv rebuilt and fixtures loaded in $PMV_DB on $PMV_HOST:$PMV_PORT."

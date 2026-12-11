#!/usr/bin/env bash
# TEST HARNESS ONLY: returns the dedicated database to EMPTY and installs the
# schema, so a campaign starts from nothing. Runs as the owner role, never as
# the runtime role, and is not part of the pipeline: the pipeline has no
# truncate-and-reload path. The guard verifies endpoint and identity first.
set -euo pipefail
. "$(dirname "$0")/guard.sh"
prd_guard owner
cd "$PRD_ROOT"
"${PRD_PSQL[@]}" -c 'DROP SCHEMA IF EXISTS refdata CASCADE'
LEFT="$("${PRD_PSQL[@]}" -At -c "select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname not like 'pg\_%' and n.nspname <> 'information_schema'")"
echo "database $PRD_DB emptied: $LEFT user relations remain"
[ "$LEFT" = 0 ] || { echo "database is not empty" >&2; exit 2; }
"${PRD_PSQL[@]}" -f sql/10_schema.sql
"${PRD_PSQL[@]}" -f sql/20_functions.sql
echo "schema installed: $("${PRD_PSQL[@]}" -At -c "select count(*) || ' releases, ' || (select count(*) from refdata.price) || ' prices, ' || (select count(*) from refdata.audit) || ' audit rows' from refdata.release")"

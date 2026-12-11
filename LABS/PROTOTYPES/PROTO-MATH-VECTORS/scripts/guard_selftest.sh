#!/usr/bin/env bash
# Demonstrates the connection guard. Read-only; changes nothing in any database.
# Exit 0 only if every case behaves as required.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; RC=0
echo "Case 1 — hostile inherited environment is discarded"
T1="$(PGHOST=db.example.invalid PGPORT=6543 PGDATABASE=postgres PGUSER=postgres PGSERVICE=prod \
      DATABASE_URL='postgresql://someone@db.example.invalid:5432/postgres' SUPABASE_DB_URL='postgresql://x@db.example.invalid/postgres' \
      bash -c '. "$1/guard.sh"; pmv_guard; "${PMV_PSQL[@]}" -At -F" " -c "select current_database(), current_user, host(inet_server_addr()), inet_server_port()"; echo "leftover: ${DATABASE_URL:-none} ${PGSERVICE:-none} ${SUPABASE_DB_URL:-none}"' _ "$HERE" 2>&1)"
echo "$T1"
[ "$T1" = "cyph_proto_math_vectors cyph_pmv_runtime 127.0.0.1 5432
leftover: none none none" ] && echo "  -> PASS" || { echo "  -> FAIL"; RC=1; }

echo "Case 2 — the constants cannot be overridden (read-only variables)"
T2="$(bash -c '. "$1/guard.sh"; PMV_DB=postgres; echo "PMV_DB is now $PMV_DB"' _ "$HERE" 2>&1)"
echo "$T2"
echo "$T2" | grep -q 'readonly variable' && echo "  -> PASS" || { echo "  -> FAIL"; RC=1; }

echo "Case 3 — identity check refuses a different database on the same server"
T3="$(bash -c '. "$1/guard.sh"; pmv_guard_pre; PMV_PSQL=(psql -X -w -q -v ON_ERROR_STOP=1 -h 127.0.0.1 -p 5432 -U cyph_pmv_runtime -d postgres); pmv_guard_post; echo "NOT REFUSED"' _ "$HERE" 2>&1)"; C3=$?
echo "$T3" | sed -E 's/(password[^ ]* )[^ ]+/\1***/I'; echo "exit status $C3"
{ [ $C3 -eq 3 ] && ! echo "$T3" | grep -q 'NOT REFUSED'; } && echo "  -> PASS" || { echo "  -> FAIL"; RC=1; }

echo "Case 4 — static scan: no .env loading and no gcloud command in this module's code (comments excluded)"
T4="$(grep -nE '(^|[^a-zA-Z_])gcloud |source .*\.env|\. .*\.env($| )|dotenv' "$HERE"/*.sh "$HERE"/*.py "$HERE"/../sql/*.sql | grep -v 'guard_selftest.sh' | grep -vE '^[^:]+:[0-9]+:[[:space:]]*(#|--)' || true)"
[ -z "$T4" ] && echo "none found  -> PASS" || { echo "$T4"; echo "  -> FAIL"; RC=1; }
exit $RC

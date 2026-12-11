#!/usr/bin/env bash
# Demonstrates the connection guard. Read-only; changes nothing in any database.
# Exit 0 only if every case behaves as required.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; RC=0
verdict() { if [ "$1" = ok ]; then echo "  -> PASS"; else echo "  -> FAIL"; RC=1; fi; }
EP="$(bash -c '. "$1/guard.sh"; echo "$PRD_HOST $PRD_PORT $PRD_KIND"' _ "$HERE")"; read -r HOST PORT KIND <<< "$EP"
ADDR="$HOST"; [ "$KIND" = socket ] && ADDR=socket
GOOD="cyph_proto_refdata|cyph_prd_runtime|cyph_prd_runtime|f|$ADDR|$PORT"

echo "Case 1 — hostile inherited environment is discarded; the guard still reaches only the dedicated database"
T="$(PGHOST=db.example.invalid PGPORT=6543 PGDATABASE=cyph_proto_math_vectors PGUSER=postgres PGSERVICE=prod \
     DATABASE_URL='postgresql://someone@db.example.invalid:5432/postgres' SUPABASE_DB_URL='postgresql://x@db.example.invalid/postgres' \
     bash -c '. "$1/guard.sh"; prd_guard runtime; "${PRD_PSQL[@]}" -At -F" " -c "select current_database(), current_user"; echo "leftover: ${DATABASE_URL:-none} ${PGSERVICE:-none} ${SUPABASE_DB_URL:-none}"' _ "$HERE" 2>&1)"
echo "$T"; [ "$T" = "cyph_proto_refdata cyph_prd_runtime
leftover: none none none" ] && verdict ok || verdict bad

echo "Case 2 — database and role names cannot be overridden (read-only variables)"
T="$(bash -c '. "$1/guard.sh"; PRD_DB=postgres; echo "PRD_DB is now $PRD_DB"' _ "$HERE" 2>&1)"
echo "$T"; echo "$T" | grep -q 'readonly variable' && verdict ok || verdict bad

echo "Case 3 — cyph_proto_math_vectors as target: refused by name BEFORE any connection (psql is replaced by a counter and must not be called)"
T="$(bash -c '. "$1/guard.sh"; prd_guard_pre runtime; CALLS=0; psql() { CALLS=$((CALLS+1)); echo "psql was called"; }
     PRD_PSQL=(psql -X -w -q -h "$PRD_HOST" -p "$PRD_PORT" -U "$PRD_ROLE" -d cyph_proto_math_vectors); prd_guard_post; echo "NOT REFUSED"' _ "$HERE" 2>&1)"; C=$?
echo "$T"; echo "exit status $C"
{ [ $C -eq 3 ] && echo "$T" | grep -q 'refusing cyph_proto_math_vectors by name' && ! echo "$T" | grep -qE 'psql was called|NOT REFUSED'; } && verdict ok || verdict bad

echo "Case 4 — identity comparison (pure function, fed identity strings)"
try() { bash -c '. "$1/guard.sh"; prd_identity_verdict "$2" cyph_prd_runtime; echo ACCEPTED' _ "$HERE" "$1" 2>&1; }
T="$(try "$GOOD")";                                              echo "correct identity:        $T"; [ "$T" = ACCEPTED ] && verdict ok || verdict bad
T="$(try "cyph_proto_math_vectors|${GOOD#*|}")";                  echo "math database identity:  $T"; echo "$T" | grep -q 'refusing cyph_proto_math_vectors by name' && verdict ok || verdict bad
T="$(try "postgres|${GOOD#*|}")";                                 echo "other database:          $T"; echo "$T" | grep -q 'unexpected server identity' && verdict ok || verdict bad
T="$(try "cyph_proto_refdata|cyph_prd_runtime|cyph_prd_runtime|t|$ADDR|$PORT")"; echo "superuser session:       $T"; echo "$T" | grep -q 'unexpected server identity' && verdict ok || verdict bad
T="$(try "cyph_proto_refdata|cyph_prd_runtime|cyph_prd_runtime|f|10.0.0.5|$PORT")"; echo "non-local server address: $T"; echo "$T" | grep -q 'unexpected server identity' && verdict ok || verdict bad

echo "Case 5 — endpoint file values that are not local are refused before connecting"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
for H in db.example.invalid 0.0.0.0 192.168.1.10 localhost; do
  printf 'host=%s\nport=5432\n' "$H" > "$TMP/refdata.endpoint"
  T="$(REFDATA_CONFIG_DIR="$TMP" bash -c '. "$1/guard.sh"; echo "NOT REFUSED"' _ "$HERE" 2>&1)"; C=$?
  echo "host=$H: $T (exit $C)"; { [ $C -eq 3 ] && ! echo "$T" | grep -q 'NOT REFUSED'; } && verdict ok || verdict bad
done
T="$(REFDATA_CONFIG_DIR="$HERE/../config" bash -c '. "$1/guard.sh"; echo "NOT REFUSED"' _ "$HERE" 2>&1)"; C=$?
echo "config directory inside the module: $T (exit $C)"; { [ $C -eq 3 ] && echo "$T" | grep -q 'outside the module'; } && verdict ok || verdict bad

echo "Case 6 — a different database on the same server cannot be logged in to with the normal passfile"
T="$(bash -c '. "$1/guard.sh"; prd_guard_pre runtime; PRD_PSQL=(psql -X -w -q -v ON_ERROR_STOP=1 -h "$PRD_HOST" -p "$PRD_PORT" -U "$PRD_ROLE" -d postgres); prd_guard_post; echo "NOT REFUSED"' _ "$HERE" 2>&1)"; C=$?
echo "$T" | sed -E 's/(password[^ ]* )[^ ]+/\1***/I'; echo "exit status $C"
{ [ $C -eq 3 ] && ! echo "$T" | grep -q 'NOT REFUSED'; } && verdict ok || verdict bad

echo "Case 7 — static scan: no .env loading and no gcloud command in this module's code (comments excluded)"
T="$(grep -nE '(^|[^a-zA-Z_])gcloud |source .*\.env|\. .*\.env($| )|dotenv' "$HERE"/*.sh "$HERE"/*.py "$HERE"/../sql/*.sql "$HERE"/../sql/control/*.sql | grep -v 'guard_selftest.sh' | grep -vE '^[^:]+:[0-9]+:[[:space:]]*(#|--)' || true)"
[ -z "$T" ] && { echo "none found"; verdict ok; } || { echo "$T"; verdict bad; }

echo "Case 8 — static scan: every shell script that runs psql sources guard.sh (only setup_admin.sh, the documented bootstrap, may not)"
T="$(for f in "$HERE"/*.sh; do b="$(basename "$f")"; case "$b" in guard.sh|guard_selftest.sh|setup_admin.sh) continue ;; esac
      if grep -qE '(^|[^a-zA-Z_])psql |PRD_PSQL' "$f" && ! grep -qE '^\. .*guard\.sh"?$' "$f"; then echo "$b runs psql without the guard"; fi; done)"
[ -z "$T" ] && { echo "none found"; verdict ok; } || { echo "$T"; verdict bad; }
T="$(grep -lE 'psql|subprocess.*pg_|psycopg' "$HERE"/*.py | grep -v run_lookups.py || true)"
echo "python scripts that open a database connection themselves: ${T:-none}"; [ -z "$T" ] && verdict ok || verdict bad
exit $RC

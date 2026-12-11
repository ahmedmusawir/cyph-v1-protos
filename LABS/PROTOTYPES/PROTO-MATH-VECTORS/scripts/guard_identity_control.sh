#!/usr/bin/env bash
# GUARD-IDENTITY-CONTROL-01 — QA rework RW-2.
# Proves the guard's server-identity comparison itself, not just a failed login:
# the runtime role logs in SUCCESSFULLY, read-only, to a different existing
# database (postgres) on the same local server, and the unmodified
# pmv_guard_post must then refuse with exit 3 and "unexpected server identity".
#
# Narrow by construction:
#   * A control only. No runtime script calls it and it runs no fixture, reset or
#     grading step. guard.sh is sourced unmodified; there is no target option.
#   * The wrong database is a fixed constant below, on the same fixed loopback
#     endpoint and role as the guard. Nothing is created or written in any database
#     (the sessions are forced read-only).
#   * The normal pgpass names only the prototype database, so a login elsewhere
#     normally has no password (guard self-test case 3). This control derives a
#     temporary passfile from it with a wildcard database field: mode 0600, outside
#     the repo, never printed, removed on success, failure and interruption.
# Exit 0 only if login succeeded AND the identity check refused with exit 3.
set -uo pipefail
. "$(dirname "$0")/guard.sh"
readonly CTL_ID=GUARD-IDENTITY-CONTROL-01 CTL_WRONG_DB=postgres
pmv_guard_pre
cd "$PMV_ROOT"
OUT="evidence/control/$CTL_ID-$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$OUT" || exit 2
umask 077
TMPPASS="$(mktemp "$(dirname "$PMV_PASSFILE")/.identity-control.XXXXXXXX")" || exit 2
trap 'rm -f "$TMPPASS"' EXIT
trap 'exit 130' INT TERM HUP
# Third field (database) -> "*". The file content is never echoed.
sed -E 's/^([^:]*:[^:]*:)[^:]*:/\1*:/' "$PMV_PASSFILE" > "$TMPPASS" || exit 2
chmod 600 "$TMPPASS"
WRONG_PSQL=(psql -X -w -q -v ON_ERROR_STOP=1 -h "$PMV_HOST" -p "$PMV_PORT" -U "$PMV_ROLE" -d "$CTL_WRONG_DB")
RC=0
(
  echo "control: $CTL_ID   started_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "temporary passfile: mode $(stat -c %a "$TMPPASS"), owner $(stat -c %U "$TMPPASS"), $(wc -l < "$TMPPASS") line(s), wildcard database field: $(grep -c "^$PMV_HOST:$PMV_PORT:\*:$PMV_ROLE:" "$TMPPASS") (contents not shown)"

  echo; echo "Step A — baseline: with the NORMAL passfile the wrong database cannot even be logged in to (existing fail-closed check)"
  A_OUT="$( ( PMV_PSQL=("${WRONG_PSQL[@]}"); pmv_guard_post; echo "NOT REFUSED" ) 2>&1 )"; A_RC=$?
  echo "$A_OUT"; echo "exit status: $A_RC"
  { [ $A_RC -eq 3 ] && echo "$A_OUT" | grep -q 'cannot connect'; } && echo "  -> as expected (connection failure, exit 3)" || { echo "  -> UNEXPECTED"; RC=1; }

  echo; echo "Step B — proof of SUCCESSFUL authentication to the wrong database (read-only session, temporary passfile)"
  B_OUT="$(PGPASSFILE="$TMPPASS" PGOPTIONS='-c default_transaction_read_only=on' "${WRONG_PSQL[@]}" -At -c "
     select 'authenticated session: database=' || current_database() || ' session_user=' || session_user
            || ' server=' || host(inet_server_addr()) || ':' || inet_server_port()
            || ' backend_pid=' || pg_backend_pid() || ' transaction_read_only=' || current_setting('transaction_read_only');
     select 'pg_stat_activity (own backend): datname=' || datname || ' usename=' || usename || ' state=' || state
            || ' backend_start=' || backend_start from pg_stat_activity where pid = pg_backend_pid();" 2>&1)"; B_RC=$?
  echo "$B_OUT"; echo "psql exit status: $B_RC"
  { [ $B_RC -eq 0 ] && echo "$B_OUT" | grep -q "^authenticated session: database=$CTL_WRONG_DB session_user=$PMV_ROLE .*transaction_read_only=on"; } \
    && echo "  -> login SUCCEEDED on database '$CTL_WRONG_DB' as $PMV_ROLE" || { echo "  -> login did NOT succeed; RW-2 not satisfied"; RC=1; }

  echo; echo "Step C — the unmodified pmv_guard_post on that same successful connection"
  C_OUT="$( ( export PGPASSFILE="$TMPPASS" PGOPTIONS='-c default_transaction_read_only=on'
              PMV_PSQL=("${WRONG_PSQL[@]}"); pmv_guard_post; echo "NOT REFUSED" ) 2>&1 )"; C_RC=$?
  echo "$C_OUT"; echo "exit status: $C_RC"
  [ $C_RC -eq 3 ] && echo "  -> assert exit code 3: PASS" || { echo "  -> assert exit code 3: FAIL"; RC=1; }
  echo "$C_OUT" | grep -q 'unexpected server identity' && echo "  -> assert output contains \"unexpected server identity\": PASS" || { echo "  -> assert message: FAIL"; RC=1; }
  echo "$C_OUT" | grep -q "unexpected server identity: $CTL_WRONG_DB|$PMV_ROLE|$PMV_ROLE|f|$PMV_HOST|$PMV_PORT|" \
    && echo "  -> the rejected identity was read from the server after login (database=$CTL_WRONG_DB): PASS" || { echo "  -> identity string: FAIL"; RC=1; }
  echo "$C_OUT" | grep -q 'NOT REFUSED' && { echo "  -> guard did not stop execution: FAIL"; RC=1; }

  echo; echo "Step D — the normal guard is unchanged and still accepts only the prototype database"
  ( pmv_guard ) && echo "pmv_guard on the fixed target: accepted (exit 0)" || { echo "pmv_guard on the fixed target: FAIL"; RC=1; }
  echo "guard.sh sha256: $(sha256sum scripts/guard.sh | cut -d' ' -f1)"
  rm -f "$TMPPASS"; [ ! -e "$TMPPASS" ] && echo "temporary passfile removed: yes" || { echo "temporary passfile removed: NO"; RC=1; }
  echo "finished_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  [ $RC -eq 0 ] && echo "$CTL_ID: PASS — successful login, then identity refusal with exit 3" || echo "$CTL_ID: NOT SATISFIED"
  exit $RC
) > "$OUT/control.log" 2>&1
RC=$?
# Leak check: the credential must not appear in the evidence. Read into a variable, never printed.
PW="$(head -1 "$PMV_PASSFILE" | sed -E 's/^([^:]*:){4}//')"
if [ -n "$PW" ] && grep -qF -- "$PW" "$OUT/control.log"; then
  rm -f "$OUT/control.log"; echo "credential appeared in the control output; log discarded" > "$OUT/control.log"; RC=2
else echo "leak check: credential not present in this log" >> "$OUT/control.log"; fi
unset PW
cat "$OUT/control.log"
echo "$RC" > "$OUT/exit_code.txt"
( cd "$OUT" && sha256sum control.log exit_code.txt > EVIDENCE_SHA256.txt ); chmod -R a-w "$OUT"
exit "$RC"

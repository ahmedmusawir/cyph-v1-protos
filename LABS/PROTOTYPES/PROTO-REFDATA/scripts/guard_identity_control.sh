#!/usr/bin/env bash
# GUARD-IDENTITY-CONTROL — the math-module control, ported.
# Proves the guard's server-identity comparison itself, not just a failed login:
# the runtime role logs in SUCCESSFULLY, read-only, to a different existing
# database (postgres) on the same local server, and the unmodified
# prd_guard_post must then refuse with exit 3 and "unexpected server identity".
#
# Narrow by construction:
#   * A control only. No pipeline script calls it; it loads and publishes nothing.
#     guard.sh is sourced unmodified; there is no target option.
#   * The wrong database is a fixed constant, on the same local endpoint and role.
#     Nothing is created or written anywhere (the sessions are forced read-only).
#   * The normal pgpass names only the prototype database, so a login elsewhere
#     normally has no password (guard self-test case 6). This control derives a
#     temporary passfile with a wildcard database field: mode 0600, outside the
#     module, never printed, removed on success, failure and interruption.
# Usage: guard_identity_control.sh OUT_DIR
# Exit 0 only if login succeeded AND the identity check refused with exit 3.
set -uo pipefail
. "$(dirname "$0")/guard.sh"
readonly CTL_ID=GUARD-IDENTITY-CONTROL CTL_WRONG_DB=postgres
prd_guard_pre runtime
OUT="${1:?out dir}"; mkdir -p "$OUT" || exit 2
umask 077
TMPPASS="$(mktemp "$PRD_CONFIG_DIR/.identity-control.XXXXXXXX")" || exit 2
trap 'rm -f "$TMPPASS"' EXIT
trap 'exit 130' INT TERM HUP
sed -E 's/^(.*):cyph_proto_refdata:(cyph_prd_[a-z]+:[^:]*)$/\1:*:\2/' "$PRD_PASSFILE" > "$TMPPASS" || exit 2
chmod 600 "$TMPPASS"
WRONG_PSQL=(psql -X -w -q -v ON_ERROR_STOP=1 -h "$PRD_HOST" -p "$PRD_PORT" -U "$PRD_ROLE" -d "$CTL_WRONG_DB")
ADDR="$PRD_HOST"; [ "$PRD_KIND" = socket ] && ADDR=socket
RC=0
(
  echo "control: $CTL_ID"
  echo "endpoint: $PRD_KIND $PRD_HOST port $PRD_PORT"
  echo "temporary passfile: mode $(stat -c %a "$TMPPASS"), $(wc -l < "$TMPPASS") line(s), wildcard database lines: $(grep -c ':\*:cyph_prd_' "$TMPPASS") (contents not shown)"

  echo; echo "Step A — baseline: with the NORMAL passfile the wrong database cannot even be logged in to"
  A_OUT="$( ( PRD_PSQL=("${WRONG_PSQL[@]}"); prd_guard_post; echo "NOT REFUSED" ) 2>&1 )"; A_RC=$?
  echo "$A_OUT"; echo "exit status: $A_RC"
  { [ $A_RC -eq 3 ] && echo "$A_OUT" | grep -q 'cannot connect'; } && echo "  -> as expected (connection failure, exit 3)" || { echo "  -> UNEXPECTED"; RC=1; }

  echo; echo "Step B — proof of SUCCESSFUL authentication to the wrong database (read-only session, temporary passfile)"
  B_OUT="$(PGPASSFILE="$TMPPASS" PGOPTIONS='-c default_transaction_read_only=on' "${WRONG_PSQL[@]}" -At -c "
     select 'authenticated session: database=' || current_database() || ' session_user=' || session_user
            || ' server=' || coalesce(host(inet_server_addr()), 'socket') || ':' || current_setting('port')
            || ' transaction_read_only=' || current_setting('transaction_read_only');
     select 'pg_stat_activity (own backend): datname=' || datname || ' usename=' || usename || ' state=' || state
       from pg_stat_activity where pid = pg_backend_pid();" 2>&1)"; B_RC=$?
  echo "$B_OUT"; echo "psql exit status: $B_RC"
  { [ $B_RC -eq 0 ] && echo "$B_OUT" | grep -q "^authenticated session: database=$CTL_WRONG_DB session_user=$PRD_ROLE .*transaction_read_only=on"; } \
    && echo "  -> login SUCCEEDED on database '$CTL_WRONG_DB' as $PRD_ROLE" || { echo "  -> login did NOT succeed; control not satisfied"; RC=1; }

  echo; echo "Step C — the unmodified prd_guard_post on that same successful connection"
  C_OUT="$( ( export PGPASSFILE="$TMPPASS" PGOPTIONS='-c default_transaction_read_only=on'
              PRD_PSQL=("${WRONG_PSQL[@]}"); prd_guard_post; echo "NOT REFUSED" ) 2>&1 )"; C_RC=$?
  echo "$C_OUT"; echo "exit status: $C_RC"
  [ $C_RC -eq 3 ] && echo "  -> assert exit code 3: PASS" || { echo "  -> assert exit code 3: FAIL"; RC=1; }
  echo "$C_OUT" | grep -qF "unexpected server identity: $CTL_WRONG_DB|$PRD_ROLE|$PRD_ROLE|f|$ADDR|$PRD_PORT" \
    && echo "  -> the rejected identity was read from the server after login (database=$CTL_WRONG_DB): PASS" || { echo "  -> identity string: FAIL"; RC=1; }
  echo "$C_OUT" | grep -q 'NOT REFUSED' && { echo "  -> guard did not stop execution: FAIL"; RC=1; }

  echo; echo "Step D — the normal guard is unchanged and still accepts only the prototype database"
  ( prd_guard runtime ) && echo "prd_guard on the fixed target: accepted (exit 0)" || { echo "prd_guard on the fixed target: FAIL"; RC=1; }
  echo "guard.sh sha256: $(sha256sum "$PRD_ROOT/scripts/guard.sh" | cut -d' ' -f1)"
  rm -f "$TMPPASS"; [ ! -e "$TMPPASS" ] && echo "temporary passfile removed: yes" || { echo "temporary passfile removed: NO"; RC=1; }
  [ $RC -eq 0 ] && echo "$CTL_ID: PASS — successful login, then identity refusal with exit 3" || echo "$CTL_ID: NOT SATISFIED"
  exit $RC
) > "$OUT/guard_identity_control.log" 2>&1
RC=$?
# Leak check: no credential may appear in the evidence. Read into variables, never printed.
LEAK=0
while IFS= read -r line; do PW="${line##*:}"; [ -n "$PW" ] && grep -qF -- "$PW" "$OUT/guard_identity_control.log" && LEAK=1; done < "$PRD_PASSFILE"
unset PW line
if [ "$LEAK" = 1 ]; then echo "credential appeared in the control output; log discarded" > "$OUT/guard_identity_control.log"; RC=2
else echo "leak check: no credential present in this log" >> "$OUT/guard_identity_control.log"; fi
cat "$OUT/guard_identity_control.log"
exit "$RC"

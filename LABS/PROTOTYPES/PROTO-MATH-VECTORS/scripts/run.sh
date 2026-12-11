#!/usr/bin/env bash
# PROTO-MATH-VECTORS runner.
#   scripts/run.sh                     normal graded run  -> evidence/<run-id>/
#   scripts/run.sh --control <file>    harness control    -> evidence/control/<run-id>/
#   scripts/run.sh --mutation <id>     label only: grades whatever code is installed and files
#                                      the evidence under evidence/control/. Used solely by
#                                      scripts/mutation_control.sh, which plants and removes the
#                                      mutation. Same grading SQL, same expectations, same exit rule.
# The control uses this same runner, the same grading SQL and the same exit-code
# rule; only one expected value is overridden inside the grading session.
# Exit status: 0 completed, every settled assertion passed (open observations may exist)
#              1 completed, at least one settled assertion / helper / integrity check FAILED
#              2 execution error (did not complete)      3 connection guard refusal
set -uo pipefail
. "$(dirname "$0")/guard.sh"
MODE=normal; CTL_FILE=""
MUT_ID=""
if [ "${1:-}" = "--control" ]; then MODE=control; CTL_FILE="${2:?control file required}"; fi
if [ "${1:-}" = "--mutation" ]; then MODE=mutation; MUT_ID="${2:?mutation id required}"; fi
pmv_guard
cd "$PMV_ROOT"
RUN_ID="PMV-$(date -u +%Y%m%dT%H%M%SZ)-$MODE"
if [ "$MODE" = normal ]; then OUT="evidence/$RUN_ID"; else OUT="evidence/control/$RUN_ID"; fi
mkdir -p "$OUT" || exit 2
fail_exec() { echo "EXECUTION ERROR: $*" | tee -a "$OUT/run.log" >&2; echo 2 > "$OUT/exit_code.txt"; chmod -R a-w "$OUT"; exit 2; }

{
  echo "run_id: $RUN_ID"
  echo "mode: $MODE"
  echo "started_local: $(date +%Y-%m-%dT%H:%M:%S%z) ($(date +%Z); system timezone $(cat /etc/timezone 2>/dev/null))"
  echo "started_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "hostname: $(hostname)"
  echo "os: $(. /etc/os-release; echo "$PRETTY_NAME"); kernel $(uname -r); arch $(uname -m); virtualization $(systemd-detect-virt 2>/dev/null)"
  echo "repo_path: $(git rev-parse --show-toplevel)"
  echo "repo_origin: $(git config --get remote.origin.url | sed -E 's#(https?://)[^@/]+@#\1***@#')"
  echo "repo_branch: $(git rev-parse --abbrev-ref HEAD)"
  echo "repo_commit: $(git rev-parse HEAD)"
  echo "repo_dirty_state: $(git status --porcelain | wc -l) untracked/modified top-level entries; module LABS/ is untracked (nothing in this module is committed; Director retains git authority)"
  echo "module_path: LABS/PROTOTYPES/PROTO-MATH-VECTORS"
  echo "psql_client: $(psql --version)"
  echo "database_endpoint: $PMV_HOST:$PMV_PORT database=$PMV_DB role=$PMV_ROLE (password not recorded)"
  echo "dev_postgresql_version: DEV version not confirmed"
} > "$OUT/manifest.txt"

"${PMV_PSQL[@]}" -At > "$OUT/server_identity.txt" 2> "$OUT/psql_stderr.log" <<'SQL' || fail_exec "could not read server identity"
select 'server_version: ' || version();
select 'server_version_num: ' || current_setting('server_version_num');
select 'current_database: ' || current_database() || '; current_user: ' || current_user || '; superuser: ' || (select rolsuper from pg_roles where rolname = current_user);
select 'server_address: ' || host(inet_server_addr()) || ':' || inet_server_port();
select 'listen_addresses: ' || current_setting('listen_addresses');
select 'server_encoding: ' || current_setting('server_encoding') || '; lc_numeric: ' || current_setting('lc_numeric') || '; lc_collate: ' || (select datcollate from pg_database where datname = current_database());
select 'extra_float_digits (session default): ' || current_setting('extra_float_digits');
select 'integer_datetimes: ' || current_setting('integer_datetimes') || '; TimeZone: ' || current_setting('TimeZone');
select 'postmaster_start: ' || pg_postmaster_start_time();
select 'schema_objects: ' || (select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'pmv');
SQL

{ echo "# fixture files (sha256), verified before grading"; sha256sum -c fixtures/FIXTURES_SHA256.txt; cat fixtures/FIXTURES_SHA256.txt; } > "$OUT/fixture_hashes.txt" 2>&1 \
  || fail_exec "fixture files do not match fixtures/FIXTURES_SHA256.txt"
scripts/verify_sources.sh > "$OUT/source_hashes.txt" 2>&1 || fail_exec "preserved sources failed checksum verification"

VARS=(-v outdir="$OUT" -v is_control=false)
if [ "$MODE" = control ]; then
  cp "$CTL_FILE" "$OUT/control_override.csv"
  IFS=, read -r CTL_ID CTL_CASE CTL_FIELD CTL_CANON CTL_WRONG _ < <(sed -n 2p "$CTL_FILE")
  VARS=(-v outdir="$OUT" -v is_control=true -v ctl_id="$CTL_ID" -v ctl_case="$CTL_CASE" -v ctl_field="$CTL_FIELD" -v ctl_value="$CTL_WRONG")
  echo "control: $CTL_ID overrides $CTL_CASE.$CTL_FIELD canonical $CTL_CANON -> wrong $CTL_WRONG (grading session only; canonical fixtures untouched)" >> "$OUT/manifest.txt"
fi
if [ "$MODE" = mutation ]; then
  echo "mutation: $MUT_ID — the installed calculation code is deliberately mutated for this run; canonical sql/ files and fixtures untouched; outside all normal counts" >> "$OUT/manifest.txt"
fi
{
  echo "scripts/run.sh $*"
  echo "psql -X -w -q -v ON_ERROR_STOP=1 -h $PMV_HOST -p $PMV_PORT -U $PMV_ROLE -d $PMV_DB ${VARS[*]} -f sql/60_grade.sql"
  echo "python3 -I scripts/render_report.py $OUT"
  echo "python3 -I sources/PROTO-MATH-VECTORS_HANDOFF/VERIFY/recompute_vectors_binary64.py   (historical reference output only)"
} > "$OUT/commands.txt"

"${PMV_PSQL[@]}" "${VARS[@]}" -f sql/60_grade.sql > "$OUT/psql_stdout.log" 2>> "$OUT/psql_stderr.log" || fail_exec "grading SQL failed; see psql_stderr.log"
[ -s "$OUT/summary.txt" ] || fail_exec "no summary produced"
# Independent historical corroboration only: the preserved Python binary64 script,
# run unmodified. Its output is neither graded nor compared automatically.
python3 -I sources/PROTO-MATH-VECTORS_HANDOFF/VERIFY/recompute_vectors_binary64.py > "$OUT/python_binary64_reference.txt" 2>&1 \
  || echo "python reference script failed" >> "$OUT/python_binary64_reference.txt"
python3 -I scripts/render_report.py "$OUT" || fail_exec "report rendering failed"

get() { grep -E "^ *$1=" "$OUT/summary.txt" | sed 's/.*=//'; }
FAILS=$(( $(get graded_fail_row) + $(get graded_fail_set) + $(get helper_fail) + $(get integrity_fail) ))
if [ "$FAILS" -gt 0 ]; then RC=1; VERDICT="ASSERTION FAIL ($FAILS failing checks)"; else RC=0; VERDICT="completed; all settled assertions passed on both paths; $(get observed) open observations recorded"; fi
{ echo "finished_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "result: $VERDICT"; echo "exit_code: $RC"; } >> "$OUT/manifest.txt"
echo "$RC" > "$OUT/exit_code.txt"
( cd "$OUT" && sha256sum $(ls | grep -v EVIDENCE_SHA256.txt) > EVIDENCE_SHA256.txt )
chmod -R a-w "$OUT"
echo "[$RUN_ID] $VERDICT"
echo "[$RUN_ID] graded row-wise $(get graded_pass_row)/$(get graded_total), set-based $(get graded_pass_set)/$(get graded_total); evidence: $OUT"
exit "$RC"

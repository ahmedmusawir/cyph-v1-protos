#!/usr/bin/env bash
# MUT-CLAMP-OWED-01 — isolated mutation control (QA rework RW-1).
# Plants clamp-to-zero on owed (negative -> 0, NULL left NULL, the same expression
# in each path so the two paths keep agreeing) in BOTH priced NUMERIC paths, inside the dedicated
# prototype database only, grades with the normal runner and the canonical
# expectations, and requires V-13b#priced-path owed to FAIL on both paths.
# The canonical sql/ files are never edited: the mutated copies are generated
# into the evidence directory. The correct code is reinstalled from sql/ on every
# exit path (success, failure, interruption) and the restoration is verified.
# Exit 0 = the mutation was caught on both paths AND the correct code was restored.
set -uo pipefail
. "$(dirname "$0")/guard.sh"
pmv_guard
cd "$PMV_ROOT"
MUT_ID=MUT-CLAMP-OWED-01
OUT="evidence/control/$MUT_ID-$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$OUT" || exit 2
defs() {  # digest of the installed graded code, as the server holds it
  "${PMV_PSQL[@]}" -At -c "select 'calc_row ' || md5(pg_get_functiondef('pmv.calc_row(pmv.fixture_case)'::regprocedure))
    union all select 'calc_row_all ' || md5(pg_get_viewdef('pmv.calc_row_all'::regclass))
    union all select 'calc_set ' || md5(pg_get_viewdef('pmv.calc_set'::regclass))
    union all select 'half_even ' || md5(pg_get_functiondef('pmv.half_even(numeric,integer)'::regprocedure))"
}
clamp_hits() {  # priced-path objects whose installed definition tests (expected - paid_operand) < 0
  "${PMV_PSQL[@]}" -At -c "select count(*) from (select pg_get_functiondef('pmv.calc_row(pmv.fixture_case)'::regprocedure) s
     union all select pg_get_viewdef('pmv.calc_set'::regclass)) x where s ~ 'paid_operand\\)*\\s*<'"
}
restore() {   # idempotent; the flag file is shared by the logging subshell and this shell
  [ -e "$OUT/restored.flag" ] && return 0
  echo "--- restoring correct code from canonical sql/ (reset) ---"
  scripts/reset.sh && date -u +%Y-%m-%dT%H:%M:%SZ > "$OUT/restored.flag"
}
trap 'restore >> "$OUT/control.log" 2>&1' EXIT
trap 'exit 130' INT TERM HUP
RC=0
{
  echo "control: $MUT_ID   started_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "--- canonical code before the mutation ---"
  sha256sum sql/20_calc_row.sql sql/30_calc_set.sql | tee "$OUT/sql_sha256_before.txt"
  scripts/reset.sh || exit 2
  defs | tee "$OUT/db_code_digest_before.txt"

  echo "--- generating mutated copies (evidence directory only) ---"
  sed 's|r.owed := r.expected - c.paid_operand; |r.owed := CASE WHEN r.expected - c.paid_operand < 0 THEN 0 ELSE r.expected - c.paid_operand END; /* MUTATION '"$MUT_ID"' */|' \
      sql/20_calc_row.sql > "$OUT/mutated_20_calc_row.sql"
  sed 's|e.expected - p.paid_operand AS owed|CASE WHEN e.expected - p.paid_operand < 0 THEN 0 ELSE e.expected - p.paid_operand END /* MUTATION '"$MUT_ID"' */ AS owed|' \
      sql/30_calc_set.sql > "$OUT/mutated_30_calc_set.sql"
  diff sql/20_calc_row.sql "$OUT/mutated_20_calc_row.sql" > "$OUT/mutation_20.diff"; D1=$?
  diff sql/30_calc_set.sql "$OUT/mutated_30_calc_set.sql" > "$OUT/mutation_30.diff"; D2=$?
  cat "$OUT/mutation_20.diff" "$OUT/mutation_30.diff"
  N1=$(grep -c '^>' "$OUT/mutation_20.diff"); N2=$(grep -c '^>' "$OUT/mutation_30.diff")
  if [ $D1 -ne 1 ] || [ $D2 -ne 1 ] || [ "$N1" != 1 ] || [ "$N2" != 1 ]; then echo "mutation did not change exactly one line in each path"; exit 2; fi

  echo "--- planting the mutation in $PMV_DB (schema pmv only) ---"
  "${PMV_PSQL[@]}" -c 'DROP VIEW pmv.calc_row_all' -c 'DROP FUNCTION pmv.calc_row(pmv.fixture_case)' -c 'DROP VIEW pmv.calc_set' || exit 2
  "${PMV_PSQL[@]}" -f "$OUT/mutated_20_calc_row.sql" || exit 2
  "${PMV_PSQL[@]}" -f "$OUT/mutated_30_calc_set.sql" || exit 2
  defs | tee "$OUT/db_code_digest_mutated.txt"
  echo "clamp comparisons in installed priced paths while mutated: $(clamp_hits) (expected 2: one per path)"

  echo "--- grading the mutated code with the normal runner and canonical expectations ---"
  scripts/run.sh --mutation "$MUT_ID"; MRC=$?
  echo "mutated run exit: $MRC"; echo "$MRC" > "$OUT/mutated_run_exit_code.txt"
  MRUN="$(ls -d evidence/control/PMV-*-mutation | tail -1)"; echo "mutated run evidence: $MRUN" | tee "$OUT/mutated_run_dir.txt"
  head -1 "$MRUN/results_fields.csv" > "$OUT/failing_assertions.csv"
  grep ',FAIL,' "$MRUN/results_fields.csv" >> "$OUT/failing_assertions.csv"
  echo "failing assertions under the mutation:"; cat "$OUT/failing_assertions.csv"
  [ "$MRC" -eq 1 ] || { echo "CHECK FAILED: mutated run did not exit 1"; RC=1; }
  python3 -I - "$MRUN/results_fields.csv" <<'PY' || RC=1
import csv, sys
rows = {(r['case_id'], r['field']): r for r in csv.DictReader(open(sys.argv[1], newline=''))}
ok = True
r = rows[('V-13b#priced-path', 'owed')]
print(f"V-13b#priced-path owed: expected {r['expected_value']}; row-wise {r['row_value']} {r['row_verdict']}; set-based {r['set_value']} {r['set_verdict']}")
if not (r['row_verdict'] == 'FAIL' and r['set_verdict'] == 'FAIL'): print('CHECK FAILED: overpaid priced-path row did not fail on both paths'); ok = False
for k in (('V-13b', 'owed'), ('V-13#priced-path', 'owed')):
    r = rows[k]; print(f"{k[0]} owed: row-wise {r['row_value']} {r['row_verdict']}; set-based {r['set_value']} {r['set_verdict']}")
print("note: subtraction-only V-13b still PASSES under the mutation, which is why it could not protect the priced path")
sys.exit(0 if ok else 1)
PY

  restore || { echo "CHECK FAILED: restore"; exit 2; }
  echo "--- verifying the restoration ---"
  sha256sum sql/20_calc_row.sql sql/30_calc_set.sql > "$OUT/sql_sha256_after.txt"
  defs > "$OUT/db_code_digest_after.txt"
  cmp "$OUT/sql_sha256_before.txt" "$OUT/sql_sha256_after.txt" && echo "canonical sql/ files: unchanged" || { echo "CHECK FAILED: sql files changed"; RC=1; }
  cmp "$OUT/db_code_digest_before.txt" "$OUT/db_code_digest_after.txt" && echo "installed code digests: identical to before the mutation" || { echo "CHECK FAILED: installed code differs"; RC=1; }
  if cmp -s "$OUT/db_code_digest_before.txt" "$OUT/db_code_digest_mutated.txt"; then echo "CHECK FAILED: mutation was never installed"; RC=1; else echo "mutated digests differed from canonical (mutation really was installed)"; fi
  HITS=$(clamp_hits)
  echo "clamp comparisons (paid_operand < 0 test) in installed priced paths after restore: $HITS"; [ "$HITS" = 0 ] || RC=1
  sha256sum -c fixtures/FIXTURES_SHA256.txt || RC=1
  echo "finished_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  if [ $RC -eq 0 ]; then echo "$MUT_ID: mutation CAUGHT on both paths; correct code restored and verified"; else echo "$MUT_ID: CONTROL NOT SATISFIED"; fi
  exit $RC
} 2>&1 | tee "$OUT/control.log"
RC=${PIPESTATUS[0]}
restore >> "$OUT/control.log" 2>&1 || { echo "RESTORE FAILED — run scripts/reset.sh" | tee -a "$OUT/control.log" >&2; RC=2; }
echo "$RC" > "$OUT/exit_code.txt"
( cd "$OUT" && sha256sum $(ls | grep -v EVIDENCE_SHA256.txt) > EVIDENCE_SHA256.txt )
trap - EXIT; chmod -R a-w "$OUT"
exit "$RC"

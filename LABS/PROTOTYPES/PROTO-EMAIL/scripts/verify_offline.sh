#!/usr/bin/env bash
# Everything that can be checked WITHOUT a database, from a copy of the
# package. Run from anywhere. No network.
#   1. integrity of every file against SHA256SUMS.txt (if present)
#   2. fixtures against fixtures/FIXTURES_SHA256.txt
#   3. the QA Lead's review and verdict in QA_RECORDS/ against their recorded SHA-256
#   4. shipped evidence: both campaigns' outcome files against fixtures/expected,
#      and against each other
#   4b. rework RW-1: the candidate's expected files and outcome files are unchanged;
#      new expectations are additions only
#   5. control 1 (wrong expectation) re-run on the shipped evidence
#   6. shipped logs of controls 2, 3 and 4, and of the guard checks: verdict lines
#   7. the transport refuses a non-local target (pure Python, no socket, no database)
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"; RC=0
EV="$(ls -d evidence/run_* 2>/dev/null | sort | tail -1)"
step() { echo; echo "=== $1"; }
step "1. integrity"
if [ -f SHA256SUMS.txt ]; then sha256sum --quiet -c SHA256SUMS.txt && echo "integrity OK: $(wc -l < SHA256SUMS.txt) files" || RC=1
else echo "SHA256SUMS.txt not present (working tree, not a handoff copy) - skipped"; fi
step "2. fixtures"
sha256sum --quiet -c fixtures/FIXTURES_SHA256.txt && echo "fixtures OK: $(wc -l < fixtures/FIXTURES_SHA256.txt) files" || RC=1
step "3. QA Lead's review and verdict, unchanged"
echo "cfdf944b146fc597c9a5885623b167fe9fe0ef31e8710917a0720f97eebf9770  QA_RECORDS/QA_LEAD_REVIEW_PROTO_EMAIL_SCOPE_2026-12-08.md" | sha256sum -c - || RC=1
echo "43dde49570b3475d3a45f6f4449d85b11efeaca0ec82611d79a3cdcc57c8f7a0  QA_RECORDS/QA_LEAD_VERDICT_PROTO_EMAIL_2026-12-08.md" | sha256sum -c - || RC=1
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
if [ -n "$EV" ]; then
  step "4. shipped evidence ($EV) against expected results"
  for c in campaign_1 campaign_2; do printf '%s: ' "$c"; python3 -I scripts/check_expectations.py fixtures/expected "$EV/$c/actual" | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1; done
  python3 -I scripts/compare_campaigns.py "$EV/campaign_1" "$EV/campaign_2" | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
  CAND=evidence/run_2026-12-08
  if [ -d "$CAND" ] && [ "$EV" != "$CAND" ]; then
    step "4b. rework RW-1: additions only"
    (cd fixtures/expected && sha256sum *.csv) > "$TMP/now.sha"
    for f in $(cut -c67- fixtures/EXPECTED_CANDIDATE_SHA256.txt); do
      if [ "$f" = histories.csv ]; then
        [ "$(head -44 fixtures/expected/$f | sha256sum | cut -d' ' -f1)" = "$(grep " $f\$" fixtures/EXPECTED_CANDIDATE_SHA256.txt | cut -d' ' -f1)" ] && echo "expected $f: the candidate's 43 rows are an unchanged prefix; 7 rows appended" || { echo "expected $f: CHANGED"; RC=1; }
      else grep -qxF "$(grep " $f\$" fixtures/EXPECTED_CANDIDATE_SHA256.txt)" "$TMP/now.sha" || { echo "expected $f: CHANGED"; RC=1; }; fi
    done
    echo "expected files of the candidate issue: 11 byte-identical, histories.csv extended; new files: $(cd fixtures/expected && ls | grep -vxFf <(cut -c67- ../EXPECTED_CANDIDATE_SHA256.txt) | tr '\n' ' ')"
    for c in campaign_1 campaign_2; do
      N=0; for f in "$CAND/$c"/actual/*.csv; do b="$(basename "$f")"
        case "$b" in ledger_*|provider_*) continue ;; esac
        if [ "$b" = histories.csv ]; then cmp -s "$f" <(head -44 "$EV/$c/actual/$b") && N=$((N+1)) || { echo "$c $b: candidate rows CHANGED"; RC=1; }
        else cmp -s "$f" "$EV/$c/actual/$b" && N=$((N+1)) || { echo "$c $b: CHANGED"; RC=1; }; fi
      done
      echo "$c: $N of 12 checked outcome files of the candidate run are unchanged in this run (histories.csv as a prefix)"
    done
    printf "the candidate's 279 expectations against the candidate evidence: "
    X="$TMP/exp279"; mkdir "$X"; for f in $(cut -c67- fixtures/EXPECTED_CANDIDATE_SHA256.txt); do cp "fixtures/expected/$f" "$X/"; done; head -44 fixtures/expected/histories.csv > "$X/histories.csv"
    python3 -I scripts/check_expectations.py "$X" "$CAND/campaign_1/actual" | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
  fi
  step "5. control 1 (wrong expectation) on the shipped evidence"
  python3 -I scripts/control_wrong_expectation.py "$TMP/ctl" "$EV/campaign_1" | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
  step "6. shipped control and guard logs"
  want() { if grep -q -- "$2" "$1"; then grep -- "$2" "$1" | head -1; else echo "MISSING in $1: $2"; RC=1; fi; }
  want "$EV/control_planted_defects/control_planted_defects.log" '^CONTROL-PLANTED-NO-DUPLICATE-CHECK: CAUGHT'
  want "$EV/control_planted_defects/control_planted_defects.log" '^CONTROL-PLANTED-TIMEOUT-AS-FAILURE: CAUGHT'
  want "$EV/control_planted_defects/control_planted_defects.log" '^CONTROL-PLANTED-STATUS-NO-ANSWER-AS-NOT-RECEIVED: CAUGHT'
  want "$EV/control_planted_defects/control_planted_defects.log" '^REAL IMPLEMENTATION RESTORED: yes'
  want "$EV/control_guard_identity/guard_identity_control.log" '^GUARD-IDENTITY-CONTROL: PASS'
  if grep -q -- '-> FAIL' "$EV/guard_selftest.log"; then echo "guard self-test log has a FAIL"; RC=1; else echo "guard self-test: $(grep -c -- '-> PASS' "$EV/guard_selftest.log") PASS, 0 FAIL"; fi
  want "$EV/SUMMARY.txt" '^RUN_ALL: ALL OK'
else echo; echo "no shipped evidence directory - steps 4 to 6 skipped"; fi
step "7. transport target check (no socket, no database)"
python3 -I - "$ROOT/scripts" <<'PY' || RC=1
import sys
sys.path.insert(0, sys.argv[1])
from pem import transport
bad = 0
for t in ("https://api.mail-provider.example/v1/send", "smtp.mail-provider.example:587", "10.0.0.5:8025", "127.0.0.1:8025", "unix:relative/sim.sock", ""):
    try:
        transport.validate_target(t); print("NOT REFUSED: %r" % t); bad = 1
    except transport.TransportRefused:
        print("refused: %r" % t)
print("accepted: %r" % transport.validate_target("unix:/run/user/1000/pem-x/sim.sock"))
sys.exit(bad)
PY
echo
[ "$RC" -eq 0 ] && echo "VERIFY_OFFLINE: ALL OK" || echo "VERIFY_OFFLINE: FAILED"
exit "$RC"

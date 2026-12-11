#!/usr/bin/env bash
# Everything that can be checked WITHOUT a database or network, from a copy of
# the package. Run from anywhere.
#   verify_offline.sh [PARENT_DIR]
#   1. integrity of every file against SHA256SUMS.txt (if present)
#   2. fixtures against fixtures/FIXTURES_SHA256.txt
#   3. validator verdicts on the three slice files and the eight reject files
#   4. shipped evidence: both campaigns' outcome files against fixtures/expected,
#      and against each other
#   5. wrong-expectation control on the shipped evidence
#   5b. RW-1: the outcome files of the candidate issue (evidence/run_2026-12-07)
#      are unchanged in the latest run; new expectations are additions only
#   6. only if PARENT_DIR is given: the slice is rebuilt from the parent extracts
#      (not in this package) and compared byte for byte
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"; RC=0
EV="$(ls -d evidence/run_* 2>/dev/null | sort | tail -1)"
step() { echo; echo "=== $1"; }
step "1. integrity"
if [ -f SHA256SUMS.txt ]; then sha256sum --quiet -c SHA256SUMS.txt && echo "integrity OK: $(wc -l < SHA256SUMS.txt) files" || RC=1
else echo "SHA256SUMS.txt not present (working tree, not a handoff copy) - skipped"; fi
step "2. fixtures"
sha256sum --quiet -c fixtures/FIXTURES_SHA256.txt && echo "fixtures OK: $(wc -l < fixtures/FIXTURES_SHA256.txt) files" || RC=1
step "3. validator verdicts"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
for f in fixtures/ful_slice/ful_slice_2026_0[456].csv; do
  v="$(python3 -I scripts/validate_release.py FUL "$f" "$TMP/v" | tr '\n' ' ')"; echo "$(basename "$f"): $v"
  case "$v" in "valid=true "*"row_count=29 "*) ;; *) RC=1 ;; esac
done
BAD=0; for f in fixtures/rejects/r0*.csv; do
  v="$(python3 -I scripts/validate_release.py FUL "$f" "$TMP/v" | grep -E '^(valid|reason_codes)=' | tr '\n' ' ')"; echo "$(basename "$f"): $v"
  case "$v" in "valid=false reason_codes="?*) BAD=$((BAD + 1)) ;; *) RC=1 ;; esac
done
echo "rejected as a whole: $BAD of 8"; [ "$BAD" = 8 ] || RC=1
step "4. shipped evidence against expected results"
if [ -n "$EV" ]; then
  for c in campaign_1 campaign_2; do printf '%s: ' "$c"; python3 -I scripts/check_expectations.py fixtures/expected "$EV/$c/actual" | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1; done
  bash scripts/compare_campaigns.sh "$EV/campaign_1" "$EV/campaign_2" | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
  step "5. wrong-expectation control on the shipped evidence"
  bash scripts/control_wrong_expectation.sh "$TMP/ctl" "$EV/campaign_1" | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
  CAND=evidence/run_2026-12-07
  if [ -d "$CAND" ] && [ "$EV" != "$CAND" ]; then
    step "5b. candidate outcomes unchanged by the rework"
    for c in campaign_1 campaign_2; do bash scripts/compare_with_candidate.sh "$CAND/$c" "$EV/$c" | sed "s/^/$c: /"; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1; done
    printf 'expected results of the candidate issue, checked against the candidate evidence: '
    X="$TMP/exp202"; mkdir "$X"; cp fixtures/expected/*.csv "$X/"; rm "$X/release_invariants.csv"; head -35 fixtures/expected/assertions.csv > "$X/assertions.csv"
    python3 -I scripts/check_expectations.py "$X" "$CAND/campaign_1/actual" | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
  fi
else echo "no shipped evidence directory - skipped"; fi
if [ -n "${1:-}" ]; then
  step "6. slice rebuilt from the parent extracts"
  python3 -I scripts/build_ful_slice.py "$1" "$TMP/slice" >/dev/null && diff -r "$TMP/slice" fixtures/ful_slice -x .gitignore && echo "slice reproduced byte for byte from the parents" || RC=1
else step "6. slice rebuild skipped (no PARENT_DIR given; the parents are not in this package)"; fi
echo
[ "$RC" -eq 0 ] && echo "VERIFY_OFFLINE: ALL OK" || echo "VERIFY_OFFLINE: FAILED"
exit "$RC"

#!/usr/bin/env bash
# The whole Part A proof, in order. Needs the dedicated private server (see
# RESTORE_WITHOUT_REPOSITORY.md). No network: the simulated feed is on 127.0.0.1.
#   run_all.sh EVIDENCE_DIR        (EVIDENCE_DIR must not exist yet)
#   1. database guard self-test            2. live-client guard self-test (no socket)
#   3. expected results (first part and rework) unchanged since they were frozen, and rebuilt identically from the fixtures
#   4. campaign 1 from an empty database   5. campaign 1 graded
#   6. controls: two wrong expectations and eight planted defects (each must fail the suite on named checks)
#   7. campaign 2 from an empty database   8. campaign 2 graded
#   9. the two campaigns' outcome files compared
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
EV="${1:?evidence dir}"; [ ! -e "$EV" ] || { echo "REFUSED: $EV already exists" >&2; exit 2; }
mkdir -p "$EV"; EV="$(cd "$EV" && pwd)"; RC=0; : > "$EV/SUMMARY.txt"
PY=(python3 -I)
step() {  # label, log file, command...
  local label="$1" log="$2"; shift 2
  echo; echo "=== $label"
  "$@" > "$EV/$log" 2>&1; local rc=$?
  tail -n 4 "$EV/$log"
  if [ "$rc" -eq 0 ]; then echo "$label: PASS" >> "$EV/SUMMARY.txt"; else echo "$label: FAIL" >> "$EV/SUMMARY.txt"; RC=1; fi
}
expected_check() {
  local tmp; tmp="$(mktemp -d)"
  ( cd "$ROOT" && tail -n +2 expected/FROZEN_BEFORE_IMPORTER_SHA256.txt | sha256sum --quiet -c - ) && echo "fixtures and expected results: unchanged since $(head -1 "$ROOT/expected/FROZEN_BEFORE_IMPORTER_SHA256.txt")" || return 1
  ( cd "$ROOT" && tail -n +2 expected/FROZEN_REWORK_BEFORE_IMPORTER_SHA256.txt | sha256sum --quiet -c - ) && echo "rework fixtures and expected results: unchanged since $(head -1 "$ROOT/expected/FROZEN_REWORK_BEFORE_IMPORTER_SHA256.txt")" || return 1
  sh "$ROOT/expected/make_expected.sh" "$tmp" && sh "$ROOT/expected/make_isolation_expected.sh" "$tmp" && sh "$ROOT/expected/make_expected_rw.sh" "$tmp" || return 1
  local n=0; while IFS= read -r f; do cmp -s "$tmp/$f" "$ROOT/expected/$f" || { echo "REBUILT FILE DIFFERS: $f"; rm -rf "$tmp"; return 1; }; n=$((n+1)); done < <(cd "$tmp" && find . -type f | sort)
  echo "expected results rebuilt from the fixtures by shell and awk: $n files, all identical to the shipped ones"; rm -rf "$tmp"
}
step "1 database guard self-test"          guard_selftest.log       "${PY[@]}" "$HERE/guard_selftest.py"
step "2 live-client guard self-test"       live_guard_selftest.log  "${PY[@]}" "$HERE/live/guard_selftest.py"
step "3 expected results frozen and rebuilt" expected_check.log     expected_check
step "4 campaign 1 (empty database)"       campaign_1_output.log    "${PY[@]}" "$HERE/run_campaign.py" "$EV/campaign_1"
step "5 campaign 1 graded"                 campaign_1_check.txt     "${PY[@]}" "$HERE/check_expectations.py" "$ROOT/expected" "$EV/campaign_1/actual"
step "6 controls"                          controls_output.log      "${PY[@]}" "$HERE/run_controls.py" "$EV/controls" "$EV/campaign_1"
step "7 campaign 2 (empty database)"       campaign_2_output.log    "${PY[@]}" "$HERE/run_campaign.py" "$EV/campaign_2"
step "8 campaign 2 graded"                 campaign_2_check.txt     "${PY[@]}" "$HERE/check_expectations.py" "$ROOT/expected" "$EV/campaign_2/actual"
step "9 campaigns compared"                campaign_comparison.txt  "${PY[@]}" "$HERE/compare_campaigns.py" "$EV/campaign_1" "$EV/campaign_2"
rm -f "$EV"/campaign_*/feed.port
echo; echo "=== summary"; cat "$EV/SUMMARY.txt"
[ "$RC" -eq 0 ] && echo "RUN_ALL: ALL OK" | tee -a "$EV/SUMMARY.txt" || echo "RUN_ALL: FAILED" | tee -a "$EV/SUMMARY.txt"
exit "$RC"

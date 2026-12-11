#!/usr/bin/env bash
# The whole proof, in order. Needs the dedicated local database (see
# RESTORE_WITHOUT_REPOSITORY.md). No network.
#   run_all.sh EVIDENCE_DIR        (EVIDENCE_DIR must not exist yet)
#   1. guard self-test
#   2. guard identity control
#   3. campaign 1 from an empty database
#   4. control 1: deliberately wrong expectation
#   5. controls 2, 3 and 4: planted defects (each runs the whole suite and must fail)
#   6. campaign 2 from an empty database (normal suite, controls removed)
#   7. comparison of the two campaigns
# No database is touched from this file: every step is a Python entry point
# that runs the guard in scripts/pem/db.py itself.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
EV="${1:?evidence dir}"; [ ! -e "$EV" ] || { echo "REFUSED: $EV already exists" >&2; exit 2; }
mkdir -p "$EV"; EV="$(cd "$EV" && pwd)"; RC=0; : > "$EV/SUMMARY.txt"
PY=(python3 -I)
step() {  # label, command...
  local label="$1"; shift
  echo; echo "=== $label"
  if "$@"; then echo "$label: PASS" >> "$EV/SUMMARY.txt"; else echo "$label: FAIL" >> "$EV/SUMMARY.txt"; RC=1; fi
}
selftest() { "${PY[@]}" "$HERE/guard_selftest.py" | tee "$EV/guard_selftest.log"; return "${PIPESTATUS[0]}"; }
step "1 guard self-test"                    selftest
step "2 guard identity control"             "${PY[@]}" "$HERE/guard_identity_control.py" "$EV/control_guard_identity"
step "3 campaign 1 (empty database)"        "${PY[@]}" "$HERE/campaign.py" "$EV/campaign_1"
step "4 control 1: wrong expectation"       "${PY[@]}" "$HERE/control_wrong_expectation.py" "$EV/control_wrong_expectation" "$EV/campaign_1"
step "5 controls 2, 3 and 4: planted defects" "${PY[@]}" "$HERE/control_planted_defects.py" "$EV/control_planted_defects"
step "6 campaign 2 (empty database)"        "${PY[@]}" "$HERE/campaign.py" "$EV/campaign_2"
step "7 campaigns compared"                 "${PY[@]}" "$HERE/compare_campaigns.py" "$EV/campaign_1" "$EV/campaign_2"
"${PY[@]}" "$HERE/compare_campaigns.py" "$EV/campaign_1" "$EV/campaign_2" > "$EV/campaign_comparison.txt" 2>&1
echo; echo "=== summary"; cat "$EV/SUMMARY.txt"
[ "$RC" -eq 0 ] && echo "RUN_ALL: ALL OK" | tee -a "$EV/SUMMARY.txt" || echo "RUN_ALL: FAILED" | tee -a "$EV/SUMMARY.txt"
exit "$RC"

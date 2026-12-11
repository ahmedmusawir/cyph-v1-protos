#!/usr/bin/env bash
# The whole proof, in order. Needs the dedicated local database (see
# RESTORE_WITHOUT_REPOSITORY.md). No network.
#   run_all.sh EVIDENCE_DIR        (EVIDENCE_DIR must not exist yet)
#   1. guard identity control
#   2. campaign 1 from an empty database (includes the guard self-test)
#   3. control: deliberately wrong expectation
#   4. control: planted fallback-to-older-release defect
#   5. campaign 2 from an empty database (normal suite, controls removed)
#   6. comparison of the two campaigns
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
EV="${1:?evidence dir}"; [ ! -e "$EV" ] || { echo "REFUSED: $EV already exists" >&2; exit 2; }
mkdir -p "$EV"; EV="$(cd "$EV" && pwd)"; RC=0; : > "$EV/SUMMARY.txt"
step() {  # label, command...
  local label="$1"; shift
  echo; echo "=== $label"
  if "$@"; then echo "$label: PASS" >> "$EV/SUMMARY.txt"; else echo "$label: FAIL" >> "$EV/SUMMARY.txt"; RC=1; fi
}
step "1 guard identity control"          bash "$HERE/guard_identity_control.sh" "$EV/control_guard_identity"
step "2 campaign 1 (empty database)"      bash "$HERE/campaign.sh" "$EV/campaign_1"
step "3 control: wrong expectation"       bash "$HERE/control_wrong_expectation.sh" "$EV/control_wrong_expectation" "$EV/campaign_1"
step "4 control: planted fallback defect" bash "$HERE/control_planted_fallback.sh" "$EV/control_planted_fallback"
step "5 campaign 2 (empty database)"      bash "$HERE/campaign.sh" "$EV/campaign_2"
step "6 campaigns compared"               bash "$HERE/compare_campaigns.sh" "$EV/campaign_1" "$EV/campaign_2"
bash "$HERE/compare_campaigns.sh" "$EV/campaign_1" "$EV/campaign_2" > "$EV/campaign_comparison.txt" 2>&1
echo; echo "=== summary"; cat "$EV/SUMMARY.txt"
[ "$RC" -eq 0 ] && echo "RUN_ALL: ALL OK" | tee -a "$EV/SUMMARY.txt" || echo "RUN_ALL: FAILED" | tee -a "$EV/SUMMARY.txt"
exit "$RC"

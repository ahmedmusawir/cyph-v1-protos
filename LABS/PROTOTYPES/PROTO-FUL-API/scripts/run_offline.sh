#!/usr/bin/env bash
# Everything that can be verified without network, database or the original
# repository. Run from anywhere; paths are relative to this script.
#   1. integrity of every bundled file against SHA256SUMS.txt (if present)
#   2. offline synthetic checks
#   3. negative control (a wrong expectation must be caught)
#   4. evidence report rebuilt from preserved evidence, compared with the
#      bundled copy byte for byte
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
RC=0
step() { echo; echo "=== $1"; }

step "1. integrity"
if [ -f "$ROOT/SHA256SUMS.txt" ]; then
  (cd "$ROOT" && sha256sum --quiet -c SHA256SUMS.txt) && echo "integrity OK: $(wc -l < "$ROOT/SHA256SUMS.txt") files" || RC=1
else
  echo "SHA256SUMS.txt not present (working tree, not a handoff copy) - skipped"
fi

step "2. offline synthetic checks"
python3 -I "$HERE/offline_checks.py" | tail -1
[ "${PIPESTATUS[0]}" -eq 0 ] || RC=1

step "3. negative control"
bash "$HERE/control_wrong_expectation.sh" || RC=1

step "4. evidence report from preserved evidence"
BEFORE="$(sha256sum "$ROOT/evidence/reports/EVIDENCE_REPORT.md" 2>/dev/null | cut -d' ' -f1)"
python3 -I "$HERE/ful_evidence_report.py" | tail -1
[ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
AFTER="$(sha256sum "$ROOT/evidence/reports/EVIDENCE_REPORT.md" | cut -d' ' -f1)"
if [ "$BEFORE" = "$AFTER" ]; then echo "report reproduced byte for byte ($AFTER)"; else echo "report DIFFERS from bundled copy (before=$BEFORE after=$AFTER)"; RC=1; fi

echo
[ "$RC" -eq 0 ] && echo "RUN_OFFLINE: ALL OK" || echo "RUN_OFFLINE: FAILED"
exit "$RC"

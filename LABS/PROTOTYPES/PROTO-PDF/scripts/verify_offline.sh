#!/bin/sh
# Offline verification of this copy. Needs only sh, sha256sum, awk. No Python, no PDF tool.
#   sh scripts/verify_offline.sh        Last line on success: VERIFY_OFFLINE: ALL OK
set -eu
LC_ALL=C; export LC_ALL
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
echo "1. every file against SHA256SUMS.txt"
sha256sum -c --quiet SHA256SUMS.txt && echo "   $(wc -l < SHA256SUMS.txt) files match"
echo "2. nothing in the package is missing from SHA256SUMS.txt"
T=$(mktemp -d)
find . -type f ! -name SHA256SUMS.txt ! -path '*/__pycache__/*' | sed 's|^\./||' | sort > "$T/have"
awk '{ print substr($0, 67) }' SHA256SUMS.txt | sort > "$T/listed"
if cmp -s "$T/have" "$T/listed"; then echo "   file list and checksum list agree"; rm -rf "$T"
else diff "$T/have" "$T/listed" || true; rm -rf "$T"; exit 1; fi
echo "3. the QA Lead's two files and the design reference are unchanged"
sha256sum -c --quiet - <<SUMS && echo "   3 files match the hashes in the build order"
608c7609a8912c953c37a7304e636fa60b2affe55a857e6a2a43ba32eed61b2e  QA_RECORDS/QA_LEAD_REVIEW_PROTO_PDF_SCOPE_2026-12-09.md
1965579a52cfc855aebebf54803932c632abaa953936883e1611cdb75626f98e  QA_RECORDS/QA_LEAD_REVIEW_PROTO_PDF_SCOPE_ADDENDUM_01_2026-12-09.md
3969cdeb2661e190f9cb65b8ed76e18a39d5631ee0108a1ee249b3786a452147  reference/OWEDBOOK_PHARMACY_REPORT_SAMPLE_BRANDED.pdf
SUMS
echo "4. fixtures and expected results are the ones frozen before the generator existed"
tail -n +2 expected/FROZEN_BEFORE_GENERATOR_SHA256.txt | sha256sum -c --quiet - && echo "   $(($(wc -l < expected/FROZEN_BEFORE_GENERATOR_SHA256.txt) - 1)) files match"
echo "5. brand asset hashes"
sha256sum -c --quiet assets/ASSETS_SHA256.txt && echo "   $(wc -l < assets/ASSETS_SHA256.txt) asset files match"
echo "6. INVENTORY.csv lists the same files"
[ "$(($(wc -l < INVENTORY.csv) - 1))" -eq "$(wc -l < SHA256SUMS.txt)" ] && echo "   $(($(wc -l < INVENTORY.csv) - 1)) rows"
echo "7. the shipped evidence: two runs identical, all checks passed, controls caught"
EV=$(ls -d evidence/run_*/ | sort | tail -1)
diff -r "${EV}run1/outcomes" "${EV}run2/outcomes" > /dev/null && echo "   ${EV}: run 1 and run 2 outcome files identical"
grep -q '^failed=0$' "${EV}run1/outcomes/summary.txt" && echo "   $(grep '^checks=' "${EV}run1/outcomes/summary.txt"), failed=0"
grep -q '^all_caught=yes$' "${EV}controls/controls_summary.txt" && grep -q '^real_module_unchanged=yes$' "${EV}controls/controls_summary.txt" && echo "   controls: all caught, real module unchanged"
[ "$(grep -l 'CONTROL RESULT: CAUGHT' "${EV}"controls/control_*.log | wc -l)" -eq 5 ] && echo "   5 control logs say CAUGHT"
echo "VERIFY_OFFLINE: ALL OK"

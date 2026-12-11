#!/usr/bin/env bash
# Everything that can be checked WITHOUT a database, from a copy of the package. No network.
#   1. every file against SHA256SUMS.txt (if present)
#   2. the contract, the review, both addenda, the questions file and the verdict against their recorded SHA-256
#   3. fixtures and expected results unchanged since they were frozen; rebuilt identically by shell and awk
#   4. shipped evidence: both campaigns graded against the expected results, and compared with each other
#   5. the two wrong-expectation controls, rerun on the shipped evidence
#   6. shipped control log and run summary: verdict lines
#   7. both guard self-tests (pure; no socket, no database)
#   8. no credential, endpoint or env file, and none of Frank's files, in the package
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"; RC=0
EV="$(ls -d evidence/run_* 2>/dev/null | sort | tail -1)"
step() { echo; echo "=== $1"; }
step "1. integrity"
if [ -f SHA256SUMS.txt ]; then sha256sum --quiet -c SHA256SUMS.txt && echo "integrity OK: $(wc -l < SHA256SUMS.txt) files" || RC=1
else echo "SHA256SUMS.txt not present (working tree, not a handoff copy) - skipped"; fi
step "2. contract files, unchanged"
sha256sum -c - <<'SUMS' || RC=1
9fb743c8485556684cfd5b077a330164e587afd14f90dd1b7546d1e22eae9031  CONTRACT.md
ede05cfff9aa65bd9c0038d59900023fda8e8ea4d492dac01ef52786be86ff0c  QA_RECORDS/QA_LEAD_REVIEW_PROTO_LIBERTY_SCOPE_2026-12-09.md
53427a84fec0935822d6432e1b522e90f4858b3a7a91d5378ce3fc580ac03c2c  QA_RECORDS/CONTRACT_PROTO_LIBERTY_ADDENDUM_01_2026-12-09.md
65a406dbde57851ab9dcebc94793056258adff7a8d15943f7efae847e2e4f3ff  QA_RECORDS/CONTRACT_PROTO_LIBERTY_ADDENDUM_02_2026-12-09.md
65a96a426f55edb271ec77ab10c8f1722d5843ca44103aec5b0268d828a97aca  QA_RECORDS/PROTO_LIBERTY_ENGINEER_QUESTIONS_2026-12-09.md
2726c8d76660f1bf5ad1a4ab2434752a73beddb3309ec2d4485c1222ef44a4b7  QA_RECORDS/QA_LEAD_VERDICT_PROTO_LIBERTY_2026-12-10.md
SUMS
step "3. expected results: frozen, and rebuilt by shell and awk"
tail -n +2 expected/FROZEN_BEFORE_IMPORTER_SHA256.txt | sha256sum --quiet -c - && echo "unchanged since: $(head -1 expected/FROZEN_BEFORE_IMPORTER_SHA256.txt) ($(($(wc -l < expected/FROZEN_BEFORE_IMPORTER_SHA256.txt) - 1)) files)" || RC=1
tail -n +2 expected/FROZEN_REWORK_BEFORE_IMPORTER_SHA256.txt | sha256sum --quiet -c - && echo "rework part unchanged since: $(head -1 expected/FROZEN_REWORK_BEFORE_IMPORTER_SHA256.txt) ($(($(wc -l < expected/FROZEN_REWORK_BEFORE_IMPORTER_SHA256.txt) - 1)) files)" || RC=1
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
sh expected/make_expected.sh "$TMP/exp" >/dev/null && sh expected/make_isolation_expected.sh "$TMP/exp" >/dev/null && sh expected/make_expected_rw.sh "$TMP/exp" >/dev/null || RC=1
N=0; BAD=0; while IFS= read -r f; do cmp -s "$TMP/exp/$f" "expected/$f" && N=$((N+1)) || { echo "REBUILT FILE DIFFERS: $f"; BAD=1; }; done < <(cd "$TMP/exp" && find . -type f | sort)
[ "$BAD" -eq 0 ] && echo "rebuilt from the fixtures: $N files, all identical to the shipped expected results" || RC=1
if [ -n "$EV" ]; then
  step "4. shipped evidence ($EV) against the expected results"
  for c in campaign_1 campaign_2; do echo "$c:"; python3 -I scripts/check_expectations.py expected "$EV/$c/actual" | tail -4; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1; done
  python3 -I scripts/compare_campaigns.py "$EV/campaign_1" "$EV/campaign_2" | tail -2; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
  step "5. control 0 (a wrong expectation) on the shipped evidence"
  cp -r expected "$TMP/wrong"
  sed -i 's/^2112702-00,2025-01-05,00378395105,2.5,10,/2112702-00,2025-01-05,00378395105,2.5,11,/' "$TMP/wrong/stage_07/A.claims.csv"
  python3 -I scripts/check_expectations.py "$TMP/wrong" "$EV/campaign_1/actual" > "$TMP/wrong.out"; WRC=$?
  grep -A2 '^FAIL' "$TMP/wrong.out" | cut -c1-200; tail -2 "$TMP/wrong.out"
  if [ "$WRC" -ne 0 ] && [ "$(grep -c '^FAIL' "$TMP/wrong.out")" -eq 1 ] && grep -q '^FAIL stage_07/A.claims' "$TMP/wrong.out"; then echo "CONTROL-0: CAUGHT (exactly one check fails: stage_07/A.claims)"; else echo "CONTROL-0: NOT CAUGHT"; RC=1; fi
  cp -r expected "$TMP/wrong_rw"
  sed -i 's/^8500007-00,2027-02-20,00093015001,36,1600,/8500007-00,2027-02-20,00093015001,36,1601,/' "$TMP/wrong_rw/rw/stage_72/A.claims.csv"
  python3 -I scripts/check_expectations.py "$TMP/wrong_rw" "$EV/campaign_1/actual" > "$TMP/wrong_rw.out"; WRC=$?
  grep -A2 '^FAIL' "$TMP/wrong_rw.out" | cut -c1-200; tail -1 "$TMP/wrong_rw.out"
  if [ "$WRC" -ne 0 ] && [ "$(grep -c '^FAIL' "$TMP/wrong_rw.out")" -eq 1 ] && grep -q '^FAIL rw/stage_72/A.claims' "$TMP/wrong_rw.out"; then echo "CONTROL-0R: CAUGHT (exactly one check fails: rw/stage_72/A.claims)"; else echo "CONTROL-0R: NOT CAUGHT"; RC=1; fi
  step "6. shipped control log and run summary"
  want() { if grep -q -- "$2" "$1"; then grep -- "$2" "$1" | head -1; else echo "MISSING in $1: $2"; RC=1; fi; }
  for n in 0 0R 1 2 3 4 5 6 7 8; do want "$EV/controls/controls.log" "^CONTROL-$n: CAUGHT"; done
  want "$EV/controls/controls.log" '^REAL FILES UNCHANGED .*: yes'
  want "$EV/SUMMARY.txt" '^RUN_ALL: ALL OK'
else echo; echo "no shipped evidence directory - steps 4 to 6 skipped"; fi
step "7. guard self-tests (no socket, no database)"
python3 -I scripts/guard_selftest.py | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
python3 -I scripts/live/guard_selftest.py | tail -1; [ "${PIPESTATUS[0]}" -eq 0 ] || RC=1
step "8. nothing that must stay out"
FOUND="$(find . \( -name '*.pgpass' -o -name '.env*' -o -name '*.env' -o -name '*.endpoint' -o -name 'liberty_client.py' -o -name 'imports.py' -o -name 'liberty_api_endpoints.csv' -o -name '*.body' -o -name '*.meta.json' \) | head -5)"
[ -z "$FOUND" ] && echo "no credential, endpoint, env or raw-response file, and none of Frank's three files" || { echo "FOUND: $FOUND"; RC=1; }
echo
[ "$RC" -eq 0 ] && echo "VERIFY_OFFLINE: ALL OK" || echo "VERIFY_OFFLINE: FAILED"
exit "$RC"

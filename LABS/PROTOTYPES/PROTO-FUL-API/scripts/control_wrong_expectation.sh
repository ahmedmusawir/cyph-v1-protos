#!/usr/bin/env bash
# Negative control: prove the offline checks can fail.
# Copies the fixtures to a temporary directory, corrupts ONE expected value
# there (the real fixtures are never edited), and requires exit code 1 with
# exactly one FAIL line naming case S02.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cp -r "$HERE/../fixtures" "$TMP/fixtures"
sed -i 's/^S02,OK,2026-05-01,1,1,1.250000$/S02,OK,2026-06-01,2,1|2,1.310000/' "$TMP/fixtures/selection/expected.csv"
OUT="$(python3 -I "$HERE/offline_checks.py" "$TMP/fixtures")"
CODE=$?
FAILS="$(printf '%s\n' "$OUT" | grep -c '^FAIL')"
printf '%s\n' "$OUT" | grep '^FAIL'
printf '%s\n' "$OUT" | tail -1
if [ "$CODE" -eq 1 ] && [ "$FAILS" -eq 1 ] && printf '%s\n' "$OUT" | grep -q '^FAIL  S02'; then
  echo "CONTROL OK: wrong expectation was caught (exit $CODE, $FAILS failure)"
  exit 0
fi
echo "CONTROL BROKEN: exit $CODE, $FAILS failures"
exit 1

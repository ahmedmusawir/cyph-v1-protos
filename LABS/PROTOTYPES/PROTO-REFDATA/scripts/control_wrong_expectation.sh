#!/usr/bin/env bash
# CONTROL 1 — a deliberately wrong expectation must be caught. Offline.
#   control_wrong_expectation.sh OUT_DIR CAMPAIGN_DIR
# Copies fixtures/expected to a temporary directory and changes ONE expected
# value there: case F02 (lag 30 on 2026-06-01) is made to expect the May rate
# 0.495924 instead of the April rate 0.636731. The checker must then fail on
# exactly that case. The real expected files are never touched; afterwards the
# untouched files must pass against the same actual results.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; OUT="${1:?out dir}"; CAMP="${2:?campaign dir}"; mkdir -p "$OUT"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
cp "$ROOT"/fixtures/expected/*.csv "$TMP/"
{
  BEFORE="$(sha256sum "$ROOT/fixtures/expected/lookups.csv" | cut -d' ' -f1)"
  sed -i '/^F02,/ s/0\.636731,0\.636731/0.495924,0.495924/' "$TMP/lookups.csv"
  echo "changed line in the temporary copy:"; diff "$ROOT/fixtures/expected/lookups.csv" "$TMP/lookups.csv" | sed 's/^/  /'
  echo; echo "checker against the WRONG expectation:"
  python3 -I "$ROOT/scripts/check_expectations.py" "$TMP" "$CAMP/actual"; RC1=$?
  echo "exit status: $RC1"
} > "$OUT/control_wrong_expectation.log" 2>&1
FAILS="$(grep -c '^FAIL' "$OUT/control_wrong_expectation.log")"; F02="$(grep -c '^FAIL  lookups.csv F02:' "$OUT/control_wrong_expectation.log")"
RC1="$(sed -n 's/^exit status: //p' "$OUT/control_wrong_expectation.log" | head -1)"
{
  echo; echo "checker against the UNTOUCHED expectation (control removed):"
  python3 -I "$ROOT/scripts/check_expectations.py" "$ROOT/fixtures/expected" "$CAMP/actual" | tail -1; RC2=${PIPESTATUS[0]}
  echo "exit status: $RC2"
  AFTER="$(sha256sum "$ROOT/fixtures/expected/lookups.csv" | cut -d' ' -f1)"
  echo "real expected file unchanged: $([ "$BEFORE" = "$AFTER" ] && echo yes || echo NO) ($AFTER)"
  if [ "$RC1" = 1 ] && [ "$FAILS" = 1 ] && [ "$F02" = 1 ] && [ "$RC2" = 0 ] && [ "$BEFORE" = "$AFTER" ]; then
    echo "CONTROL-WRONG-EXPECTATION: CAUGHT (exit 1, exactly one failure, case F02); normal suite passes with the control removed"
  else echo "CONTROL-WRONG-EXPECTATION: NOT SATISFIED (rc1=$RC1 fails=$FAILS f02=$F02 rc2=$RC2)"; fi
} >> "$OUT/control_wrong_expectation.log" 2>&1
cat "$OUT/control_wrong_expectation.log"
grep -q '^CONTROL-WRONG-EXPECTATION: CAUGHT' "$OUT/control_wrong_expectation.log"

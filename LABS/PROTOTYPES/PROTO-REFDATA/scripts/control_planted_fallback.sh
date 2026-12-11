#!/usr/bin/env bash
# CONTROL 2 — a planted fallback-to-older-release defect must be caught.
#   control_planted_fallback.sh OUT_DIR
# Needs a database populated by a campaign. As the OWNER role it replaces
# refdata.lookup with sql/control/planted_fallback_lookup.sql (the real function
# plus one defect: when the NDC is missing from the release in force it returns
# the price from an older release). The lookup suite is then run through the
# normal runtime path and MUST fail, on exactly the missing-NDC cases that have
# an older price. The real function is always reinstalled (also on error), its
# definition is compared with the original, and the suite must pass again.
set -uo pipefail
. "$(dirname "$0")/guard.sh"
OUT="$(mkdir -p "${1:?out dir}" && cd "$1" && pwd)"; cd "$PRD_ROOT"
readonly EXPECT_FAILS="F14 F16 F18 S06"
defn() { "${PRD_PSQL[@]}" -At -c "select md5(pg_get_functiondef(p.oid)) from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'refdata' and p.proname = 'lookup'"; }
restore() { prd_guard owner; "${PRD_PSQL[@]}" -f sql/20_functions.sql >/dev/null; }
TMP="$(mktemp -d)"; trap 'restore; rm -rf "$TMP"' EXIT
cp fixtures/expected/lookups.csv "$TMP/"
{
  prd_guard owner
  H0="$(defn)"; echo "real lookup definition md5: $H0"
  "${PRD_PSQL[@]}" -f sql/control/planted_fallback_lookup.sql
  H1="$(defn)"; echo "planted lookup definition md5: $H1 (differs: $([ "$H0" != "$H1" ] && echo yes || echo NO))"
  echo; echo "lookup suite with the PLANTED DEFECT installed:"
  mkdir -p "$OUT/actual_with_defect"
  python3 -I scripts/run_lookups.py fixtures/expected/lookups.csv "$OUT/actual_with_defect/lookups.csv"
  python3 -I scripts/check_expectations.py "$TMP" "$OUT/actual_with_defect"; echo "exit status: $?"
} > "$OUT/control_planted_fallback.log" 2>&1
RC1="$(sed -n 's/^exit status: //p' "$OUT/control_planted_fallback.log" | head -1)"
GOT="$(sed -n 's/^FAIL  lookups.csv \([A-Z0-9]*\):.*/\1/p' "$OUT/control_planted_fallback.log" | tr '\n' ' ' | sed 's/ $//')"
{
  echo; echo "failing cases: $GOT   (required: $EXPECT_FAILS)"
  restore
  H2="$(defn)"; echo "real lookup reinstalled; definition md5: $H2 (same as before: $([ "$H0" = "$H2" ] && echo yes || echo NO))"
  echo; echo "lookup suite with the control removed:"
  mkdir -p "$OUT/actual_after_restore"
  python3 -I scripts/run_lookups.py fixtures/expected/lookups.csv "$OUT/actual_after_restore/lookups.csv"
  python3 -I scripts/check_expectations.py "$TMP" "$OUT/actual_after_restore"; RC2=$?; echo "exit status: $RC2"
  if [ "$RC1" = 1 ] && [ "$GOT" = "$EXPECT_FAILS" ] && [ "$H0" != "$H1" ] && [ "$H0" = "$H2" ] && [ "$RC2" = 0 ]; then
    echo "CONTROL-PLANTED-FALLBACK: CAUGHT (suite failed on exactly $EXPECT_FAILS); real function restored; suite passes with the control removed"
  else echo "CONTROL-PLANTED-FALLBACK: NOT SATISFIED (rc1=$RC1 got=[$GOT] rc2=$RC2)"; fi
} >> "$OUT/control_planted_fallback.log" 2>&1
cat "$OUT/control_planted_fallback.log"
grep -q '^CONTROL-PLANTED-FALLBACK: CAUGHT' "$OUT/control_planted_fallback.log"

#!/usr/bin/env bash
# Full proof: guard self-test -> GUARD-IDENTITY-CONTROL-01 -> reset -> run 1
#             -> HARNESS-FAIL-CONTROL-01 -> MUT-CLAMP-OWED-01 (plants, grades, restores)
#             -> fixture hashes re-verified -> reset -> run 2 -> reproducibility comparison.
# Every control files its evidence under evidence/control/ and is outside the normal
# counts. A control's own non-zero run exit is expected and recorded, never masked.
set -uo pipefail
cd "$(dirname "$0")/.."
LOG="evidence/CAMPAIGN_$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p evidence
step() { echo; echo "=== $* ==="; }
{
  step "connection guard self-test"; scripts/guard_selftest.sh; G=$?; echo "guard self-test exit: $G"; [ $G -eq 0 ] || exit 3
  step "GUARD-IDENTITY-CONTROL-01 (successful wrong-database login, then identity refusal)"
  scripts/guard_identity_control.sh; GI=$?; echo "guard identity control exit: $GI"
  step "reset 1";  scripts/reset.sh; R=$?; echo "reset exit: $R"; [ $R -eq 0 ] || exit 2
  step "normal run 1"; scripts/run.sh; RC1=$?; echo "normal run 1 exit: $RC1"
  RUN1="$(ls -d evidence/PMV-*-normal | tail -1)"
  step "HARNESS-FAIL-CONTROL-01 (deliberate failure; non-zero exit expected)"
  scripts/run.sh --control fixtures/control/HARNESS-FAIL-CONTROL-01.csv; RCC=$?; echo "control run exit: $RCC"
  step "MUT-CLAMP-OWED-01 (clamp-to-zero planted in both priced paths; failure expected; code restored)"
  scripts/mutation_control.sh; MUT=$?; echo "mutation control exit: $MUT (0 = mutation caught on both paths and correct code restored)"
  step "canonical fixture hashes after the controls"; sha256sum -c fixtures/FIXTURES_SHA256.txt; H=$?

  step "reset 2";  scripts/reset.sh; R=$?; echo "reset exit: $R"; [ $R -eq 0 ] || exit 2
  step "normal run 2"; scripts/run.sh; RC2=$?; echo "normal run 2 exit: $RC2"
  RUN2="$(ls -d evidence/PMV-*-normal | tail -1)"
  step "reproducibility: $RUN1 vs $RUN2"; scripts/compare_runs.sh "$RUN1" "$RUN2"; CMP=$?; echo "compare exit: $CMP"
  step "campaign summary"
  echo "guard identity control $GI | normal run 1 exit $RC1 | wrong-expectation control exit $RCC | mutation control $MUT | fixture hashes after controls $H | normal run 2 exit $RC2 | reproducibility $CMP"
  if [ $GI -eq 0 ] && [ $MUT -eq 0 ] && [ $RC1 -eq 0 ] && [ $RCC -eq 1 ] && [ $H -eq 0 ] && [ $RC2 -eq 0 ] && [ $CMP -eq 0 ]; then echo "CAMPAIGN: engineering proof complete"; exit 0
  else echo "CAMPAIGN: NOT complete"; exit 1; fi
} 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"

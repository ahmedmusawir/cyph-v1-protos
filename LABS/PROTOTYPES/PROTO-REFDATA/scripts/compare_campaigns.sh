#!/usr/bin/env bash
# Compares the outcome files of two campaigns. Offline.
#   compare_campaigns.sh CAMPAIGN_DIR_1 CAMPAIGN_DIR_2
# The files in actual/ carry no timestamps, process ids or sequence values that
# vary between runs: lookup results, audit events with hashes, releases, stages,
# rejection reasons, update checks, load outcomes and assertion results.
set -uo pipefail
A="${1:?first campaign}"; B="${2:?second campaign}"
N="$(ls "$A/actual"/*.csv | wc -l)"
echo "campaign 1: $A ($(sed -n 's/^started_utc=//p' "$A/environment.txt") to $(sed -n 's/^finished_utc=//p' "$A/environment.txt"))"
echo "campaign 2: $B ($(sed -n 's/^started_utc=//p' "$B/environment.txt") to $(sed -n 's/^finished_utc=//p' "$B/environment.txt"))"
for f in "$A"/actual/*.csv; do
  b="$(basename "$f")"; ha="$(sha256sum "$f" | cut -d' ' -f1)"; hb="$(sha256sum "$B/actual/$b" 2>/dev/null | cut -d' ' -f1)"
  printf '%-22s rows=%-3s %s %s\n' "$b" "$(($(wc -l < "$f") - 1))" "$ha" "$([ "$ha" = "$hb" ] && echo SAME || echo DIFFERENT)"
done
if diff -r "$A/actual" "$B/actual" > /dev/null; then echo "CAMPAIGNS COMPARE: IDENTICAL ($N outcome files)"; exit 0
else diff -r "$A/actual" "$B/actual" | head -40; echo "CAMPAIGNS COMPARE: DIFFERENT"; exit 1; fi

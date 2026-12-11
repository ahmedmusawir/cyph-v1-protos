#!/usr/bin/env bash
# RW-1 (e): shows that the rework changed no earlier outcome. Offline.
#   compare_with_candidate.sh CANDIDATE_CAMPAIGN_DIR NEW_CAMPAIGN_DIR
# CANDIDATE_CAMPAIGN_DIR is a campaign of the candidate issue (202 expected
# results). Every outcome file it holds must be byte-identical in the new
# campaign, except assertions.csv, whose candidate content must be the exact
# beginning of the new file (new assertions are appended, none changed).
# Files that exist only in the new campaign are listed as additions.
set -uo pipefail
A="${1:?candidate campaign}"; B="${2:?new campaign}"; RC=0
for f in "$A"/actual/*.csv; do
  b="$(basename "$f")"
  if [ "$b" = assertions.csv ]; then
    if [ "$(head -c "$(stat -c %s "$f")" "$B/actual/$b" | sha256sum)" = "$(sha256sum < "$f")" ]; then
      echo "$b: candidate rows unchanged; $(( $(wc -l < "$B/actual/$b") - $(wc -l < "$f") )) rows appended"
    else echo "$b: CANDIDATE ROWS CHANGED"; RC=1; fi
  elif cmp -s "$f" "$B/actual/$b"; then echo "$b: byte-identical ($(sha256sum "$f" | cut -c1-64))"
  else echo "$b: DIFFERENT"; RC=1; fi
done
for f in "$B"/actual/*.csv; do [ -e "$A/actual/$(basename "$f")" ] || echo "$(basename "$f"): addition ($(( $(wc -l < "$f") - 1 )) rows)"; done
[ "$RC" -eq 0 ] && echo "CANDIDATE OUTCOMES: UNCHANGED" || echo "CANDIDATE OUTCOMES: CHANGED"
exit "$RC"

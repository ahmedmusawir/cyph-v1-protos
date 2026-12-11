#!/usr/bin/env bash
# Compares two normal run directories for reproducibility. Exit 0 = identical results.
set -uo pipefail
A="${1:?run dir A}"; B="${2:?run dir B}"; RC=0
for f in results_fields.csv results_vectors.csv agreement.csv helper_controls.csv wac_boundary.csv integrity.csv counts.csv \
         float8_differences.csv db_fixture_digest.txt summary.txt; do
  if cmp -s "$A/$f" "$B/$f"; then echo "IDENTICAL  $f  $(sha256sum "$A/$f" | cut -c1-16)"; else echo "DIFFERENT  $f"; RC=1; fi
done
if diff <(grep -v '^#' "$A/fixture_hashes.txt") <(grep -v '^#' "$B/fixture_hashes.txt") >/dev/null; then echo "IDENTICAL  fixture file hashes"; else echo "DIFFERENT  fixture file hashes"; RC=1; fi
exit $RC

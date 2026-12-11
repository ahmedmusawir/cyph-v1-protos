#!/bin/sh
# Writes samples/<fixture>/<filter>/preview.html and report.pdf for every fixture and filter.
# Usage: sh scripts/make_samples.sh [output directory, default samples/]
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=${1:-"$ROOT/samples"}
for dir in "$ROOT"/fixtures/*/; do
  fx=$(basename "$dir")
  for filter in all positive negative; do
    python3 -I "$ROOT/generate.py" --fixture "$dir" --filter "$filter" \
      --generated-on "2026-12-09 15:00 UTC" --out "$OUT/$fx/$filter"
  done
done

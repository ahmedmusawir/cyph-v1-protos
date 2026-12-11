#!/bin/sh
# PROTO-PDF: the whole verification, into a new evidence directory.
#   sh scripts/run_all.sh /some/new/evidence/dir
# Needs: python3 (standard library only) and poppler-utils (pdftotext, pdfinfo, pdffonts).
# No database, no network, no environment file. Last line on success: RUN_ALL: ALL OK
set -eu
LC_ALL=C.UTF-8; export LC_ALL
ROOT=$(cd "$(dirname "$0")/.." && pwd)
[ $# -eq 1 ] || { echo "usage: sh scripts/run_all.sh /some/new/evidence/dir"; exit 2; }
EV=$1
[ ! -e "$EV" ] || { echo "refusing: $EV already exists"; exit 2; }
mkdir -p "$EV"; EV=$(cd "$EV" && pwd)
step() { echo; echo "== $1"; }

step "1. runtime (recorded, not compared)"
{ python3 --version; pdftotext -v 2>&1 | head -1; awk -W version 2>/dev/null | head -1 || true; uname -sr; } | tee "$EV/runtime_versions.txt"

step "2. fixtures and expected files are the ones frozen before the generator existed"
( cd "$ROOT" && tail -n +2 expected/FROZEN_BEFORE_GENERATOR_SHA256.txt | sha256sum -c --quiet - ) && echo "frozen files: all match"

step "3. the expected files can be rebuilt by the independent method (shell and awk) and come out the same"
TMP=$(mktemp -d)
mkdir -p "$TMP/expected" && cp -r "$ROOT/fixtures" "$TMP/fixtures" && cp "$ROOT/expected/make_expected.sh" "$TMP/expected/"
sh "$TMP/expected/make_expected.sh" > /dev/null
for f in "$TMP"/expected/*.rows.csv "$TMP"/expected/*.summary.txt; do cmp -s "$f" "$ROOT/expected/$(basename "$f")" || { echo "DIFFERS: $(basename "$f")"; exit 1; }; done
echo "rebuilt expected files: $(ls "$TMP"/expected/*.rows.csv "$TMP"/expected/*.summary.txt | wc -l) identical"
rm -rf "$TMP"

step "4. suite, run 1"
python3 -I "$ROOT/scripts/run_suite.py" --out "$EV/run1"
step "5. suite, run 2"
python3 -I "$ROOT/scripts/run_suite.py" --out "$EV/run2"
step "6. the two runs' outcome files are identical"
diff -r "$EV/run1/outcomes" "$EV/run2/outcomes" && echo "outcome files identical: $(find "$EV/run1/outcomes" -type f | wc -l) files"

step "7. controls: wrong expectation and planted defects, on temporary copies"
python3 -I "$ROOT/scripts/run_controls.py" --out "$EV/controls"

step "8. suite again after the controls (real code untouched)"
python3 -I "$ROOT/scripts/run_suite.py" --out "$EV/run3_after_controls"
diff -r "$EV/run1/outcomes" "$EV/run3_after_controls/outcomes" && echo "run 3 outcome files identical to run 1"

step "9. shipped sample PDFs carry the same text as this run's exports"
n=0
for pdf in "$ROOT"/samples/*/*/report.pdf; do
  rel=${pdf#"$ROOT"/samples/}
  [ "$(pdftotext -layout "$pdf" - | sha256sum)" = "$(pdftotext -layout "$EV/run1/work/out/$rel" - | sha256sum)" ] || { echo "SAMPLE DIFFERS: $rel"; exit 1; }
  n=$((n + 1))
done
echo "sample PDFs matching this run: $n"

step "10. font and page listing of the shipped samples"
for pdf in "$ROOT"/samples/*/*/report.pdf; do
  echo "--- ${pdf#"$ROOT"/}"; pdfinfo "$pdf" | grep -E '^(Pages|Page size|Tagged|PDF version)'; pdffonts "$pdf"
done > "$EV/sample_font_listing.txt"
if grep -E '^[A-Z]{6}\+' "$EV/sample_font_listing.txt" | awk '{ if ($(NF-4) != "yes") bad = 1 } END { exit bad }'; then
  echo "every font in every sample is embedded ($(grep -c '^--- ' "$EV/sample_font_listing.txt") files listed)"
else echo "A FONT IS NOT EMBEDDED"; exit 1; fi

# Keep the evidence small: the outcome files hold what was read, and samples/ holds the same exports.
# Run 1 keeps only the label-change test's files (its preview, PDF and the changed settings).
rm -rf "$EV/run2/work" "$EV/run3_after_controls/work" "$EV/run1/work/out" "$EV/run1/work/out_repeat" \
       "$EV/run1/work/refusal_inputs" "$EV/run1/work/refusal_out"
echo
echo "RUN_ALL: ALL OK"

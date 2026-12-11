#!/bin/sh
# Builds the handoff ZIP and its sidecar in ~/Downloads. Never overwrites a delivered file.
#   sh scripts/build_handoff.sh
set -eu
LC_ALL=C; export LC_ALL
NAME=PROTO_PDF_HANDOFF_CANDIDATE_v1_0
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEST=${HANDOFF_DEST:-"$HOME/Downloads"}
[ ! -e "$DEST/$NAME.zip" ] || { echo "refusing: $DEST/$NAME.zip exists; a re-issue needs a new name"; exit 2; }
cd "$ROOT"
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -f SHA256SUMS.txt INVENTORY.csv
echo "path,bytes,sha256" > INVENTORY.csv
find . -type f ! -name SHA256SUMS.txt ! -name INVENTORY.csv | sed 's|^\./||' | sort | while read -r f; do
  printf '%s,%s,%s\n' "$f" "$(wc -c < "$f")" "$(sha256sum "$f" | cut -c1-64)"
done >> INVENTORY.csv
# INVENTORY.csv lists every file but itself and SHA256SUMS.txt, plus one row for itself (hash left blank).
printf '%s,%s,%s\n' "INVENTORY.csv" "" "see SHA256SUMS.txt" >> INVENTORY.csv
find . -type f ! -name SHA256SUMS.txt | sed 's|^\./||' | sort | xargs -d '\n' sha256sum > SHA256SUMS.txt
sh scripts/verify_offline.sh
STAGE=$(mktemp -d)
mkdir "$STAGE/$NAME" && cp -a . "$STAGE/$NAME/"
( cd "$STAGE" && zip -q -r -X "$NAME.zip" "$NAME" )
cp "$STAGE/$NAME.zip" "$DEST/$NAME.zip"
( cd "$DEST" && sha256sum "$NAME.zip" > "$NAME.zip.sha256" && cat "$NAME.zip.sha256" )
echo "files in package: $(wc -l < SHA256SUMS.txt)   bytes: $(wc -c < "$DEST/$NAME.zip")"
rm -rf "$STAGE"

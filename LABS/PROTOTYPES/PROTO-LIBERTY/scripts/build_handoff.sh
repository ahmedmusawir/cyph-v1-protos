#!/usr/bin/env bash
# Builds the handoff ZIP and its sidecar. Usage: build_handoff.sh OUTPUT_DIR
# Refuses to overwrite a delivered file. Leaves out Python caches. Refuses if a
# credential, endpoint, env or raw-response file, or one of Frank's files, is in the stage.
set -eu
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; MODULE="$(cd "$HERE/.." && pwd)"
OUT="$(cd "$1" && pwd)"; NAME=PROTO_LIBERTY_HANDOFF_FINAL_v1_0
[ ! -e "$OUT/$NAME.zip" ] || { echo "REFUSED: $OUT/$NAME.zip already exists; a re-issue needs a new name"; exit 2; }
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
mkdir "$STAGE/$NAME"
(cd "$MODULE" && tar --exclude='__pycache__' --exclude='.gitignore' --exclude=./SHA256SUMS.txt --exclude=./INVENTORY.csv -cf - .) | (cd "$STAGE/$NAME" && tar -xf -)
cd "$STAGE/$NAME"
if find . \( -name '*.pgpass' -o -name '.env*' -o -name '*.env' -o -name '*.endpoint' -o -name 'liberty_client.py' -o -name 'imports.py' -o -name 'liberty_api_endpoints.csv' -o -name '*.body' -o -name '*.meta.json' \) | grep -q .; then
  echo "REFUSED: a file that must stay out is in the stage"; exit 3; fi
echo "path,bytes,sha256" > INVENTORY.csv
find . -type f ! -name INVENTORY.csv ! -name SHA256SUMS.txt -printf '%P\n' | LC_ALL=C sort | while IFS= read -r f; do
  printf '"%s",%s,%s\n' "$f" "$(stat -c %s "$f")" "$(sha256sum "$f" | cut -d' ' -f1)" >> INVENTORY.csv
done
find . -type f ! -name SHA256SUMS.txt -printf '%P\n' | LC_ALL=C sort | xargs -d '\n' sha256sum > SHA256SUMS.txt
cd "$STAGE"; zip -q -r -X "$OUT/$NAME.zip" "$NAME"
(cd "$OUT" && sha256sum "$NAME.zip" > "$NAME.zip.sha256" && cat "$NAME.zip.sha256")
echo "files: $(($(wc -l < "$STAGE/$NAME/INVENTORY.csv") - 1)) listed in INVENTORY.csv; bytes: $(stat -c %s "$OUT/$NAME.zip")"

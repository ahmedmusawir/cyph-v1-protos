#!/usr/bin/env bash
# Build the portable handoff ZIP from this module. The ZIP is PRIVATE: it
# contains the FUL slice. Usage: build_handoff.sh OUTPUT_DIR
# Refuses to overwrite. Leaves out Python caches and repository-only ignore
# files. Refuses if a parent extract, a credential file or an env file is in
# the stage.
set -eu
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODULE="$(cd "$HERE/.." && pwd)"
OUT="$(cd "$1" && pwd)"
NAME=PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0
[ -e "$OUT/$NAME.zip" ] && { echo "REFUSED: $OUT/$NAME.zip already exists"; exit 2; }
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir "$STAGE/$NAME"
(cd "$MODULE" && tar --exclude='__pycache__' --exclude='.gitignore' --exclude=./SHA256SUMS.txt --exclude=./INVENTORY.csv -cf - .) | (cd "$STAGE/$NAME" && tar -xf -)
cd "$STAGE/$NAME"
if find . \( -name 'ful_api_download*' -o -name '*.pgpass' -o -name '.env*' -o -name 'refdata.endpoint' \) | grep -q .; then
  echo "REFUSED: a parent extract, credential or env file is in the stage"; exit 3; fi
echo "path,bytes,sha256" > INVENTORY.csv
find . -type f ! -name INVENTORY.csv ! -name SHA256SUMS.txt -printf '%P\n' | LC_ALL=C sort | while IFS= read -r f; do
  printf '"%s",%s,%s\n' "$f" "$(stat -c %s "$f")" "$(sha256sum "$f" | cut -d' ' -f1)" >> INVENTORY.csv
done
find . -type f ! -name SHA256SUMS.txt -printf '%P\n' | LC_ALL=C sort | xargs -d '\n' sha256sum > SHA256SUMS.txt
cd "$STAGE"
zip -q -r -X "$OUT/$NAME.zip" "$NAME"
(cd "$OUT" && sha256sum "$NAME.zip" > "$NAME.zip.sha256")
echo "built $OUT/$NAME.zip"
cat "$OUT/$NAME.zip.sha256"
echo "files: $(($(wc -l < "$STAGE/$NAME/INVENTORY.csv") - 1)) listed in INVENTORY.csv"

#!/usr/bin/env bash
# Removes everything real that Parts B and C left on this machine:
#   the live folder  ~/.cache/cyph-protos/liberty-live/   (raw responses, ledger, logs, state)
#   the live database cyph_proto_liberty_live              (dropped)
# The credentials file is the Director's and is NOT touched.
# THE DIRECTOR DECIDES WHEN TO RUN THIS. It asks for the word DELETE.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
LIVE="$HOME/.cache/cyph-protos/liberty-live"
printf 'This deletes %s and drops the database cyph_proto_liberty_live. Type DELETE to go on: ' "$LIVE"
read -r answer; [ "$answer" = "DELETE" ] || { echo "nothing done"; exit 1; }
python3 -I - "$HERE" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from plb import db
owner = db.connect("owner", "plb-live-cleanup")          # connected to the Part A database; the guard allows nothing else
owner.q("drop database if exists cyph_proto_liberty_live;")
print("database cyph_proto_liberty_live dropped (run scripts/setup_admin.sh again to recreate it empty)")
PY
rm -rf "$LIVE"
echo "live folder removed"

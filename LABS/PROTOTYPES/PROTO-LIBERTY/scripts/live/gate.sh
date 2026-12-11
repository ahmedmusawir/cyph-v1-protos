#!/usr/bin/env bash
# Runs one live script with its output held in the live folder, then releases
# the output only if the leak check passes. Error text never leaves the live folder.
#   gate.sh [--copy-to DIR] SCRIPT.py [args...]
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COPY=(); if [ "${1:-}" = "--copy-to" ]; then COPY=(--copy-to "$2"); shift 2; fi
SCRIPT="${1:?script}"; shift
LIVE="${LIBERTY_DRYRUN_DIR:-$HOME/.cache/cyph-protos/liberty-live}"
umask 077; mkdir -p "$LIVE/outbox" "$LIVE/log"
NAME="$(basename "$SCRIPT" .py)"; STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$LIVE/outbox/$NAME.$STAMP.txt"; ERR="$LIVE/log/$NAME.$STAMP.err"
python3 -I "$HERE/$SCRIPT" "$@" > "$OUT" 2> "$ERR"; RC=$?
python3 -I "$HERE/release.py" "${COPY[@]}" "$OUT"; LRC=$?
echo "[gate] $NAME exit code $RC; error text $(wc -c < "$ERR") bytes (kept in the live folder, not shown); leak check exit code $LRC"
[ "$RC" -eq 0 ] && [ "$LRC" -eq 0 ]

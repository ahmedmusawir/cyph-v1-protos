#!/usr/bin/env bash
# Part C wrapper. While real rows pass through the database, the server's log is
# written inside the live folder, not in its usual place. Output goes through
# the leak check before it is shown. No Liberty call is made.
#   part_c.sh SERVER_DIR        (e.g. ~/.cache/cyph-protos/liberty/c1)
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIR="${1:?server directory}"
LIVE="${LIBERTY_DRYRUN_DIR:-$HOME/.cache/cyph-protos/liberty-live}"
umask 077; mkdir -p "$LIVE/log"
"$HERE/../local_cluster.sh" stop "$DIR" >/dev/null
"$HERE/../local_cluster.sh" start "$DIR" "$LIVE/log/server_part_c.log" >/dev/null
"$HERE/gate.sh" --copy-to "$HERE/../../live_results" live_import.py; RC=$?
"$HERE/../local_cluster.sh" stop "$DIR" >/dev/null
"$HERE/../local_cluster.sh" start "$DIR" >/dev/null
echo "[part_c] server log for this step is in the live folder; server restarted with its usual log"
exit "$RC"

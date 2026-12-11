#!/usr/bin/env bash
# OPTIONAL helper: a private, throwaway PostgreSQL server owned by the current
# OS user, for a reviewer who wants a fresh local database without sudo.
# It is a separate server from any system cluster. It listens only on a local
# socket directory, plus 127.0.0.1 when MODE is tcp. No database connection is
# made here; roles and the database are created by scripts/setup_admin.sh.
#
#   local_cluster.sh init  DIR PORT tcp|socket [PG_BIN_DIR]
#   local_cluster.sh start DIR [LOGFILE]   (LOGFILE: where the server log goes; Part C puts it in the live folder)
#   local_cluster.sh stop  DIR
#   local_cluster.sh status DIR
# DIR must be an absolute path outside this module, short enough for a socket path.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CMD="${1:-}"; DIR="${2:-}"
case "$DIR" in /*) ;; *) echo "DIR must be an absolute path" >&2; exit 2 ;; esac
case "$DIR/" in "$ROOT"/*) echo "DIR must be outside the module" >&2; exit 2 ;; esac
find_bin() {
  if [ -n "${1:-}" ]; then echo "$1"; return; fi
  if [ -f "$DIR/pg_bin" ]; then cat "$DIR/pg_bin"; return; fi
  ls -d /usr/lib/postgresql/*/bin 2>/dev/null | while read -r b; do if [ -x "$b/initdb" ]; then echo "$b"; fi; done | sort -V | tail -1
}
case "$CMD" in
  init)
    PORT="${3:?port}"; MODE="${4:?tcp or socket}"; BIN="$(find_bin "${5:-}")"
    [ -x "$BIN/initdb" ] || { echo "no initdb found; pass PG_BIN_DIR" >&2; exit 2; }
    [ ! -e "$DIR/data" ] || { echo "$DIR/data already exists" >&2; exit 2; }
    case "$MODE" in tcp) LISTEN=127.0.0.1 ;; socket) LISTEN= ;; *) echo "MODE must be tcp or socket" >&2; exit 2 ;; esac
    umask 077; mkdir -p "$DIR/sock"; echo "$BIN" > "$DIR/pg_bin"
    for v in $(compgen -e | grep -E '^PG[A-Z_]*$' || true); do unset "$v"; done
    "$BIN/initdb" -D "$DIR/data" -U "$(id -un)" -E UTF8 --locale=C.UTF-8 --auth-local=peer --auth-host=scram-sha-256 >/dev/null
    cat >> "$DIR/data/postgresql.conf" <<CONF
# --- PROTO-LIBERTY throwaway server ---
port = $PORT
listen_addresses = '$LISTEN'
unix_socket_directories = '$DIR/sock'
unix_socket_permissions = 0700
password_encryption = scram-sha-256
# Statement text is never written to the server log, so a failed statement cannot put row data there.
log_min_error_statement = panic
log_statement = 'none'
CONF
    cat > "$DIR/data/pg_hba.conf" <<HBA
# PROTO-LIBERTY throwaway server: OS owner by peer on the socket; everyone else by password; loopback only.
local all $(id -un) peer
local all all scram-sha-256
host  all all 127.0.0.1/32 scram-sha-256
HBA
    echo "initialised $DIR (port $PORT, mode $MODE, $("$BIN/postgres" --version))" ;;
  start)  BIN="$(find_bin)"; "$BIN/pg_ctl" -D "$DIR/data" -l "${3:-$DIR/server.log}" -w start >/dev/null && echo "started: $("$BIN/pg_ctl" -D "$DIR/data" status | head -1)" ;;
  stop)   BIN="$(find_bin)"; "$BIN/pg_ctl" -D "$DIR/data" -m fast -w stop >/dev/null && echo "stopped" ;;
  status) BIN="$(find_bin)"; "$BIN/pg_ctl" -D "$DIR/data" status | head -1 ;;
  *) echo "usage: local_cluster.sh init|start|stop|status DIR [PORT tcp|socket [PG_BIN_DIR]]" >&2; exit 2 ;;
esac

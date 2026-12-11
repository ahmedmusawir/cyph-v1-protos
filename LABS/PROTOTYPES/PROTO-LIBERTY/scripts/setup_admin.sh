#!/usr/bin/env bash
# ONE-TIME BOOTSTRAP for a fresh private server (made by scripts/local_cluster.sh).
# Narrow, documented exception to the runtime guard: it connects to the
# "postgres" maintenance database over the local Unix socket only, as that
# server's superuser (the OS user who initialised it), to create the four roles
# and two databases listed in sql/00_admin_setup.sql. It writes, outside the
# module, a pgpass file (0600) and the endpoint file the guard reads. Passwords
# are generated here, never printed, never in the module. No env file is read.
#
#   setup_admin.sh SOCKET_DIR PORT
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOCK="${1:?socket directory}"; PORT="${2:?port}"
CONFIG_DIR="${LIBERTY_CONFIG_DIR:-$HOME/.config/cyph-protos}"
case "$CONFIG_DIR/" in "$ROOT"/*) echo "config directory must be outside the module" >&2; exit 2 ;; esac
case "$SOCK" in /*) ;; *) echo "SOCKET_DIR must be absolute" >&2; exit 2 ;; esac
[[ "$PORT" =~ ^[0-9]{1,5}$ ]] || { echo "bad port" >&2; exit 2; }
[ -S "$SOCK/.s.PGSQL.$PORT" ] || { echo "no local PostgreSQL socket $SOCK/.s.PGSQL.$PORT" >&2; exit 2; }
for v in $(compgen -e | grep -E '^(PG[A-Z_]*|DATABASE_URL)$' || true); do unset "$v"; done
umask 077; mkdir -p "$CONFIG_DIR"
gen() { head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32; }
ROLES=(owner importer reader_a reader_b); declare -A PW; ARGS=()
for r in "${ROLES[@]}"; do PW[$r]="$(gen)"; ARGS+=(-v "pw_$r=${PW[$r]}"); done
env -i PATH="$PATH" psql -X -q -h "$SOCK" -p "$PORT" -d postgres "${ARGS[@]}" < "$ROOT/sql/00_admin_setup.sql" >/dev/null
for d in cyph_proto_liberty cyph_proto_liberty_live; do for r in "${ROLES[@]}"; do
  printf '127.0.0.1:%s:%s:cyph_plb_%s:%s\n' "$PORT" "$d" "$r" "${PW[$r]}"; done; done > "$CONFIG_DIR/liberty.pgpass"
chmod 600 "$CONFIG_DIR/liberty.pgpass"; unset PW ARGS
# server_dir is not used by the guard; the forbidden-value search uses it to find this server's log.
printf 'host=127.0.0.1\nport=%s\nserver_dir=%s\n' "$PORT" "$(dirname "$SOCK")" > "$CONFIG_DIR/liberty.endpoint"
echo "Roles and databases ready. Endpoint 127.0.0.1 port $PORT written to $CONFIG_DIR/liberty.endpoint; passwords in $CONFIG_DIR/liberty.pgpass (not shown)."

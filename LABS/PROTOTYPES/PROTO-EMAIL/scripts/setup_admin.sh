#!/usr/bin/env bash
# ONE-TIME BOOTSTRAP for a fresh local server. Narrow, documented exception to
# the runtime guard: it connects to the "postgres" maintenance database over a
# local Unix socket only, as that server's superuser, to create
#   roles    cyph_pem_owner, cyph_pem_runtime   (both non-superuser)
#   database cyph_proto_email                 (owned by cyph_pem_owner)
# and writes, outside the module, a pgpass file (0600) and the endpoint file the
# guard reads. Passwords are generated here, never printed, never in the module.
# No .env file is read. It never touches cyph_proto_math_vectors or cyph_proto_refdata;
# the SQL refuses both by name.
#
#   setup_admin.sh SOCKET_DIR PORT tcp|socket [--sudo-postgres]
# SOCKET_DIR  directory holding the server's .s.PGSQL.PORT socket
# tcp|socket  which endpoint the prototype will use afterwards (127.0.0.1 or the socket)
# --sudo-postgres  act as the OS user "postgres" (system cluster); default is the
#                  current OS user (a private server made by local_cluster.sh)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOCK="${1:?socket directory}"; PORT="${2:?port}"; KIND="${3:?tcp or socket}"; SUDO="${4:-}"
CONFIG_DIR="${EMAIL_CONFIG_DIR:-$HOME/.config/cyph-protos}"
case "$CONFIG_DIR/" in "$ROOT"/*) echo "config directory must be outside the module" >&2; exit 2 ;; esac
case "$SOCK" in /*) ;; *) echo "SOCKET_DIR must be absolute" >&2; exit 2 ;; esac
[[ "$PORT" =~ ^[0-9]{1,5}$ ]] || { echo "bad port" >&2; exit 2; }
case "$KIND" in tcp) HOST=127.0.0.1 ;; socket) HOST="$SOCK" ;; *) echo "third argument must be tcp or socket" >&2; exit 2 ;; esac
[ -S "$SOCK/.s.PGSQL.$PORT" ] || { echo "no local PostgreSQL socket $SOCK/.s.PGSQL.$PORT" >&2; exit 2; }
for v in $(compgen -e | grep -E '^(PG[A-Z_]*|DATABASE_URL)$' || true); do unset "$v"; done
umask 077; mkdir -p "$CONFIG_DIR"
gen() { head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32; }
PW_OWNER="$(gen)"; PW_RUNTIME="$(gen)"
ADMIN=(env -i PATH="$PATH" psql -X -q -h "$SOCK" -p "$PORT" -d postgres -v owner_password="$PW_OWNER" -v runtime_password="$PW_RUNTIME")
[ "$SUDO" = "--sudo-postgres" ] && ADMIN=(sudo -u postgres "${ADMIN[@]}")
"${ADMIN[@]}" < "$ROOT/sql/00_admin_setup.sql" >/dev/null
{
  for H in 127.0.0.1 "$SOCK"; do
    printf '%s:%s:cyph_proto_email:cyph_pem_owner:%s\n' "$H" "$PORT" "$PW_OWNER"
    printf '%s:%s:cyph_proto_email:cyph_pem_runtime:%s\n' "$H" "$PORT" "$PW_RUNTIME"
  done
} > "$CONFIG_DIR/email.pgpass"
chmod 600 "$CONFIG_DIR/email.pgpass"; unset PW_OWNER PW_RUNTIME
printf 'host=%s\nport=%s\n' "$HOST" "$PORT" > "$CONFIG_DIR/email.endpoint"
echo "Roles and database ready. Endpoint $HOST port $PORT written to $CONFIG_DIR/email.endpoint; passwords in $CONFIG_DIR/email.pgpass (not shown)."

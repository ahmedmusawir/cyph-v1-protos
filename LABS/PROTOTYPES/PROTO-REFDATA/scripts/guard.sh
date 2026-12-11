# PROTO-REFDATA connection guard. Sourced by every script that touches the database.
# Follows the PROTO-MATH-VECTORS guard pattern, with the D-R1 additions:
#   - fixed database and role names; there is no override for them
#   - cyph_proto_math_vectors is refused BY NAME, before connecting and after
#   - the endpoint (loopback address or local socket directory, and port) is read
#     from a two-line file OUTSIDE the module, so a reviewer can point at a fresh
#     local server; it is parsed, never sourced, and only local values are accepted
#   - no server major version is pinned; the version is recorded, not compared
#   - no .env file is read, here or anywhere in this module; inherited connection
#     settings (PG*, DATABASE_URL, ...) are discarded
# No gcloud command appears in this module.
PRD_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly PRD_DB=cyph_proto_refdata PRD_RUNTIME=cyph_prd_runtime PRD_OWNER=cyph_prd_owner
readonly PRD_FORBIDDEN_DB=cyph_proto_math_vectors
readonly PRD_CONFIG_DIR="${REFDATA_CONFIG_DIR:-$HOME/.config/cyph-protos}"
readonly PRD_ENDPOINT_FILE="$PRD_CONFIG_DIR/refdata.endpoint" PRD_PASSFILE="$PRD_CONFIG_DIR/refdata.pgpass"

prd_refuse() { echo "GUARD REFUSAL: $*" >&2; exit 3; }

# 1. Discard anything inherited that could redirect a connection.
for _v in $(compgen -e | grep -E '^(PG[A-Z_]*|DATABASE_URL|DATABASE_URI|POSTGRES[A-Z_]*|SUPABASE[A-Z_]*|APBM[A-Z_]*)$' || true); do unset "$_v"; done
unset _v

# 2. Read the endpoint. Only "host=" and "port=" lines are used.
case "$PRD_CONFIG_DIR" in /*) ;; *) prd_refuse "config directory must be an absolute path" ;; esac
case "$PRD_CONFIG_DIR/" in "$PRD_ROOT"/*) prd_refuse "config directory must be outside the module" ;; esac
[ -f "$PRD_ENDPOINT_FILE" ] || prd_refuse "missing $PRD_ENDPOINT_FILE (run scripts/setup_admin.sh once)"
PRD_HOST="$(grep -E '^host=' "$PRD_ENDPOINT_FILE" | head -1 | cut -d= -f2-)"
PRD_PORT="$(grep -E '^port=' "$PRD_ENDPOINT_FILE" | head -1 | cut -d= -f2-)"
readonly PRD_HOST PRD_PORT
case "$PRD_HOST" in
  127.0.0.1|::1) readonly PRD_KIND=tcp ;;
  /*)            readonly PRD_KIND=socket ;;
  *)             prd_refuse "endpoint host '$PRD_HOST' is neither a loopback address nor a local socket directory" ;;
esac
[[ "$PRD_PORT" =~ ^[0-9]{1,5}$ ]] || prd_refuse "endpoint port '$PRD_PORT' is not a number"

export PGHOST="$PRD_HOST" PGPORT="$PRD_PORT" PGDATABASE="$PRD_DB" PGPASSFILE="$PRD_PASSFILE"
export PGSERVICEFILE=/dev/null PGCONNECT_TIMEOUT=5 PGAPPNAME="${PRD_APPNAME:-proto-refdata}" PGCLIENTENCODING=UTF8 PGTZ=UTC

# Refuse the math database by name. Used on the intended target before connecting.
prd_name_check() { [ "$1" != "$PRD_FORBIDDEN_DB" ] || prd_refuse "refusing $PRD_FORBIDDEN_DB by name"; }

# Pure comparison of an identity string read from the server. $1 identity, $2 expected role.
prd_identity_verdict() {
  local expected_addr="$PRD_HOST"; [ "$PRD_KIND" = socket ] && expected_addr=socket
  [ "${1%%|*}" != "$PRD_FORBIDDEN_DB" ] || prd_refuse "refusing $PRD_FORBIDDEN_DB by name (server identity: $1)"
  [ "$1" = "$PRD_DB|$2|$2|f|$expected_addr|$PRD_PORT" ] || prd_refuse "unexpected server identity: $1"
}

# 3. Validate the intended endpoint BEFORE connecting. $1 = runtime | owner
prd_guard_pre() {
  case "$1" in runtime) PRD_ROLE="$PRD_RUNTIME" ;; owner) PRD_ROLE="$PRD_OWNER" ;; *) prd_refuse "unknown role class '$1'" ;; esac
  export PGUSER="$PRD_ROLE"
  # -X: ignore ~/.psqlrc. -w: never prompt. Endpoint repeated explicitly on the command line.
  PRD_PSQL=(psql -X -w -q -v ON_ERROR_STOP=1 -h "$PRD_HOST" -p "$PRD_PORT" -U "$PRD_ROLE" -d "$PRD_DB")
  prd_name_check "$PRD_DB"
  [ -f "$PRD_PASSFILE" ] || prd_refuse "missing $PRD_PASSFILE (run scripts/setup_admin.sh once)"
  [ "$(stat -c %a "$PRD_PASSFILE")" = "600" ] || prd_refuse "pgpass file mode is not 0600"
  if [ "$PRD_KIND" = socket ]; then
    [ -S "$PRD_HOST/.s.PGSQL.$PRD_PORT" ] || prd_refuse "no local socket $PRD_HOST/.s.PGSQL.$PRD_PORT"
  else
    local listeners; listeners="$(ss -Htln "sport = :$PRD_PORT" | awk '{print $4}')"
    echo "$listeners" | grep -qxF -e "127.0.0.1:$PRD_PORT" -e "[::1]:$PRD_PORT" || prd_refuse "nothing is listening on loopback port $PRD_PORT"
    if echo "$listeners" | grep -qvE '^(127\.0\.0\.1|\[::1\]):'; then prd_refuse "port $PRD_PORT is also bound to a non-loopback address"; fi
  fi
}

# 4. Verify the ACTUAL server/database identity before any work. Uses PRD_PSQL as it stands.
prd_guard_post() {
  local id target i
  for i in "${!PRD_PSQL[@]}"; do [ "${PRD_PSQL[$i]}" = "-d" ] && target="${PRD_PSQL[$((i + 1))]}"; done
  prd_name_check "${target:-}"
  id="$("${PRD_PSQL[@]}" -At -F'|' -c "select current_database(), current_user, session_user,
        (select rolsuper from pg_roles where rolname = current_user),
        coalesce(host(inet_server_addr()), 'socket'), coalesce(inet_server_port(), current_setting('port')::int)")" \
    || prd_refuse "cannot connect to the prototype database"
  prd_identity_verdict "$id" "$PRD_ROLE"
}

prd_guard() { prd_guard_pre "$1"; prd_guard_post; }

# Recorded, never compared.
prd_versions() {
  echo "server_version=$("${PRD_PSQL[@]}" -At -c 'show server_version')"
  echo "server_version_num=$("${PRD_PSQL[@]}" -At -c 'show server_version_num')"
  echo "client=$(psql --version)"
  echo "endpoint_kind=$PRD_KIND endpoint_host=$PRD_HOST endpoint_port=$PRD_PORT"
}

# PROTO-MATH-VECTORS connection guard. Sourced by every runtime/test script.
# Waiver conditions enforced here:
#   - fixed LOCAL endpoint and fixed database/role; there is no override of any kind
#   - no .env file is read, here or anywhere in this module
#   - inherited connection settings (PG*, DATABASE_URL, ...) are discarded
#   - endpoint is validated before connecting; identity is verified after connecting
# No gcloud command appears in this module.
PMV_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly PMV_HOST=127.0.0.1 PMV_PORT=5432
readonly PMV_DB=cyph_proto_math_vectors PMV_ROLE=cyph_pmv_runtime
readonly PMV_PASSFILE="$HOME/.config/cyph-protos/pmv.pgpass"
readonly PMV_SERVER_MAJOR=17

# 1. Discard anything inherited that could redirect a connection.
for _v in $(compgen -e | grep -E '^(PG[A-Z_]*|DATABASE_URL|DATABASE_URI|POSTGRES[A-Z_]*|SUPABASE[A-Z_]*|APBM[A-Z_]*)$' || true); do unset "$_v"; done
unset _v
export PGHOST="$PMV_HOST" PGPORT="$PMV_PORT" PGDATABASE="$PMV_DB" PGUSER="$PMV_ROLE"
export PGPASSFILE="$PMV_PASSFILE" PGSERVICEFILE=/dev/null PGCONNECT_TIMEOUT=5 PGAPPNAME=proto-math-vectors
export PGCLIENTENCODING=UTF8 PGTZ=UTC
# -X: ignore ~/.psqlrc. -w: never prompt. Endpoint repeated explicitly on the command line.
PMV_PSQL=(psql -X -w -q -v ON_ERROR_STOP=1 -h "$PMV_HOST" -p "$PMV_PORT" -U "$PMV_ROLE" -d "$PMV_DB")

pmv_refuse() { echo "GUARD REFUSAL: $*" >&2; exit 3; }

# 2. Validate the intended endpoint BEFORE connecting.
pmv_guard_pre() {
  [ "$PMV_HOST" = "127.0.0.1" ] || pmv_refuse "host is not loopback"
  [ -f "$PMV_PASSFILE" ] || pmv_refuse "missing $PMV_PASSFILE (run scripts/setup_admin.sh once)"
  [ "$(stat -c %a "$PMV_PASSFILE")" = "600" ] || pmv_refuse "pgpass file mode is not 0600"
  ss -Htln "sport = :$PMV_PORT" | awk '{print $4}' | grep -qx "127.0.0.1:$PMV_PORT" \
    || pmv_refuse "nothing is listening on 127.0.0.1:$PMV_PORT"
  if ss -Htln "sport = :$PMV_PORT" | awk '{print $4}' | grep -qvE '^(127\.0\.0\.1|\[::1\]):'; then
    pmv_refuse "port $PMV_PORT is also bound to a non-loopback address"
  fi
}

# 3. Verify the ACTUAL server/database identity before any mutation.
pmv_guard_post() {
  local id
  id="$("${PMV_PSQL[@]}" -At -F'|' -c "select current_database(), current_user, session_user,
        (select rolsuper from pg_roles where rolname = current_user),
        host(inet_server_addr()), inet_server_port(),
        current_setting('server_version_num')::int / 10000")" || pmv_refuse "cannot connect to the prototype database"
  [ "$id" = "$PMV_DB|$PMV_ROLE|$PMV_ROLE|f|$PMV_HOST|$PMV_PORT|$PMV_SERVER_MAJOR" ] \
    || pmv_refuse "unexpected server identity: $id"
}

pmv_guard() { pmv_guard_pre; pmv_guard_post; }

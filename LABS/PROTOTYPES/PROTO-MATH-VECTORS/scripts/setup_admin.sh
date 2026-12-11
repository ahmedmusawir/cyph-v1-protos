#!/usr/bin/env bash
# ONE-TIME BOOTSTRAP — run by the Director; needs sudo to act as the postgres superuser.
# Narrow, documented exception to the runtime guard: it connects to the local
# "postgres" maintenance database over the Unix socket only, to create
#   role     cyph_pmv_runtime        (non-superuser)
#   database cyph_proto_math_vectors (owned by that role)
# The generated password is stored only in ~/.config/cyph-protos/pmv.pgpass (0600).
# It is never printed and never enters the repository. No .env file is read.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PASSDIR="$HOME/.config/cyph-protos"; PASSFILE="$PASSDIR/pmv.pgpass"
for v in $(compgen -e | grep -E '^(PG[A-Z_]*|DATABASE_URL)$' || true); do unset "$v"; done
[ -S /var/run/postgresql/.s.PGSQL.5432 ] || { echo "No local PostgreSQL socket on port 5432" >&2; exit 2; }
umask 077; mkdir -p "$PASSDIR"
PW="$(head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32)"
sudo -u postgres env -i PATH="$PATH" psql -X -q -h /var/run/postgresql -p 5432 -d postgres \
  -v pmv_password="$PW" < "$HERE/sql/01_admin_setup.sql" >/dev/null
printf '127.0.0.1:5432:cyph_proto_math_vectors:cyph_pmv_runtime:%s\n' "$PW" > "$PASSFILE"
chmod 600 "$PASSFILE"; unset PW
echo "Role and database ready. Password stored in $PASSFILE (not shown)."

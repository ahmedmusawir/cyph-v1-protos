"""PROTO-EMAIL connection guard and the only database access in this module.

Every entry point that touches the database gets its connection from
connect(). There is no other way to reach psql from this package.

The guard (math and reference-data pattern, D-E1 additions):
  - fixed database and role names; no override exists
  - the #1 math database and the #4 reference-data database are refused BY
    NAME, on the intended target before connecting and on the identity read
    from the server after connecting
  - the endpoint (loopback address or local socket directory, and port) is
    read from a two-line file OUTSIDE the module; it is parsed, never executed,
    and only local values are accepted
  - psql runs with an environment built from nothing: no inherited PG*,
    DATABASE_URL or provider variable reaches it
  - no server major version is pinned; the version is recorded, not compared
  - no .env file is read here or anywhere in this module
"""
import csv
import io
import os
import re
import shutil
import stat
import subprocess
import sys

DB_NAME = "cyph_proto_email"
RUNTIME_ROLE = "cyph_pem_runtime"
OWNER_ROLE = "cyph_pem_owner"
FORBIDDEN_DBS = ("cyph_proto_math_vectors", "cyph_proto_refdata")
MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class DbError(Exception):
    """A statement the server refused. sqlstate and the first message line."""

    def __init__(self, sqlstate, message):
        super().__init__("%s: %s" % (sqlstate, message))
        self.sqlstate = sqlstate
        self.message = message
        self.token = message.split(":")[0].strip()


def refuse(msg):
    print("GUARD REFUSAL: " + msg, file=sys.stderr)
    sys.exit(3)


def name_check(database):
    """Refuse the #1 and #4 databases by name. Called before any connection."""
    if database in FORBIDDEN_DBS:
        refuse("refusing %s by name" % database)


def config_dir():
    d = os.environ.get("EMAIL_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".config", "cyph-protos")
    if not os.path.isabs(d):
        refuse("config directory must be an absolute path")
    if (os.path.realpath(d) + os.sep).startswith(os.path.realpath(MODULE_ROOT) + os.sep):
        refuse("config directory must be outside the module")
    return d


def read_endpoint():
    """Returns (host, port, kind). Only 'host=' and 'port=' lines are used."""
    path = os.path.join(config_dir(), "email.endpoint")
    if not os.path.isfile(path):
        refuse("missing %s (run scripts/setup_admin.sh once)" % path)
    host = port = ""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.startswith("host=") and not host:
                host = line[5:]
            elif line.startswith("port=") and not port:
                port = line[5:]
    if host in ("127.0.0.1", "::1"):
        kind = "tcp"
    elif host.startswith("/"):
        kind = "socket"
    else:
        refuse("endpoint host '%s' is neither a loopback address nor a local socket directory" % host)
    if not re.fullmatch(r"[0-9]{1,5}", port):
        refuse("endpoint port '%s' is not a number" % port)
    return host, port, kind


def _listeners(port):
    """Addresses with a listening TCP socket on this port, read from /proc (no external tool)."""
    found = []
    for path, width in (("/proc/net/tcp", 8), ("/proc/net/tcp6", 32)):
        try:
            with open(path) as fh:
                rows = fh.read().splitlines()[1:]
        except OSError:
            continue
        for row in rows:
            f = row.split()
            addr, _, p = f[1].rpartition(":")
            if f[3] == "0A" and int(p, 16) == int(port) and len(addr) == width:
                found.append(addr)
    return found


LOOPBACK = ("0100007F", "00000000000000000000000001000000")


def identity_verdict(identity, role, host, port, kind):
    """Pure comparison of an identity string read from the server."""
    if identity.split("|")[0] in FORBIDDEN_DBS:
        refuse("refusing %s by name (server identity: %s)" % (identity.split("|")[0], identity))
    addr = "socket" if kind == "socket" else host
    if identity != "%s|%s|%s|f|%s|%s" % (DB_NAME, role, role, addr, port):
        refuse("unexpected server identity: " + identity)


IDENTITY_SQL = ("select current_database() || '|' || current_user || '|' || session_user || '|' || "
                "(select case when rolsuper then 't' else 'f' end from pg_roles where rolname = current_user) || '|' || "
                "coalesce(host(inet_server_addr()), 'socket') || '|' || "
                "coalesce(inet_server_port(), current_setting('port')::int);")


class Db:
    """One guarded target. Each call runs psql once; nothing is kept open."""

    def __init__(self, role_class, appname="proto-email", database=DB_NAME, passfile=None, pgoptions=None):
        if role_class not in ("runtime", "owner"):
            refuse("unknown role class '%s'" % role_class)
        self.role = RUNTIME_ROLE if role_class == "runtime" else OWNER_ROLE
        self.host, self.port, self.kind = read_endpoint()
        self.database = database
        name_check(database)                                   # before any connection
        self.passfile = passfile or os.path.join(config_dir(), "email.pgpass")
        if not os.path.isfile(self.passfile):
            refuse("missing %s (run scripts/setup_admin.sh once)" % self.passfile)
        if stat.S_IMODE(os.stat(self.passfile).st_mode) != 0o600:
            refuse("pgpass file mode is not 0600")
        if self.kind == "socket":
            sock = os.path.join(self.host, ".s.PGSQL." + self.port)
            if not (os.path.exists(sock) and stat.S_ISSOCK(os.stat(sock).st_mode)):
                refuse("no local socket " + sock)
        else:
            ls = _listeners(self.port)
            if not ls:
                refuse("nothing is listening on loopback port " + self.port)
            if any(a not in LOOPBACK for a in ls):
                refuse("port %s is also bound to a non-loopback address" % self.port)
        psql = shutil.which("psql")
        if not psql:
            refuse("psql not found on PATH")
        # -X: ignore ~/.psqlrc. -w: never prompt. Endpoint repeated explicitly.
        self.argv = [psql, "-X", "-w", "-q", "-v", "ON_ERROR_STOP=1", "-h", self.host, "-p", self.port,
                     "-U", self.role, "-d", database]
        # The environment is built from nothing. Nothing inherited reaches psql.
        self.env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PGPASSFILE": self.passfile,
                    "PGSERVICEFILE": "/dev/null", "PGCONNECT_TIMEOUT": "5", "PGAPPNAME": appname,
                    "PGCLIENTENCODING": "UTF8", "PGTZ": "UTC", "LC_ALL": "C.UTF-8"}
        if pgoptions:
            self.env["PGOPTIONS"] = pgoptions

    def verify_identity(self):
        """Compare the ACTUAL server/database identity before any work."""
        name_check(self.database)
        try:
            rows = self.q(IDENTITY_SQL)
        except DbError as e:
            refuse("cannot connect to the prototype database (%s)" % e.message)
        identity_verdict(rows[0][0], self.role, self.host, self.port, self.kind)
        return rows[0][0]

    def q(self, sql, **variables):
        """Run SQL from stdin. Values go in as psql variables (:'name'), never by string building."""
        argv = self.argv + ["--csv", "-t", "-v", "VERBOSITY=verbose"]
        for k, v in variables.items():
            argv += ["-v", "%s=%s" % (k, "" if v is None else v)]
        p = subprocess.run(argv + ["-f", "-"], input=sql, capture_output=True, text=True, env=self.env)
        if p.returncode != 0:
            m = re.search(r"(?:ERROR|FATAL):\s+([0-9A-Z]{5}):\s+(.*)", p.stderr)
            if m:
                raise DbError(m.group(1), m.group(2).strip())
            lines = p.stderr.strip().splitlines() or ["psql failed"]
            raise DbError("-----", lines[0].split("FATAL:")[-1].split("error:")[-1].strip())
        return list(csv.reader(io.StringIO(p.stdout)))

    def table(self, sql):
        """Header row and data rows of one query."""
        p = subprocess.run(self.argv + ["--csv", "-f", "-"], input=sql, capture_output=True, text=True, env=self.env)
        if p.returncode != 0:
            raise DbError("-----", p.stderr.strip().splitlines()[0] if p.stderr.strip() else "psql failed")
        rows = list(csv.reader(io.StringIO(p.stdout)))
        return rows[0], rows[1:]

    def one(self, sql, **variables):
        rows = self.q(sql, **variables)
        return rows[0][0] if rows else None

    def run_file(self, path):
        p = subprocess.run(self.argv + ["-f", path], capture_output=True, text=True, env=self.env)
        if p.returncode != 0:
            raise DbError("-----", p.stderr.strip().splitlines()[0] if p.stderr.strip() else "psql failed")
        return p.stdout

    def session(self, appname):
        """An interactive psql session (stdin/stdout pipes) on the same guarded target."""
        env = dict(self.env, PGAPPNAME=appname)
        return subprocess.Popen(self.argv + ["-At"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, env=env, bufsize=1)

    def versions(self):
        """Recorded, never compared."""
        return {"server_version": self.one("show server_version;"),
                "server_version_num": self.one("show server_version_num;"),
                "client": subprocess.run([self.argv[0], "--version"], capture_output=True, text=True).stdout.strip(),
                "endpoint_kind": self.kind}


def connect(role_class, appname="proto-email"):
    """The guard. Pre-connection checks, then the identity check, then the handle."""
    db = Db(role_class, appname)
    db.verify_identity()
    return db

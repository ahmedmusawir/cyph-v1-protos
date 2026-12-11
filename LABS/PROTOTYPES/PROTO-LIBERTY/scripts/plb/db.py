"""PROTO-LIBERTY connection guard and the only database access in this module.

Every entry point that touches the database gets its connection from connect().
There is no other way to reach psql from this package.

The guard (contract section 2, Addendum 02 section 6):
  - two database names are possible and nothing else: cyph_proto_liberty, and
    cyph_proto_liberty_live for Part C only (asked for explicitly with live=True)
  - cyph_proto_math_vectors, cyph_proto_refdata and cyph_proto_email are refused
    BY NAME, on the intended target before connecting and on the identity read
    from the server after connecting
  - four fixed roles, none of them a superuser; no override exists
  - the endpoint is read from a two-line file OUTSIDE the module; it is parsed,
    never executed; only the literal loopback address 127.0.0.1 is accepted
  - psql runs with an environment built from nothing: no inherited PG*,
    DATABASE_URL or other variable reaches it
  - no env file is read here or anywhere in this module
Every connection is written to the role log named by PLB_ROLE_LOG, so a run can
show which roles it used.
"""
import csv
import io
import os
import re
import shutil
import stat
import subprocess
import sys

DB_NAME = "cyph_proto_liberty"
LIVE_DB_NAME = "cyph_proto_liberty_live"
ROLES = {"owner": "cyph_plb_owner", "importer": "cyph_plb_importer",
         "reader_a": "cyph_plb_reader_a", "reader_b": "cyph_plb_reader_b"}
BYPASS_ROLE_CLASSES = ("owner",)          # the table owner is not subject to row-level security
FORBIDDEN_DBS = ("cyph_proto_math_vectors", "cyph_proto_refdata", "cyph_proto_email")
MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MARK = "<<PLB-END>>"


class DbError(Exception):
    """A statement the server refused: sqlstate and the first message line."""

    def __init__(self, sqlstate, message):
        super().__init__("%s: %s" % (sqlstate, message))
        self.sqlstate = sqlstate
        self.message = message


def refuse(msg):
    print("GUARD REFUSAL: " + msg, file=sys.stderr)
    sys.exit(3)


def name_check(database, live):
    """Before any connection."""
    if database in FORBIDDEN_DBS:
        refuse("refusing %s by name" % database)
    if database != (LIVE_DB_NAME if live else DB_NAME):
        refuse("refusing database '%s': only %s is allowed here" % (database, LIVE_DB_NAME if live else DB_NAME))


def config_dir():
    d = os.environ.get("LIBERTY_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".config", "cyph-protos")
    if not os.path.isabs(d):
        refuse("config directory must be an absolute path")
    if (os.path.realpath(d) + os.sep).startswith(os.path.realpath(MODULE_ROOT) + os.sep):
        refuse("config directory must be outside the module")
    return d


def read_endpoint():
    """Returns (host, port). Only 'host=' and 'port=' lines are used."""
    path = os.path.join(config_dir(), "liberty.endpoint")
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
    endpoint_check(host, port)
    return host, port


def server_log_path():
    """Where this private server writes its log, from the 'server_dir=' line of the endpoint file. None if not recorded."""
    with open(os.path.join(config_dir(), "liberty.endpoint"), encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("server_dir="):
                return os.path.join(line.rstrip("\n")[11:], "server.log")
    return None


def endpoint_check(host, port):
    if host != "127.0.0.1":
        refuse("endpoint host '%s' is not the literal loopback address 127.0.0.1" % host)
    if not re.fullmatch(r"[0-9]{1,5}", port):
        refuse("endpoint port '%s' is not a number" % port)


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


def identity_verdict(identity, database, role, port):
    """Pure comparison of an identity string read from the server."""
    if identity.split("|")[0] in FORBIDDEN_DBS:
        refuse("refusing %s by name (server identity: %s)" % (identity.split("|")[0], identity))
    if identity != "%s|%s|%s|f|f|127.0.0.1|%s" % (database, role, role, port):
        refuse("unexpected server identity: " + identity)


IDENTITY_SQL = ("select current_database() || '|' || current_user || '|' || session_user || '|' || "
                "(select case when rolsuper then 't' else 'f' end || '|' || case when rolbypassrls then 't' else 'f' end"
                " from pg_roles where rolname = current_user) || '|' || "
                "coalesce(host(inet_server_addr()), 'socket') || '|' || inet_server_port();")


class Db:
    """One guarded target. q() runs psql once; session() keeps one connection open."""

    def __init__(self, role_class, appname, live=False, database=None, quiet_errors=None):
        if role_class not in ROLES:
            refuse("unknown role class '%s'" % role_class)
        self.role_class, self.role, self.live = role_class, ROLES[role_class], live
        self.database = database or (LIVE_DB_NAME if live else DB_NAME)
        name_check(self.database, live)                           # before any connection
        self.host, self.port = read_endpoint()
        self.quiet_errors = quiet_errors                          # Part C: error text goes to this file, never to the caller
        passfile = os.path.join(config_dir(), "liberty.pgpass")
        if not os.path.isfile(passfile):
            refuse("missing %s (run scripts/setup_admin.sh once)" % passfile)
        if stat.S_IMODE(os.stat(passfile).st_mode) != 0o600:
            refuse("pgpass file mode is not 0600")
        ls = _listeners(self.port)
        if not ls:
            refuse("nothing is listening on loopback port " + self.port)
        if any(a != "0100007F" for a in ls):
            refuse("port %s is also bound to an address other than 127.0.0.1" % self.port)
        psql = shutil.which("psql")
        if not psql:
            refuse("psql not found on PATH")
        self.argv = [psql, "-X", "-w", "-q", "-h", self.host, "-p", self.port, "-U", self.role, "-d", self.database]
        self.env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PGPASSFILE": passfile, "PGSERVICEFILE": "/dev/null",
                    "PGCONNECT_TIMEOUT": "5", "PGAPPNAME": appname, "PGCLIENTENCODING": "UTF8", "PGTZ": "UTC",
                    "LC_ALL": "C.UTF-8"}
        self.appname = appname
        log = os.environ.get("PLB_ROLE_LOG")
        if log:
            with open(log, "a") as fh:
                fh.write("%s\t%s\t%s\n" % (self.database, self.role, appname))

    def verify_identity(self):
        name_check(self.database, self.live)
        try:
            rows = self.q(IDENTITY_SQL)
        except DbError as e:
            refuse("cannot connect to the prototype database (%s)" % e.message)
        identity_verdict(rows[0][0], self.database, self.role, self.port)
        return rows[0][0]

    def _error(self, stderr):
        if self.quiet_errors:
            with open(self.quiet_errors, "a") as fh:
                fh.write(stderr + "\n")
            m = re.search(r"(?:ERROR|FATAL):\s+([0-9A-Z]{5}):", stderr)
            return DbError(m.group(1) if m else "-----", "database error (text kept in the live folder, not shown)")
        m = re.search(r"(?:ERROR|FATAL):\s+([0-9A-Z]{5}):\s+(.*)", stderr)
        if m:
            return DbError(m.group(1), m.group(2).strip())
        lines = stderr.strip().splitlines() or ["psql failed"]
        return DbError("-----", lines[0].split("FATAL:")[-1].split("error:")[-1].strip())

    def q(self, sql, **variables):
        """Run SQL from stdin. Values go in as psql variables (:'name'), never by string building."""
        argv = self.argv + ["-v", "ON_ERROR_STOP=1", "--csv", "-t", "-v", "VERBOSITY=verbose"]
        for k, v in variables.items():
            argv += ["-v", "%s=%s" % (k, "" if v is None else v)]
        p = subprocess.run(argv + ["-f", "-"], input=sql, capture_output=True, text=True, env=self.env)
        if p.returncode != 0:
            raise self._error(p.stderr)
        return list(csv.reader(io.StringIO(p.stdout)))

    def one(self, sql, **variables):
        rows = self.q(sql, **variables)
        return rows[0][0] if rows else None

    def table(self, sql):
        """Header row and data rows of one query."""
        p = subprocess.run(self.argv + ["-v", "ON_ERROR_STOP=1", "--csv", "-v", "VERBOSITY=verbose", "-f", "-"],
                           input=sql, capture_output=True, text=True, env=self.env)
        if p.returncode != 0:
            raise self._error(p.stderr)
        rows = list(csv.reader(io.StringIO(p.stdout)))
        return rows[0], rows[1:]

    def run_file(self, path):
        p = subprocess.run(self.argv + ["-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-f", path],
                           capture_output=True, text=True, env=self.env)
        if p.returncode != 0:
            raise self._error(p.stderr)
        return p.stdout

    def versions(self):
        """Recorded, never compared."""
        return {"server_version": self.one("show server_version;"),
                "client": subprocess.run([self.argv[0], "--version"], capture_output=True, text=True).stdout.strip()}

    def session(self):
        return Session(self)


class Session:
    """One open connection (a psql child on pipes). If this process is killed, the
    child sees end of input and exits, and the server rolls back any open transaction."""

    def __init__(self, db):
        self.db = db
        self.p = subprocess.Popen(db.argv + ["-At", "-v", "VERBOSITY=verbose"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, env=db.env, bufsize=1)

    def call(self, sql, **variables):
        """Sends one statement; returns its output lines. Variables are set with \\set and used as :'name'."""
        for k, v in variables.items():
            self.p.stdin.write("\\set %s '%s'\n" % (k, str(v).replace("\\", "\\\\").replace("'", "''").replace("\n", " ")))
        self.p.stdin.write(sql.strip().rstrip(";") + ";\n\\echo %s\n" % MARK)
        self.p.stdin.flush()
        lines = []
        while True:
            line = self.p.stdout.readline()
            if line == "":
                raise DbError("-----", "the database connection closed")
            line = line.rstrip("\n")
            if line == MARK:
                break
            lines.append(line)
        for i, line in enumerate(lines):
            if re.match(r"(psql:.*)?(ERROR|FATAL):", line):
                raise self.db._error("\n".join(lines[i:]))
        return lines

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=10)
        except Exception:
            self.p.kill()


def connect(role_class, appname, live=False, quiet_errors=None):
    """The guard. Pre-connection checks, then the identity check, then the handle."""
    db = Db(role_class, appname, live=live, quiet_errors=quiet_errors)
    db.verify_identity()
    return db

#!/usr/bin/env python3
"""Demonstrates the connection guard. Read-only; changes nothing in any database.
Usage: guard_selftest.py     Exit 0 only if every case behaves as required."""
import contextlib
import glob
import io
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pem import db  # noqa: E402

RC = 0


def verdict(ok):
    global RC
    print("  -> PASS" if ok else "  -> FAIL")
    if not ok:
        RC = 1


def attempt(fn):
    """Runs fn. Returns (exit code or None, stderr text, return value)."""
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            return None, err.getvalue(), fn()
    except SystemExit as e:
        return e.code, err.getvalue().strip(), None


def code_lines(path):
    """Lines of a file with comment-only lines removed."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not re.match(r"\s*(#|--)", line):
                out.append((n, line.rstrip("\n")))
    return out


def main():
    host, port, kind = db.read_endpoint()
    addr = "socket" if kind == "socket" else host
    good = "%s|%s|%s|f|%s|%s" % (db.DB_NAME, db.RUNTIME_ROLE, db.RUNTIME_ROLE, addr, port)

    print("Case 1 - hostile inherited environment never reaches psql; the guard still reaches only the dedicated database")
    hostile = {"PGHOST": "db.example.invalid", "PGPORT": "6543", "PGDATABASE": "cyph_proto_math_vectors", "PGUSER": "postgres",
               "PGSERVICE": "prod", "DATABASE_URL": "postgresql://someone@db.example.invalid:5432/postgres",
               "SUPABASE_DB_URL": "postgresql://x@db.example.invalid/postgres", "PROVIDER_API_KEY": "hostile-key"}
    os.environ.update(hostile)
    d = db.connect("runtime")
    who = d.q("select current_database(), current_user;")[0]
    leaked = sorted(set(hostile) & set(d.env))
    print("connected to: %s as %s; hostile variables passed to psql: %s" % (who[0], who[1], leaked or "none"))
    verdict(who == [db.DB_NAME, db.RUNTIME_ROLE] and not leaked)
    for k in hostile:
        del os.environ[k]

    print("Case 2 - connect() takes no database, host or port argument; the names are constants of the guard")
    import inspect
    params = list(inspect.signature(db.connect).parameters)
    print("connect%s; database=%s forbidden=%s" % (tuple(params), db.DB_NAME, list(db.FORBIDDEN_DBS)))
    verdict(params == ["role_class", "appname"] and db.FORBIDDEN_DBS == ("cyph_proto_math_vectors", "cyph_proto_refdata"))

    print("Case 3 - the #1 and #4 databases as target: refused by name BEFORE any connection (process launch is replaced by a counter and must not be called)")
    for name in db.FORBIDDEN_DBS:
        calls = []
        real = subprocess.run
        subprocess.run = lambda *a, **k: calls.append(a) or real(*a, **k)
        try:
            code, err, _ = attempt(lambda: db.Db("runtime", database=name).verify_identity())
        finally:
            subprocess.run = real
        print("%s: exit %s; %s; processes launched: %d" % (name, code, err, len(calls)))
        verdict(code == 3 and ("refusing %s by name" % name) in err and not calls)

    print("Case 4 - identity comparison (pure function, fed identity strings)")
    tests = [("correct identity", good, None, ""),
             ("math database identity", "cyph_proto_math_vectors|" + good.split("|", 1)[1], 3, "refusing cyph_proto_math_vectors by name"),
             ("reference-data database identity", "cyph_proto_refdata|" + good.split("|", 1)[1], 3, "refusing cyph_proto_refdata by name"),
             ("other database", "postgres|" + good.split("|", 1)[1], 3, "unexpected server identity"),
             ("superuser session", good.replace("|f|", "|t|"), 3, "unexpected server identity"),
             ("owner role where runtime expected", good.replace(db.RUNTIME_ROLE, db.OWNER_ROLE), 3, "unexpected server identity"),
             ("non-local server address", "%s|%s|%s|f|10.0.0.5|%s" % (db.DB_NAME, db.RUNTIME_ROLE, db.RUNTIME_ROLE, port), 3, "unexpected server identity")]
    for label, ident, want_code, want_text in tests:
        code, err, _ = attempt(lambda: db.identity_verdict(ident, db.RUNTIME_ROLE, host, port, kind))
        print("%-36s %s" % (label + ":", err or "ACCEPTED"))
        verdict(code == want_code and want_text in err)

    print("Case 5 - endpoint file values that are not local are refused before connecting")
    saved = os.environ.get("EMAIL_CONFIG_DIR")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["EMAIL_CONFIG_DIR"] = tmp
        for h in ("db.example.invalid", "0.0.0.0", "192.168.1.10", "localhost", ""):
            with open(os.path.join(tmp, "email.endpoint"), "w") as fh:
                fh.write("host=%s\nport=5432\n" % h)
            code, err, _ = attempt(db.read_endpoint)
            print("host=%s: exit %s; %s" % (h or "(empty)", code, err))
            verdict(code == 3)
        with open(os.path.join(tmp, "email.endpoint"), "w") as fh:
            fh.write("host=127.0.0.1\nport=5432;drop\n")
        code, err, _ = attempt(db.read_endpoint)
        print("port=5432;drop: exit %s; %s" % (code, err))
        verdict(code == 3)
    os.environ["EMAIL_CONFIG_DIR"] = os.path.join(db.MODULE_ROOT, "config")
    code, err, _ = attempt(db.read_endpoint)
    print("config directory inside the module: exit %s; %s" % (code, err))
    verdict(code == 3 and "outside the module" in err)
    if saved is None:
        del os.environ["EMAIL_CONFIG_DIR"]
    else:
        os.environ["EMAIL_CONFIG_DIR"] = saved

    print("Case 6 - a different database on the same server cannot be logged in to with the normal passfile")
    code, err, _ = attempt(lambda: db.Db("runtime", database="postgres").verify_identity())
    print("exit %s; %s" % (code, re.sub(r"(?i)(password[^ ]* )\S+", r"\1***", err)))
    verdict(code == 3 and "cannot connect" in err)

    if kind == "tcp":
        print("Case 6b - loopback TCP endpoint: every listener on the port is a loopback address (read from /proc/net/tcp*)")
        ls = db._listeners(port)
        print("listeners on port %s: %s" % (port, ls))
        verdict(bool(ls) and all(a in db.LOOPBACK for a in ls))

    py = sorted(glob.glob(os.path.join(HERE, "*.py")) + glob.glob(os.path.join(HERE, "pem", "*.py"))
                + glob.glob(os.path.join(db.MODULE_ROOT, "control", "*.py")))
    sh = sorted(glob.glob(os.path.join(HERE, "*.sh")))
    sql = sorted(glob.glob(os.path.join(db.MODULE_ROOT, "sql", "*.sql")) + glob.glob(os.path.join(db.MODULE_ROOT, "sql", "control", "*.sql")))
    rel = lambda p: os.path.relpath(p, db.MODULE_ROOT)
    me = os.path.abspath(__file__)

    def scan(files, pattern, skip=()):
        hits = []
        for f in files:
            if f == me or rel(f) in skip:
                continue
            hits += ["%s:%d: %s" % (rel(f), n, line.strip()) for n, line in code_lines(f) if re.search(pattern, line)]
        return hits

    print("Case 7 - static scan: no .env loading and no gcloud command in this module's code (comments excluded)")
    hits = scan(py + sh + sql, r"(^|[^a-zA-Z_])gcloud |source .*\.env|\. .*\.env($| )|dotenv|load_env")
    print("\n".join(hits) or "none found")
    verdict(not hits)

    print("Case 8 - static scan: psql is launched only by scripts/pem/db.py (the guard) and scripts/setup_admin.sh (the documented bootstrap)")
    hits = scan(py + sh, r"psql|psycopg|pg8000|asyncpg|sqlalchemy", skip=("scripts/pem/db.py", "scripts/setup_admin.sh"))
    print("\n".join(hits) or "none found")
    verdict(not hits)

    print("Case 9 - static scan: sockets only in the transport and the simulator; no network client library is imported anywhere")
    hits = scan(py, r"^\s*(import|from)\s+socket", skip=("scripts/pem/transport.py", "scripts/provider_sim.py"))
    hits += scan(py, r"^\s*(import|from)\s+(http|urllib|smtplib|ssl|ftplib|requests|httpx|aiohttp|imaplib|poplib|telnetlib|xmlrpc)\b")
    hits += scan(py + sh, r"AF_INET|(^|[^a-zA-Z_])(curl|wget|nc|sendmail) |create_connection")
    print("\n".join(hits) or "none found")
    verdict(not hits)

    print("Case 10 - static scan: the only environment variables this code reads are PATH, EMAIL_CONFIG_DIR and XDG_RUNTIME_DIR (no provider key is consulted)")
    names = set()
    for f in py:
        if f == me:
            continue
        for _, line in code_lines(f):
            names |= set(re.findall(r"os\.environ(?:\.get)?[\[(]\s*[\"'](\w+)", line)) | set(re.findall(r"getenv\(\s*[\"'](\w+)", line))
    print("variables read: %s" % sorted(names))
    verdict(names <= {"PATH", "EMAIL_CONFIG_DIR", "XDG_RUNTIME_DIR"})

    print("Case 11 - static scan: no code waits on the wall clock (E-21); time in the suite is the simulated clock file")
    hits = scan(py + sh, r"time\.sleep|(^|[^a-zA-Z_])sleep |time\.time\(|datetime\.now|utcnow", skip=("scripts/campaign.py",))
    stamp = scan([os.path.join(HERE, "campaign.py")], r"time\.sleep|(^|[^a-zA-Z_])sleep |time\.time\(")
    print("\n".join(hits + stamp) or "none found (campaign.py reads the wall clock only to stamp environment.txt, which is not an outcome file)")
    verdict(not hits and not stamp)
    return RC


if __name__ == "__main__":
    sys.exit(main())

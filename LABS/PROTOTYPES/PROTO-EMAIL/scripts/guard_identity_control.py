#!/usr/bin/env python3
"""GUARD-IDENTITY-CONTROL - the math-module control, ported.

Proves the guard's server-identity comparison itself, not just a failed login:
the runtime role logs in SUCCESSFULLY, read-only, to a different existing
database (postgres) on the same local server, and the unmodified identity
check must then refuse with exit 3 and "unexpected server identity".

Narrow by construction: a control only; nothing else calls it; the wrong
database is a fixed constant on the same local endpoint and role; the sessions
are forced read-only; the temporary passfile (wildcard database field, 0600,
outside the module) is never printed and is removed on every exit path.

Usage: guard_identity_control.py OUT_DIR
Exit 0 only if login succeeded AND the identity check refused with exit 3."""
import contextlib
import hashlib
import io
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pem import db  # noqa: E402

WRONG_DB = "postgres"
RO = "-c default_transaction_read_only=on"


def attempt(fn):
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            return None, err.getvalue(), fn()
    except SystemExit as e:
        return e.code, err.getvalue().strip(), None


def main():
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    log, rc = [], 0
    say = log.append
    host, port, kind = db.read_endpoint()
    addr = "socket" if kind == "socket" else host
    normal = os.path.join(db.config_dir(), "email.pgpass")
    fd, tmp = tempfile.mkstemp(prefix=".identity-control.", dir=db.config_dir())
    try:
        with open(normal) as fh:
            lines = [re.sub(r"^(.*):cyph_proto_email:(cyph_pem_[a-z]+:[^:]*)$", r"\1:*:\2", l) for l in fh]
        with os.fdopen(fd, "w") as fh:
            fh.writelines(lines)
        os.chmod(tmp, 0o600)
        say("control: GUARD-IDENTITY-CONTROL")
        say("endpoint: %s %s port %s" % (kind, host, port))
        say("temporary passfile: mode %o, %d line(s), wildcard database lines: %d (contents not shown)"
            % (os.stat(tmp).st_mode & 0o777, len(lines), sum(":*:cyph_pem_" in l for l in lines)))

        say("\nStep A - baseline: with the NORMAL passfile the wrong database cannot even be logged in to")
        code, err, _ = attempt(lambda: db.Db("runtime", database=WRONG_DB).verify_identity())
        say(re.sub(r"(?i)(password[^ ]* )\S+", r"\1***", err))
        say("exit status: %s" % code)
        ok = code == 3 and "cannot connect" in err
        say("  -> as expected (connection failure, exit 3)" if ok else "  -> UNEXPECTED")
        rc |= not ok

        say("\nStep B - proof of SUCCESSFUL authentication to the wrong database (read-only session, temporary passfile)")
        wrong = db.Db("runtime", database=WRONG_DB, passfile=tmp, pgoptions=RO)
        try:
            row = wrong.q("select current_database(), session_user, coalesce(host(inet_server_addr()), 'socket') || ':' || current_setting('port'),"
                          " current_setting('transaction_read_only'),"
                          " (select datname || '/' || usename from pg_stat_activity where pid = pg_backend_pid());")[0]
            say("authenticated session: database=%s session_user=%s server=%s transaction_read_only=%s" % tuple(row[:4]))
            say("pg_stat_activity (own backend): %s" % row[4])
            ok = row[0] == WRONG_DB and row[1] == db.RUNTIME_ROLE and row[3] == "on"
        except db.DbError as e:
            say("login failed: %s" % e.message)
            ok = False
        say("  -> login SUCCEEDED on database '%s' as %s" % (WRONG_DB, db.RUNTIME_ROLE) if ok else "  -> login did NOT succeed; control not satisfied")
        rc |= not ok

        say("\nStep C - the unmodified identity check on that same successful connection")
        code, err, _ = attempt(wrong.verify_identity)
        say(err)
        say("exit status: %s" % code)
        ok = code == 3
        say("  -> assert exit code 3: %s" % ("PASS" if ok else "FAIL"))
        rc |= not ok
        want = "unexpected server identity: %s|%s|%s|f|%s|%s" % (WRONG_DB, db.RUNTIME_ROLE, db.RUNTIME_ROLE, addr, port)
        ok = want in err
        say("  -> the rejected identity was read from the server after login (database=%s): %s" % (WRONG_DB, "PASS" if ok else "FAIL"))
        rc |= not ok

        say("\nStep D - the normal guard is unchanged and still accepts only the prototype database")
        code, err, ident = attempt(lambda: db.connect("runtime").verify_identity())
        say("connect('runtime'): %s" % ("accepted, identity %s" % ident if code is None else "FAIL " + err))
        rc |= code is not None
        say("pem/db.py sha256: %s" % hashlib.sha256(open(os.path.join(HERE, "pem", "db.py"), "rb").read()).hexdigest())
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    say("temporary passfile removed: %s" % ("yes" if not os.path.exists(tmp) else "NO"))
    rc |= os.path.exists(tmp)
    say("GUARD-IDENTITY-CONTROL: PASS - successful login, then identity refusal with exit 3" if not rc else "GUARD-IDENTITY-CONTROL: NOT SATISFIED")
    text = "\n".join(log) + "\n"
    # Leak check: no credential may appear in the evidence. Read into variables, never printed.
    with open(normal) as fh:
        leak = any(l.rstrip("\n").rsplit(":", 1)[-1] and l.rstrip("\n").rsplit(":", 1)[-1] in text for l in fh)
    if leak:
        text, rc = "credential appeared in the control output; log discarded\n", 2
    else:
        text += "leak check: no credential present in this log\n"
    with open(os.path.join(out_dir, "guard_identity_control.log"), "w") as fh:
        fh.write(text)
    sys.stdout.write(text)
    return int(rc)


if __name__ == "__main__":
    sys.exit(main())

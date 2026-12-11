#!/usr/bin/env python3
"""CONTROLS 2, 3 and 4 - three planted defects must each make the suite fail on
NAMED cases, judged by what the simulator holds or was called with (E-15).

Usage: control_planted_defects.py OUT_DIR

  Control 2  duplicate checking removed from the ledger
             (sql/control/planted_no_duplicate_check.sql, applied to a freshly
             installed schema in the dedicated database)
  Control 3  a timeout treated as a clean failure and sent again
             (control/classify_planted_timeout_as_failure.py put in place of
             scripts/pem/classify.py in a TEMPORARY COPY of this module)

  Control 4  (rework RW-1) a status query that gets no usable answer read as
             "the provider never received it": one line of scripts/pem/worker.py
             changed in a TEMPORARY COPY of this module, exactly as the QA Lead
             planted it

The real files are never modified. Afterwards the schema is reinstalled clean
and checked. The normal suite is then run again by run_all.sh (campaign 2).
The FAIL lines this script prints are the controls doing their job.
"""
import contextlib
import difflib
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pem import db  # noqa: E402
import campaign  # noqa: E402
import reset_schema  # noqa: E402

ROOT = db.MODULE_ROOT
# The cases each defect must be caught on, and the provider-side column that must be wrong.
# Written down before the controls were first run. One correction since: T06.1 was first listed for
# control 3 and was removed, because scenario T06 has no automatic pass before that checkpoint, so the
# planted defect sends nothing there (it fails there on state, not on a provider count). The first
# attempt is kept in evidence/development_runs/.
NAMED = {
    "planted_no_duplicate_check": {
        "scenarios.csv A02.2": "sim_calls", "scenarios.csv A03.4": "sim_calls", "scenarios.csv R01.2": "sim_messages",
        "scenarios.csv T01.1": "sim_calls", "scenarios.csv T03.1": "sim_messages", "scenarios.csv T08": "sim_messages",
        "scenarios.csv K01.3": "sim_calls", "scenarios.csv E02": "sim_calls", "concurrency.csv C01": "exactly_one_provider_call"},
    "planted_timeout_as_failure": {
        "scenarios.csv T01.1": "sim_calls", "scenarios.csv T02.1": "sim_calls", "scenarios.csv T03.1": "sim_messages",
        "scenarios.csv T04.1": "sim_messages", "scenarios.csv T05.1": "sim_messages", "scenarios.csv T09": "sim_messages"},
    # Control 4 (RW-1): the QA Lead's planted line. Written down before its first run.
    "planted_status_no_answer_as_not_received": {
        "status_faults.csv Q01.3": "sim_calls", "status_faults.csv Q02.3": "sim_messages", "status_faults.csv Q03.3": "sim_messages",
        "status_faults.csv Q04.3": "sim_messages", "status_faults.csv Q05.3": "sim_calls", "status_faults.csv Q06.3": "sim_messages",
        "status_faults.csv Q07.3": "sim_messages"},
}


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def judge(name, ev, rc, say):
    fails = {}
    with open(os.path.join(ev, "expectations.log")) as fh:
        for line in fh:
            m = re.match(r"FAIL  (\S+ [^:]+): (.*)", line)
            if m:
                fails[m.group(1)] = m.group(2)
            if line.startswith("EXPECTATIONS:"):
                say(line.strip())
    ok = rc != 0
    say("suite exit status: %d (must not be 0)" % rc)
    say("named cases, each of which must fail on the provider-side count:")
    for case, col in NAMED[name].items():
        got = re.search(r"%s: got '([^']*)' want '([^']*)'" % col, fails.get(case, ""))
        say("  %-26s %s" % (case, "CAUGHT  %s: simulator shows %s, expected %s" % (col, got.group(1), got.group(2)) if got else "NOT CAUGHT on " + col))
        ok = ok and bool(got)
    others = sorted(set(fails) - set(NAMED[name]))
    say("other failing checks (%d), listed for the record: %s" % (len(others), "; ".join(others) or "none"))
    return ok


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out)
    log = open(os.path.join(out, "control_planted_defects.log"), "w")

    def say(text=""):
        log.write(text + "\n")
        log.flush()
        print(text, flush=True)

    real_classify = os.path.join(HERE, "pem", "classify.py")
    before = {p: sha(p) for p in (real_classify, os.path.join(HERE, "pem", "worker.py"), os.path.join(ROOT, "sql", "10_schema.sql"),
                                  os.path.join(ROOT, "sql", "20_functions.sql"))}
    results = {}

    say("=== CONTROL 2: duplicate checking removed (planted in the database) ===")
    planted_sql = os.path.join(ROOT, "sql", "control", "planted_no_duplicate_check.sql")
    with open(planted_sql) as fh:
        say("".join("    " + l for l in fh if not l.startswith("--") and l.strip()))
    ev = os.path.join(out, "planted_no_duplicate_check")
    with open(os.path.join(out, "planted_no_duplicate_check.out"), "w") as fh, contextlib.redirect_stdout(fh):
        rc = campaign.run(ev, extra_sql=planted_sql)
    results["CONTROL-PLANTED-NO-DUPLICATE-CHECK"] = judge("planted_no_duplicate_check", ev, rc, say)

    say("\n=== CONTROL 3: a timeout treated as a clean failure and sent again (planted in the sender) ===")
    planted_py = os.path.join(ROOT, "control", "classify_planted_timeout_as_failure.py")
    with open(real_classify) as a, open(planted_py) as b:
        code = lambda fh: [l for l in fh.read().split('"""', 2)[2].splitlines(True)]
        say("".join("    " + l for l in difflib.unified_diff(code(a), code(b), "scripts/pem/classify.py (real)", "planted", n=0)))
    tmp = tempfile.mkdtemp(prefix="pem-control3-")
    try:
        for d in ("scripts", "sql", "fixtures", "control"):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(planted_py, os.path.join(tmp, "scripts", "pem", "classify.py"))
        ev = os.path.join(out, "planted_timeout_as_failure")
        with open(os.path.join(out, "planted_timeout_as_failure.out"), "w") as fh:
            rc = subprocess.run([sys.executable, "-I", os.path.join(tmp, "scripts", "campaign.py"), ev], stdout=fh, stderr=subprocess.STDOUT).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    results["CONTROL-PLANTED-TIMEOUT-AS-FAILURE"] = judge("planted_timeout_as_failure", ev, rc, say)

    say("\n=== CONTROL 4 (RW-1): a status query with no usable answer read as 'never received' (the QA Lead's planted line) ===")
    real_worker = os.path.join(HERE, "pem", "worker.py")
    OLD_LINE = '            elif kind == "reply" and reply.get("found") is False:\n'
    NEW_LINE = '            elif not (kind == "reply" and reply.get("found") is True):\n'
    tmp = tempfile.mkdtemp(prefix="pem-control4-")
    try:
        for d in ("scripts", "sql", "fixtures", "control"):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=shutil.ignore_patterns("__pycache__"))
        with open(real_worker) as fh:
            text = fh.read()
        if text.count(OLD_LINE) != 1:
            say("cannot place the planted line")
            rc = 0
        else:
            with open(os.path.join(tmp, "scripts", "pem", "worker.py"), "w") as fh:
                fh.write(text.replace(OLD_LINE, NEW_LINE))
            say("    scripts/pem/worker.py, op_reconcile, status branch (in a temporary copy of the module):")
            say("    -" + OLD_LINE.rstrip("\n"))
            say("    +" + NEW_LINE.rstrip("\n"))
            say("")
        ev = os.path.join(out, "planted_status_no_answer_as_not_received")
        with open(os.path.join(out, "planted_status_no_answer_as_not_received.out"), "w") as fh:
            rc = subprocess.run([sys.executable, "-I", os.path.join(tmp, "scripts", "campaign.py"), ev], stdout=fh, stderr=subprocess.STDOUT).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    results["CONTROL-PLANTED-STATUS-NO-ANSWER-AS-NOT-RECEIVED"] = judge("planted_status_no_answer_as_not_received", ev, rc, say)

    say("\n=== The real implementation, restored and checked ===")
    owner = reset_schema.reset(out=say)
    n = owner.one("select count(*) from pg_constraint where conname in ('send_pair_key', 'send_idem_key', 'send_provider_message_key');")
    body = owner.one("select prosrc from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'email' and p.proname = '_find_send';")
    restored = n == "3" and "FROM email.send" in body and all(sha(p) == h for p, h in before.items())
    say("uniqueness constraints on the ledger: %s of 3; the duplicate lookup reads the ledger again: %s" % (n, "yes" if "FROM email.send" in body else "NO"))
    say("real files unchanged by the controls: %s" % ("yes" if all(sha(p) == h for p, h in before.items()) else "NO"))
    for p, h in before.items():
        say("  %s  %s" % (h, os.path.relpath(p, ROOT)))
    say("")
    for name, ok in results.items():
        say("%s: %s" % (name, "CAUGHT on every named case, by the provider-side count" if ok else "NOT SATISFIED"))
    say("REAL IMPLEMENTATION RESTORED: %s (the normal suite is run again as campaign 2)" % ("yes" if restored else "NO"))
    return 0 if all(results.values()) and restored else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""CONTROL 1 - a deliberately wrong expectation must be caught. Offline.

Usage: control_wrong_expectation.py OUT_DIR CAMPAIGN_DIR

Copies fixtures/expected to a temporary directory and changes ONE expected
value there: check T01.2 (accepted, answer lost, resolved by a same-key retry)
is made to expect that the simulator holds 2 messages instead of 1. The
checker must then fail on exactly that check. The real expected files are
never touched; afterwards they must pass against the same actual results.
"""
import hashlib
import io
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_expectations  # noqa: E402

EXPECTED = os.path.join(os.path.dirname(HERE), "fixtures", "expected")
OLD = "T01.2,retry=RESOLVED,ACCEPTED,SAME_KEY_RETRY,,1,2,2,0,1\n"
NEW = "T01.2,retry=RESOLVED,ACCEPTED,SAME_KEY_RETRY,,1,2,2,0,2\n"


def main():
    out_dir, camp = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    real = os.path.join(EXPECTED, "scenarios.csv")
    before = hashlib.sha256(open(real, "rb").read()).hexdigest()
    tmp = tempfile.mkdtemp(prefix="pem-control1-")
    lines = []
    try:
        for f in os.listdir(EXPECTED):
            shutil.copy(os.path.join(EXPECTED, f), tmp)
        text = open(os.path.join(tmp, "scenarios.csv"), encoding="utf-8").read()
        if text.count(OLD) != 1:
            lines.append("cannot place the wrong expectation")
            rc1, wrong = -1, ""
        else:
            open(os.path.join(tmp, "scenarios.csv"), "w", encoding="utf-8").write(text.replace(OLD, NEW))
            lines += ["changed line in the temporary copy:", "  < " + OLD.strip(), "  > " + NEW.strip(), "", "checker against the WRONG expectation:"]
            buf = io.StringIO()
            rc1 = check_expectations.check(tmp, os.path.join(camp, "actual"), out=buf)
            wrong = buf.getvalue()
            lines += [wrong.rstrip(), "exit status: %d" % rc1]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    fails = [l for l in wrong.splitlines() if l.startswith("FAIL")]
    hit = [l for l in fails if l.startswith("FAIL  scenarios.csv T01.2:") and "sim_messages: got '1' want '2'" in l]
    buf = io.StringIO()
    rc2 = check_expectations.check(EXPECTED, os.path.join(camp, "actual"), out=buf)
    after = hashlib.sha256(open(real, "rb").read()).hexdigest()
    lines += ["", "checker against the UNTOUCHED expectation (control removed):", buf.getvalue().strip().splitlines()[-1], "exit status: %d" % rc2,
              "real expected file unchanged: %s (%s)" % ("yes" if before == after else "NO", after)]
    ok = rc1 == 1 and len(fails) == 1 and len(hit) == 1 and rc2 == 0 and before == after
    lines.append("CONTROL-WRONG-EXPECTATION: CAUGHT (exit 1, exactly one failure, check T01.2 on the simulator's message count); normal suite passes with the control removed"
                 if ok else "CONTROL-WRONG-EXPECTATION: NOT SATISFIED (rc1=%s fails=%d hit=%d rc2=%s)" % (rc1, len(fails), len(hit), rc2))
    text = "\n".join(lines) + "\n"
    open(os.path.join(out_dir, "control_wrong_expectation.log"), "w").write(text)
    sys.stdout.write(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

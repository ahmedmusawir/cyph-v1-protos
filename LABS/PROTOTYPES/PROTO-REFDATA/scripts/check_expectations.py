#!/usr/bin/env python3
"""Compares a campaign's actual outcome files with the expected results. Offline.

Usage: check_expectations.py EXPECTED_DIR ACTUAL_DIR

Every CSV in EXPECTED_DIR must exist in ACTUAL_DIR. Rows are matched on the
first column. Each expected row is one check: every column named in the
expected file (except "note") must equal the actual value; "rate_dec" is
compared as an exact decimal. A missing row, an extra actual row or a missing
file is a failure. Exit 0 only if everything passes.
"""
import csv
import os
import sys
from decimal import Decimal, InvalidOperation


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return rows


def same(col, want, got):
    if col == "rate_dec" and want != "" and got != "":
        try:
            return Decimal(want) == Decimal(got)
        except InvalidOperation:
            return False
    return want == got


def main():
    exp_dir, act_dir = sys.argv[1], sys.argv[2]
    passed = failed = 0
    for name in sorted(f for f in os.listdir(exp_dir) if f.endswith(".csv")):
        exp = load(os.path.join(exp_dir, name))
        act_path = os.path.join(act_dir, name)
        if not os.path.exists(act_path):
            print("FAIL  %s: no actual file" % name)
            failed += len(exp) or 1
            continue
        act = load(act_path)
        key = list(exp[0].keys())[0]
        act_by = {r[key]: r for r in act}
        cols = [c for c in exp[0].keys() if c != "note"]
        for e in exp:
            a = act_by.get(e[key])
            diffs = ["no such row"] if a is None else [
                "%s: got %r want %r" % (c, a.get(c), e[c]) for c in cols if not same(c, e[c], a.get(c, "<absent>"))]
            if diffs:
                failed += 1
                print("FAIL  %s %s: %s" % (name, e[key], "; ".join(diffs)))
            else:
                passed += 1
        extra = sorted(set(act_by) - {e[key] for e in exp})
        if extra or len(act) != len(act_by):
            failed += 1
            print("FAIL  %s: actual rows not in the expected file or duplicated keys: %s" % (name, " ".join(extra)))
    print("EXPECTATIONS: %d passed, %d failed" % (passed, failed))
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()

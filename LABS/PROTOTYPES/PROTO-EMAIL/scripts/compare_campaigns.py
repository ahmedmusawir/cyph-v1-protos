#!/usr/bin/env python3
"""Compares the outcome files of two campaigns. Offline.

Usage: compare_campaigns.py CAMPAIGN_DIR_1 CAMPAIGN_DIR_2

The files in actual/ carry no wall-clock time, process id or database
sequence value: checkpoints with the simulator's counts, refusals, the state
matrix, delivery reports, the ledger and its history by report, and what the
simulator holds. Which of the two workers won each concurrency trial is in
the logs, not in the outcome files.
"""
import hashlib
import os
import sys


def main():
    a, b = sys.argv[1], sys.argv[2]
    env = lambda d, k: next((l.split("=", 1)[1].strip() for l in open(os.path.join(d, "environment.txt")) if l.startswith(k + "=")), "?")
    for i, d in enumerate((a, b), 1):
        print("campaign %d: %s (%s to %s)" % (i, d, env(d, "started_utc"), env(d, "finished_utc")))
    names = sorted(set(os.listdir(os.path.join(a, "actual"))) | set(os.listdir(os.path.join(b, "actual"))))
    same = True
    for n in names:
        h = []
        for d in (a, b):
            p = os.path.join(d, "actual", n)
            h.append(hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else "missing")
        rows = sum(1 for _ in open(os.path.join(a, "actual", n))) - 1 if h[0] != "missing" else 0
        print("%-24s rows=%-4d %s %s" % (n, rows, h[0], "SAME" if h[0] == h[1] else "DIFFERENT"))
        same = same and h[0] == h[1]
    print("CAMPAIGNS COMPARE: IDENTICAL (%d outcome files)" % len(names) if same else "CAMPAIGNS COMPARE: DIFFERENT")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())

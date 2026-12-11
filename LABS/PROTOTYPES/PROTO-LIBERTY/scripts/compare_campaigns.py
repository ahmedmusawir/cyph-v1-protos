#!/usr/bin/env python3
"""Two campaigns from an empty database must leave identical outcome files (L-23).
Compares every file under actual/ of both, byte for byte. Usage: compare_campaigns.py DIR1 DIR2"""
import filecmp
import os
import sys

a, b = (os.path.join(d, "actual") for d in sys.argv[1:3])


def files(root):
    return sorted(os.path.relpath(os.path.join(r, f), root) for r, _, fs in os.walk(root) for f in fs)


fa, fb = files(a), files(b)
diff = [f for f in fa if f not in fb or not filecmp.cmp(os.path.join(a, f), os.path.join(b, f), shallow=False)] + [f for f in fb if f not in fa]
for f in diff[:20]:
    print("DIFFERENT: " + f)
print("outcome files: %d and %d; identical: %d; different or missing: %d" % (len(fa), len(fb), len(fa) - len([f for f in diff if f in fa]), len(diff)))
print("CAMPAIGNS-COMPARED: %s" % ("IDENTICAL" if not diff and fa else "DIFFERENT"))
sys.exit(1 if diff or not fa else 0)

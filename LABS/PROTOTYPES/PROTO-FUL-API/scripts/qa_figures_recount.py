#!/usr/bin/env python3
"""Engineer's recount of figures stated in the QA Lead's verdict of 2026-12-07
(unit-basis corroboration and QF-1), from the held extracts in evidence/raw/.
Offline. Not part of run_offline.sh. Prints counts; asserts nothing."""
import csv
import os
from decimal import Decimal as D, ROUND_HALF_EVEN, ROUND_HALF_UP

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
Q5, Q6 = D("0.00001"), D("0.000001")
FLAG = "Multiplier Greater Than 175 Percent of Weighted Avg of AMPs"
n_rows = n_equal = y_rows = y_greater = 0
for month in ("03", "04", "05", "06", "07"):
    path = os.path.join(ROOT, "evidence", "raw", "ful_api_download_2026_%s.csv" % month)
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    midpoints = 0
    for r in rows:
        ful, wamp = D(r["ACA FUL"]), D(r["Weighted Average of AMPs"])
        if ful.quantize(Q5, ROUND_HALF_EVEN) != ful.quantize(Q5, ROUND_HALF_UP):
            midpoints += 1
        target = wamp * D("1.75")
        if r[FLAG] == "N":
            n_rows += 1
            n_equal += ful in (target, target.quantize(Q6, ROUND_HALF_UP), target.quantize(Q6, ROUND_HALF_EVEN))
        else:
            y_rows += 1
            y_greater += ful > target
    print("2026-%s rows=%d five-decimal midpoints where half-even != half-away=%d" % (month, len(rows), midpoints))
print("flag N rows=%d of which FUL == 1.75 x weighted average AMP at six decimals=%d" % (n_rows, n_equal))
print("flag Y rows=%d of which FUL > 1.75 x weighted average AMP=%d" % (y_rows, y_greater))

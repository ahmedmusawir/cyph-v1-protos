#!/usr/bin/env python3
"""Writes the synthetic fixtures. Inputs only: no totals, no filtering, no expectations.

Imports nothing from the generator. Every pharmacy, claim number, date and amount
here is invented. Amounts are built as whole cents and printed as text.
Run once:  python3 -I fixtures/make_fixtures.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HEADER = "claim_id,fill_date,recorded_paid,estimated_minimum\n"


def money(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


class Lcg:
    """Small fixed pseudo-random sequence, so the files are the same on every run."""

    def __init__(self, seed):
        self.x = seed

    def next(self, n):
        self.x = (self.x * 1103515245 + 12345) % 2147483648
        return (self.x >> 8) % n


def write(name, pharmacy, store, period, rows):
    d = os.path.join(HERE, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "claims.csv"), "w", encoding="utf-8", newline="") as fh:
        fh.write(HEADER)
        for cid, date, paid, est in rows:
            fh.write("%s,%s,%s,%s\n" % (cid, date, money(paid), "" if est is None else money(est)))
    with open(os.path.join(d, "report.json"), "w", encoding="utf-8") as fh:
        json.dump({"pharmacy_name": pharmacy, "store_label": store, "report_period": period,
                   "data_notice": "SYNTHETIC. Invented pharmacy, claims, dates and amounts."}, fh, indent=2)
        fh.write("\n")


def generated(prefix, kinds, seed, dates):
    """kinds: list of 'pos' | 'neg' | 'zero' | 'np'. File order is scrambled on purpose."""
    g = Lcg(seed)
    rows = []
    for i, kind in enumerate(kinds, start=1):
        paid = 500 + g.next(30000)
        delta = 1 + g.next(4000)
        if kind == "pos":
            est = paid + delta
        elif kind == "neg":
            est = max(1, paid - delta)
            if est >= paid:
                est = paid - 1
        elif kind == "zero":
            est = paid
        else:
            est = None
        rows.append(("%s-%04d" % (prefix, i), dates[g.next(len(dates))], paid, est))
    keyed = [(g.next(1000000), r) for r in rows]
    keyed.sort(key=lambda k: (k[0], k[1][0]))
    return [r for _, r in keyed]


JUNE = ["2026-06-%02d" % d for d in range(1, 31, 3)]
YEAR_END = ["2025-12-%02d" % d for d in (27, 28, 29, 30, 31)] + ["2026-01-%02d" % d for d in (1, 2, 3, 4, 5)]
DEMO = ("Example Community Pharmacy", "Store DEMO-01")

# 1. mixed: 5 positive, 3 negative, 2 zero, 2 not priced. Two date ties. File order scrambled.
write("mixed", DEMO[0], DEMO[1], "June 1-30, 2026", [
    ("MX-0007", "2026-06-12", 4000, 3624),
    ("MX-0002", "2026-06-04", 2450, 3000),
    ("MX-0011", "2026-06-23", 1999, None),
    ("MX-0005", "2026-06-09", 1275, 1275),
    ("MX-0001", "2026-06-04", 10000, 11215),
    ("MX-0009", "2026-06-18", 8840, 8115),
    ("MX-0003", "2026-06-05", 3160, 4010),
    ("MX-0012", "2026-06-30", 100, 99),
    ("MX-0004", "2026-06-05", 730, None),
    ("MX-0010", "2026-06-23", 6000, 6000),
    ("MX-0006", "2026-06-11", 15, 2015),
    ("MX-0008", "2026-06-12", 45000, 45001),
])

# 2. float_trap: amounts that go wrong in binary floating point (see evidence float demo).
write("float_trap", DEMO[0], DEMO[1], "June 1-30, 2026", [
    ("FT-0003", "2026-06-03", 850, 820),
    ("FT-0001", "2026-06-01", 10, 20),
    ("FT-0005", "2026-06-05", 57, None),
    ("FT-0002", "2026-06-02", 50, 70),
    ("FT-0004", "2026-06-04", 29, 29),
])

# 3. none_positive: nothing is positive, so the Positive filter is empty.
write("none_positive", DEMO[0], DEMO[1], "June 1-30, 2026", [
    ("NP-0004", "2026-06-20", 990, None),
    ("NP-0001", "2026-06-02", 5000, 4875),
    ("NP-0003", "2026-06-15", 2200, 2200),
    ("NP-0006", "2026-06-28", 1820, 1200),
    ("NP-0002", "2026-06-02", 760, 759),
    ("NP-0005", "2026-06-21", 4410, None),
])

# 4. no_claims: a file with no claims at all.
write("no_claims", DEMO[0], DEMO[1], "June 1-30, 2026", [])

# 5. stress: a very long pharmacy name and amounts of $100,000.00 and more, both signs.
write("stress",
      "Example Community Pharmacy and Compounding Center of the Greater Fictional River Valley "
      "at the Old Invented Mill Crossing Shopping Plaza (Synthetic Test Name, Not a Real Business)",
      "Store DEMO-LONG-NAME-02", "June 1-30, 2026", [
          ("ST-0004", "2026-06-10", 98765432, 0 + 0),
          ("ST-0001", "2026-06-01", 25000000, 35000000),
          ("ST-0007", "2026-06-22", 12345678, None),
          ("ST-0002", "2026-06-03", 35000000, 25000000),
          ("ST-0005", "2026-06-14", 50000000, 50000000),
          ("ST-0003", "2026-06-07", 1, 123456790),
          ("ST-0008", "2026-06-29", 1250, 1300),
          ("ST-0006", "2026-06-14", 100000001, 1),
      ])

# 6. pages3: 50 claims across a year end: three pages under All Claims (12 + 22 + 16).
write("pages3", DEMO[0], DEMO[1], "December 27, 2025 - January 5, 2026",
      generated("PG", ["pos"] * 21 + ["neg"] * 20 + ["zero"] * 4 + ["np"] * 5, 20261209, YEAR_END))

# 7. lastpage_full: 34 claims: fills page 2 exactly under All Claims (12 + 22).
#    12 positive, so the Positive filter fills page 1 exactly.
FULL = ["pos"] * 12 + ["neg"] * 20 + ["zero"] + ["np"]
write("lastpage_full", DEMO[0], DEMO[1], "June 1-30, 2026", generated("LF", FULL, 34034, JUNE))

# 8. lastpage_plus1: the same shape plus one more positive: 35 claims, one row on page 3;
#    13 positive, so the Positive filter puts one row on page 2.
write("lastpage_plus1", DEMO[0], DEMO[1], "June 1-30, 2026", generated("LP", FULL + ["pos"], 35035, JUNE))

#!/usr/bin/env python3
"""Verifies both rate forms for every loaded row of one release. Offline.

Usage: verify_rates.py SOURCE_FILE NDC_COL RATE_COL UNIT_COL DB_EXPORT_CSV

SOURCE_FILE is the file as presented. DB_EXPORT_CSV is the published rows as
exported from the database: line_no, ndc_raw, ndc11, rate_raw, rate_dec, unit.
The source file is re-read here with the standard csv module, independently of
the validator. For every row: the stored raw rate string must equal the source
string character for character; the stored decimal must equal Decimal(source
string) exactly; the stored raw NDC must equal the source; the stored ndc11 must
be the 11 ASCII digits of it; the unit must equal the source. Exit 1 on any
difference.
"""
import csv
import re
import sys
from decimal import Decimal


def main():
    src_path, c_ndc, c_rate, c_unit, db_path = sys.argv[1:6]
    with open(src_path, newline="", encoding="utf-8") as fh:
        src = {i: r for i, r in enumerate(csv.DictReader(fh), start=2)}   # line 1 is the header
    with open(db_path, newline="", encoding="utf-8") as fh:
        db = {int(r[0]): r for r in csv.reader(fh)}
    bad = {"missing_or_extra_rows": len(set(src) ^ set(db)), "raw_rate_string": 0, "exact_decimal": 0,
           "raw_ndc": 0, "ndc11": 0, "unit": 0}
    for line_no in sorted(set(src) & set(db)):
        s, (_, ndc_raw, ndc11, rate_raw, rate_dec, unit) = src[line_no], db[line_no]
        bad["raw_rate_string"] += rate_raw != s[c_rate]
        bad["exact_decimal"] += Decimal(rate_dec) != Decimal(s[c_rate])
        bad["raw_ndc"] += ndc_raw != s[c_ndc]
        bad["ndc11"] += not (re.match(r"^[0-9]{11}$", ndc11) and ndc11 == s[c_ndc].replace("-", ""))
        bad["unit"] += unit != s[c_unit]
    total = sum(bad.values())
    print("rows_in_file=%d rows_in_database=%d mismatches: %s -> %s" % (
        len(src), len(db), " ".join("%s=%d" % kv for kv in bad.items()), "VERIFIED" if total == 0 else "MISMATCH"))
    sys.exit(0 if total == 0 else 1)


if __name__ == "__main__":
    main()

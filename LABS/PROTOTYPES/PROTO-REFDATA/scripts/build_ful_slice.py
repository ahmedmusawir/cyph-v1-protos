#!/usr/bin/env python3
"""Cut the FUL fixture slice from the three parent extracts by a fixed rule.

Usage: build_ful_slice.py PARENT_DIR OUT_DIR

PARENT_DIR must hold ful_api_download_2026_04.csv, _05.csv and _06.csv exactly
as delivered in the private PROTO-FUL-API handoff (#3). Their SHA-256 values
are fixed below; any other bytes are refused. No network, no database.

SELECTION RULE (deterministic; "first" always means lowest NDC in plain
byte-wise ascending order of the published hyphenated string):

  R1  the NDC 00002-3227-30
  R2  the first 3 NDCs of each parent month that begin with "0"
  R3  disappearance: the first 2 NDCs in April and not in May;
      the first 2 NDCs in May and not in June
  R4  later first appearance: the first 2 NDCs in May and not in April;
      the first 2 NDCs in June and in neither April nor May
  R5  changed rate: the first 2 NDCs present in all three months whose three
      FUL values are pairwise different as decimals
  R6  equal rate, different published string: the first 3 NDCs present in May
      and June whose FUL is equal as a decimal and different as text
  R7  exact five-decimal midpoints: for each month, the first 3 NDCs whose FUL
      has exactly six decimals, a sixth decimal of 5 and an even fifth decimal
      (half-to-even and half-away-from-zero then give different five-decimal
      rates)
  R8  unit types: for each month and each MDR unit type present in that
      month, the first 2 NDCs with that unit

The selected set S is the union. Each slice file is the parent's header line
followed by every parent line of that month whose NDC is in S, in parent
order, bytes unchanged. An NDC selected because of one month is carried in
every month where the parent has it.

Also written: ful_slice_2026_05_TAMPERED.csv, the May slice with one rate
replaced by the invented value 9.999999. It is test input for "different bytes
under an existing identity" and is not CMS data.
"""
import csv
import hashlib
import io
import os
import sys
from decimal import Decimal

PARENTS = {
    "2026-04": ("ful_api_download_2026_04.csv", "b0f6711f54685a45ee9e4291ba51e099bf35d739308aeef40d2ebfb9579a41c4"),
    "2026-05": ("ful_api_download_2026_05.csv", "f2f510e932c0edb3a3f54a69e570d1e53730f19a0c0e792e34f656fc570a2b8d"),
    "2026-06": ("ful_api_download_2026_06.csv", "71e7836427d102a379fd8a75a1c6120f9e016d38e2ebac339d7cac05e6962424"),
}


def read_parent(path, want):
    raw = open(path, "rb").read()
    got = hashlib.sha256(raw).hexdigest()
    if got != want:
        sys.exit("REFUSED: %s sha256 %s is not the recorded parent %s" % (path, got, want))
    lines = raw.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    header = next(csv.reader(io.StringIO(lines[0].decode("utf-8"))))
    rows = {}
    for line in lines[1:]:
        fields = next(csv.reader(io.StringIO(line.decode("utf-8"))))
        rec = dict(zip(header, fields))
        rows[rec["NDC"]] = (line, rec)
    return lines[0], lines[1:], rows


def is_midpoint(s):
    if "." not in s:
        return False
    frac = s.split(".")[1]
    return len(frac) == 6 and frac[5] == "5" and frac[4] in "02468"


def main():
    parent_dir, out_dir = sys.argv[1], sys.argv[2]
    data = {}
    for period, (name, sha) in PARENTS.items():
        data[period] = read_parent(os.path.join(parent_dir, name), sha)
    A, B, C = (data[p][2] for p in ("2026-04", "2026-05", "2026-06"))
    ful = lambda rows, n: rows[n][1]["ACA FUL"]
    reasons = {}

    def pick(rule, ndcs):
        for n in ndcs:
            reasons.setdefault(n, []).append(rule)

    pick("R1", ["00002-3227-30"])
    for period, rows in (("2026-04", A), ("2026-05", B), ("2026-06", C)):
        pick("R2:" + period, [n for n in sorted(rows) if n.startswith("0")][:3])
    pick("R3:apr-not-may", sorted(set(A) - set(B))[:2])
    pick("R3:may-not-jun", sorted(set(B) - set(C))[:2])
    pick("R4:first-in-may", sorted(set(B) - set(A))[:2])
    pick("R4:first-in-jun", sorted(set(C) - set(A) - set(B))[:2])
    pick("R5", [n for n in sorted(set(A) & set(B) & set(C))
                if len({Decimal(ful(A, n)), Decimal(ful(B, n)), Decimal(ful(C, n))}) == 3][:2])
    pick("R6", [n for n in sorted(set(B) & set(C))
                if Decimal(ful(B, n)) == Decimal(ful(C, n)) and ful(B, n) != ful(C, n)][:3])
    for period, rows in (("2026-04", A), ("2026-05", B), ("2026-06", C)):
        pick("R7:" + period, [n for n in sorted(rows) if is_midpoint(ful(rows, n))][:3])
        for unit in sorted({rec["MDR Unit Type"] for _, rec in rows.values()}):
            pick("R8:%s:%s" % (period, unit), [n for n in sorted(rows) if rows[n][1]["MDR Unit Type"] == unit][:2])

    os.makedirs(out_dir, exist_ok=True)
    selected = set(reasons)
    summary = []
    for period, (name, sha) in PARENTS.items():
        header, lines, rows = data[period]
        keep = [line for line in lines if next(csv.reader(io.StringIO(line.decode("utf-8"))))[9] in selected]
        body = b"\n".join([header] + keep) + b"\n"
        out_name = "ful_slice_%s.csv" % period.replace("-", "_")
        with open(os.path.join(out_dir, out_name), "wb") as fh:
            fh.write(body)
        summary.append((period, name, sha, len(lines), out_name, len(keep), hashlib.sha256(body).hexdigest()))
    # Tampered May file for the "different bytes under an existing identity" test:
    # the May slice with the FUL of 00002-3227-30 replaced by the invented value 9.999999.
    may = open(os.path.join(out_dir, "ful_slice_2026_05.csv"), "rb").read()
    needle = b",0.495924,30.000,00002-3227-30,"
    if may.count(needle) != 1:
        sys.exit("REFUSED: cannot place the tamper in the May slice")
    tampered = may.replace(needle, b",9.999999,30.000,00002-3227-30,")
    with open(os.path.join(out_dir, "ful_slice_2026_05_TAMPERED.csv"), "wb") as fh:
        fh.write(tampered)
    print("tampered May sha256=%s" % hashlib.sha256(tampered).hexdigest())
    with open(os.path.join(out_dir, "SLICE_SELECTION.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["ndc", "rules", "in_2026_04", "ful_2026_04", "in_2026_05", "ful_2026_05", "in_2026_06", "ful_2026_06", "unit"])
        for n in sorted(selected):
            unit = next(r[n][1]["MDR Unit Type"] for r in (A, B, C) if n in r)
            w.writerow([n, " ".join(reasons[n])]
                       + [x for r in (A, B, C) for x in (("yes", ful(r, n)) if n in r else ("no", ""))] + [unit])
    with open(os.path.join(out_dir, "SLICE_MANIFEST.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["calc_period", "parent_file", "parent_sha256", "parent_rows", "slice_file", "slice_rows", "slice_sha256"])
        w.writerows(summary)
    for row in summary:
        print("%s parent_rows=%d slice_rows=%d slice_sha256=%s" % (row[0], row[3], row[5], row[6]))
    print("selected NDCs: %d" % len(selected))


if __name__ == "__main__":
    main()

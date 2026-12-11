#!/usr/bin/env python3
"""Runs the lookup cases through the pipeline command line (and so through the guard).

Usage: run_lookups.py CASES_CSV OUT_CSV

CASES_CSV needs the columns case_id, source, ndc, on_date, lag. Other columns
are ignored, so the expected-results file can be used as the case list. This
script opens no database connection itself: each case is one call of
scripts/pipeline.sh lookup.
"""
import csv
import io
import os
import subprocess
import sys

OUT_COLS = ["outcome", "message", "marker", "release_key", "calc_period", "publication_date", "effective_date",
            "retrieval_sha256", "ndc11", "ndc_raw", "rate_raw", "rate_dec", "unit"]


def main():
    cases_path, out_path = sys.argv[1], sys.argv[2]
    pipeline = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pipeline.sh")
    with open(cases_path, newline="", encoding="utf-8") as fh:
        cases = list(csv.DictReader(fh))
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["case_id", "source", "ndc", "on_date", "lag"] + OUT_COLS)
        for c in cases:
            p = subprocess.run(["bash", pipeline, "lookup", c["source"], c["ndc"], c["on_date"], c["lag"]],
                               capture_output=True, text=True)
            if p.returncode not in (0, 5):
                sys.exit("lookup command failed for %s: %s" % (c["case_id"], p.stderr))
            fields = next(csv.reader(io.StringIO(p.stdout)))
            fields += [""] * (len(OUT_COLS) - len(fields))
            w.writerow([c["case_id"], c["source"], c["ndc"], c["on_date"], c["lag"]] + fields)
    print("lookups run: %d" % len(cases))


if __name__ == "__main__":
    main()

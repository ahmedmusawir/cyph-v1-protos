#!/usr/bin/env python3
"""Cut the local FUL listing fixtures from the saved official listing table.

Usage: build_listing_fixtures.py PARENT_LISTING_JSON OUT_DIR

PARENT_LISTING_JSON is evidence/meta/ful_listing_table.json of the private
PROTO-FUL-API handoff (#3), fixed by SHA-256 below. Each fixture keeps the
parent's rows unchanged for March 2026 up to a cut-off month, in calendar
order, in the parent's own {"aaData": [...]} shape. No network, no database.
"""
import hashlib
import json
import os
import sys

PARENT_SHA256 = "ba23babcd441f83a016981f25e9c2740c054b173ea2259189a02fea8bf15b92c"
MONTHS = ["March", "April", "May", "June"]


def main():
    parent, out_dir = sys.argv[1], sys.argv[2]
    raw = open(parent, "rb").read()
    if hashlib.sha256(raw).hexdigest() != PARENT_SHA256:
        sys.exit("REFUSED: parent listing is not the recorded file")
    rows = {r["Month"]: r for r in json.loads(raw)["aaData"] if r["Year"] == "2026" and r["Month"] in MONTHS}
    os.makedirs(out_dir, exist_ok=True)
    for last in (2, 3, 4):
        name = "ful_listing_through_2026_%02d.json" % (last + 2)
        body = json.dumps({"aaData": [rows[m] for m in MONTHS[:last]]}, indent=1, sort_keys=True) + "\n"
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        print(name, hashlib.sha256(body.encode()).hexdigest(), [(rows[m]["Month"], rows[m]["Date"]) for m in MONTHS[:last]])


if __name__ == "__main__":
    main()

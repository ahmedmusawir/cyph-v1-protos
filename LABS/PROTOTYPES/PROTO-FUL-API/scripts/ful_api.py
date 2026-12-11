#!/usr/bin/env python3
"""Build a documented DKAN datastore GET query URL for the FUL dataset and
send it through the budgeted fetcher (ful_fetch.py).

Usage:
    ful_api.py SAVE_RELPATH NOTE [--download] [--cap N] [--file] key=value ...

Keys are written exactly as the query-string names in the official OpenAPI
document (https://data.medicaid.gov/api/1), for example:
    limit=25 offset=0 'conditions[0][property]=year' 'conditions[0][value]=2026'
"""
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ful_fetch  # noqa: E402

DATASET_ID = "ce4cf49b-a21b-5a53-bbc3-509414940847"
BASE = "https://data.medicaid.gov/api/1/datastore/query/%s/0" % DATASET_ID


def build_url(pairs, download=False):
    query = urllib.parse.urlencode(pairs, quote_via=urllib.parse.quote)
    return BASE + ("/download" if download else "") + ("?" + query if query else "")


def main(argv):
    save, note, rest = argv[0], argv[1], argv[2:]
    download = "--download" in rest
    as_file = "--file" in rest
    cap = 2 * 1024 * 1024
    pairs = []
    it = iter(rest)
    for tok in it:
        if tok in ("--download", "--file"):
            continue
        if tok == "--cap":
            cap = int(next(it))
            continue
        key, _, value = tok.partition("=")
        pairs.append((key, value))
    ful_fetch.fetch("GET", build_url(pairs, download), save, cap, as_file, note)
    b = ful_fetch.budget()
    print("BUDGET requests %(requests_used)d files %(files_used)d bytes %(bytes_used)d" % b)


if __name__ == "__main__":
    main(sys.argv[1:])

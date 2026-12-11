#!/usr/bin/env python3
"""Reads one SIMULATED "check for updates" response. No network, no database.

Usage: listing_check.py SOURCE HTTP_STATUS BODY_FILE

The body is a local fixture in the shape of the CMS listing table
({"aaData": [{"Type", "Month", "Year", "Date", ...}]}). Anything other than
HTTP 200 with a parseable listing is "not readable": the caller must report
"could not check for updates" and must not read it as "no new release".
Prints key=value lines: readable, reason, listing_sha256, periods, dates.
"""
import hashlib
import json
import re
import sys

TYPES = {"FUL": "Federal Upper Limit", "AAC": "SYNTHETIC AAC", "WAC": "SYNTHETIC WAC"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in TYPES or not re.match(r"^[0-9]{3}$", sys.argv[2]):
        sys.exit("usage: listing_check.py FUL|AAC|WAC HTTP_STATUS BODY_FILE")
    source, status, path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    raw = open(path, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    rows, reason = [], ""
    if status != 200:
        reason = "HTTP %d" % status
    else:
        try:
            for r in json.loads(raw.decode("utf-8"))["aaData"]:
                if r["Type"] != TYPES[source]:
                    continue
                if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", r["Date"]) or not re.match(r"^[0-9]{4}$", r["Year"]):
                    raise ValueError("bad date or year in listing row")
                rows.append(("%s-%02d" % (r["Year"], MONTHS.index(r["Month"]) + 1), r["Date"]))
            if len({p for p, _ in rows}) != len(rows):
                raise ValueError("a calc period is listed twice")
        except (ValueError, KeyError, TypeError) as exc:
            rows, reason = [], "listing not readable: %s" % exc
    rows.sort()
    print("readable=%s" % ("true" if not reason else "false"))
    print("reason=%s" % reason)
    print("listing_sha256=%s" % sha)
    print("periods=%s" % ",".join(p for p, _ in rows))
    print("dates=%s" % ",".join(d for _, d in rows))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Says which EXPECTED variable names the credentials file sets. Names from a fixed list only; never a value.
A name not on the list is counted, not printed."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livelib  # noqa: E402

KNOWN = list(livelib.CRED_KEYS) + ["LIBERTY_LOCATION_KEY", "LIBERTY_API_KEY", "LIBERTY_CUSTOMER"]
found, other = {}, 0
with open(os.path.realpath(livelib.CRED_PATH), encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key = line[7:].lstrip().partition("=")[0].strip() if line.startswith("export ") else line.partition("=")[0].strip()
        value = line.partition("=")[2].strip()
        if key in KNOWN:
            found[key] = bool(value.strip("'\""))
        else:
            other += 1
for k in KNOWN:
    print("%-22s %s" % (k, "set" if found.get(k) else "present but empty" if k in found else "absent"))
print("other names in the file: %d (not shown)" % other)

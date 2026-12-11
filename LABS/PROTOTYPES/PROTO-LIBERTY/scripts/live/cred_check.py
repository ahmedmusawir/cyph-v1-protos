#!/usr/bin/env python3
"""Checks the form of the credentials file without showing any value (Director's
instruction, 2026-12-09): all five names present (the key line may be named LIBERTY_CUSTOMER), no value empty, no quote
marks or stray spaces, the NPI ten digits, the base address https. Prints
yes/no lines only. Exit code 0 only if every line is yes."""
import os
import re
import stat
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livelib  # noqa: E402

path = os.path.realpath(livelib.CRED_PATH)
st = os.stat(path)
raw = {}
other = 0
with open(path, encoding="utf-8") as fh:
    for line in fh:
        line = line.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if key == "LIBERTY_CUSTOMER" and sep and "LIBERTY_CUSTOMER_KEY" not in raw:
            key = "LIBERTY_CUSTOMER_KEY"      # the Director accepted this name for the raw key, 2026-12-09
        if key in livelib.CRED_KEYS and sep:
            raw[key] = value
        else:
            other += 1
checks = [
    ("the file is owned by this user and readable by no one else", st.st_uid == os.getuid() and not stat.S_IMODE(st.st_mode) & 0o077),
    ("all five names are present, written exactly, with nothing before the name", all(k in raw for k in livelib.CRED_KEYS)),
    ("no other line is in the file", other == 0),
    ("no value is empty", all(raw.get(k, "") != "" for k in livelib.CRED_KEYS)),
    ("no value has a quote mark", not any(ch in v for v in raw.values() for ch in "'\"")),
    ("no value has a space, tab or other white space anywhere", not any(re.search(r"\s", v) for v in raw.values())),
    ("the NPI is exactly ten digits", re.fullmatch(r"[0-9]{10}", raw.get("LIBERTY_NPI", "")) is not None),
    ("the base address starts with https://", raw.get("LIBERTY_BASE_URL", "").startswith("https://")),
    ("the base address has no user information, query or fragment", not re.search(r"[@?#]", raw.get("LIBERTY_BASE_URL", ""))),
]
for label, ok in checks:
    print("%-72s %s" % (label, "yes" if ok else "NO"))
good = all(ok for _, ok in checks)
print("CREDENTIALS-FORM-CHECK: %s" % ("PASS" if good else "FAIL"))
sys.exit(0 if good else 1)

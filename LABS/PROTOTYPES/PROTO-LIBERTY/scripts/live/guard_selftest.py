#!/usr/bin/env python3
"""The live client's guard, tested without a socket. Every refusal must happen before a connection."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livelib  # noqa: E402

BASE = "https://liberty-dry-run.invalid/api"
OK = {"StartDate": "x", "EndDate": "x", "PageSize": "5", "Page": "1"}
CASES = [
    ("planned request", "GET", BASE + "/claims", OK, True),
    ("POST", "POST", BASE + "/claims", OK, False),
    ("DELETE", "DELETE", BASE + "/claims", OK, False),
    ("plain http", "GET", "http://liberty-dry-run.invalid/api/claims", OK, False),
    ("another host", "GET", "https://other.invalid/api/claims", OK, False),
    ("host as a prefix of another", "GET", "https://liberty-dry-run.invalid.example/api/claims", OK, False),
    ("another port", "GET", "https://liberty-dry-run.invalid:8443/api/claims", OK, False),
    ("user information in the url", "GET", "https://u:p@liberty-dry-run.invalid/api/claims", OK, False),
    ("the prescription path", "GET", BASE + "/prescription/1/0", OK, False),
    ("a path under claims", "GET", BASE + "/claims/1/0", OK, False),
    ("the patient path", "GET", BASE + "/patient", OK, False),
    ("an extra parameter", "GET", BASE + "/claims", dict(OK, Fields="a"), False),
    ("a missing parameter", "GET", BASE + "/claims", {k: v for k, v in OK.items() if k != "Page"}, False),
    ("page size 101", "GET", BASE + "/claims", dict(OK, PageSize="101"), False),
    ("page 0", "GET", BASE + "/claims", dict(OK, Page="0"), False),
    ("a query string in the url", "GET", BASE + "/claims?Page=1", OK, False),
]
bad = 0
for label, method, url, params, allowed in CASES:
    try:
        livelib.guard(method, url, BASE, params)
        got = True
    except livelib.Refused:
        got = False
    verdict = "PASS" if got == allowed else "FAIL"
    bad += verdict == "FAIL"
    print("%-32s %-8s -> %s" % (label, "allowed" if got else "refused", verdict))
print("LIVE-GUARD-SELFTEST: %s (%d cases)" % ("PASS" if not bad else "FAIL", len(CASES)))
sys.exit(1 if bad else 0)

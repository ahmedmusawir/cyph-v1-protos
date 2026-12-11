#!/usr/bin/env python3
"""Dry run of Part B on INVENTED pages. No socket, no credentials file, no live folder.

Usage: LIBERTY_DRYRUN_DIR=/some/empty/dir python3 dryrun.py pull|profile
The invented service answers like Frank's code expects: {"Claims": [...]},
Page counted from 1, inclusive window on DateSubmitted, ordered by time.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livelib  # noqa: E402
import live_pull  # noqa: E402

TODAY = datetime.date(2026, 12, 9)


def invented_rows():
    rows, t = [], datetime.datetime(2026, 11, 30, 8, 0, 0)
    for i in range(237):
        t += datetime.timedelta(minutes=41, seconds=7)
        rows.append({"ScriptNumber": 9000000 + i // 2, "RefillNumber": i % 2, "Coverage": "INVENTED-" + ("P" if i % 9 else "S"),
                     "DateSubmitted": t.strftime("%Y-%m-%dT%H:%M:%S"), "RepliedTotal": round(3.17 * (i % 23) - 5, 2),
                     "BIN": "099999", "PCN": "INV", "AuthNumber": None if i % 5 == 0 else "INV%09d" % i,
                     "NDC": "00000-9999-%02d" % (i % 7), "Quantity": 30 if i % 4 else 2.5,
                     "Patient": {"Id": 880000 + i, "Name": {"FirstName": "Invented", "LastName": "Person%d" % i}}})
    return rows


def fake(params):
    start, end = live_pull.instant(params["StartDate"]), live_pull.instant(params["EndDate"])
    rows = [r for r in invented_rows() if start <= live_pull.instant(r["DateSubmitted"]) <= end]
    size, page = int(params["PageSize"]), int(params["Page"])
    body = json.dumps({"Claims": rows[(page - 1) * size: page * size]}).encode()
    return 200, [("Content-Type", "application/json"), ("X-RateLimit-Remaining", "57"), ("Set-Cookie", "invented=1")], body


if __name__ == "__main__":
    if not livelib.dry_run_dir():
        sys.exit("set LIBERTY_DRYRUN_DIR to an empty directory")
    if sys.argv[1:] == ["pull"]:
        livelib.safe_main(lambda: live_pull.main(fake=fake, today=TODAY))
    sys.exit("usage: dryrun.py pull")

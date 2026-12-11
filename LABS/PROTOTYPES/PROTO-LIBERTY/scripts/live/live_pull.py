#!/usr/bin/env python3
"""Part B: the planned requests of REQUEST_PLAN.md section 2, and nothing else.

Prints one line per request (step, status, size, row count, duration). Raw
responses go to the live folder. A step already done is not repeated.
Run through scripts/live/gate.sh so the output passes the leak check first.
"""
import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livelib  # noqa: E402

MAIN_PAGE_SIZE = 100
MAIN_MAX_PAGES = 28
ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?\d*(Z|[+-]\d{2}:?\d{2})?$")


def week_before(today):
    """The last full Monday-to-Sunday week before 'today' (UTC), in Frank's format."""
    monday = today - datetime.timedelta(days=today.weekday() + 7)
    sunday = monday + datetime.timedelta(days=6)
    return monday, sunday


def fmt(day, end):
    return day.strftime("%Y-%m-%dT") + ("23:59:59.999Z" if end else "00:00:00.000Z")


def instant(text):
    """A row's time as a UTC datetime, or None. A value with no zone is taken as written."""
    m = ISO.match(text) if isinstance(text, str) else None
    if not m:
        return None
    y, mo, d, h, mi, s, frac, zone = m.groups()
    t = datetime.datetime(int(y), int(mo), int(d), int(h), int(mi), int(s), int((frac or "0").ljust(6, "0")))
    if zone and zone != "Z":
        sign = 1 if zone[0] == "+" else -1
        t -= sign * datetime.timedelta(hours=int(zone[1:3]), minutes=int(zone[-2:]))
    return t


def main(fake=None, today=None):
    client = livelib.Client(fake)
    state_path = os.path.join(client.dir, "state.json")
    state = json.load(open(state_path)) if os.path.exists(state_path) else {"done": {}}
    # A step that got no answer at all (network failure, status 0) is not "done": it may be run again.
    state["done"] = {k: v for k, v in state["done"].items() if v["status"]}

    def save():
        with open(os.open(state_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as fh:
            json.dump(state, fh)

    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    if "week" not in state:
        monday, sunday = week_before(today)
        state["week"] = [fmt(monday, False), fmt(sunday, True)]
        old = (monday.replace(day=1).replace(year=monday.year - 2))
        nxt = (old.replace(day=28) + datetime.timedelta(days=4)).replace(day=1) - datetime.timedelta(days=1)
        state["old_month"] = [fmt(old, False), fmt(nxt, True)]
        save()
    start, end = state["week"]

    def step(name, params):
        """Runs one request unless this step is already recorded. Returns rows or None."""
        if name in state["done"]:
            print("step %s already done (request %s); not repeated" % (name, state["done"][name]["seq"]))
            return None
        seq, status, parsed = client.get(name.split(".")[0], params)
        rows = livelib.rows_of(parsed)
        state["done"][name] = {"seq": seq, "status": status, "rows": -1 if rows is None else len(rows)}
        save()
        if status != 200:
            raise livelib.Refused("step %s returned status %s: stopped, no retry" % (name, status or "none"))
        return rows

    week = {"StartDate": start, "EndDate": end}
    first = step("S1", dict(week, PageSize=5, Page=1))
    step("S2", dict(week, PageSize=5, Page=1))
    step("S3", dict(week, PageSize=5, Page=2))
    # S4: the week at Frank's page size, until a page shorter than the page size.
    page = 1
    while page <= MAIN_MAX_PAGES and not state.get("main_complete"):
        name = "S4.%d" % page
        if name in state["done"]:
            n = state["done"][name]["rows"]
        else:
            rows = step(name, dict(week, PageSize=MAIN_PAGE_SIZE, Page=page))
            n = -1 if rows is None else len(rows)
        if n < MAIN_PAGE_SIZE:
            state["main_complete"], state["main_last_page"], state["main_last_rows"] = True, page, n
            save()
            break
        page += 1
    if not state.get("main_complete"):
        state["main_last_page"] = MAIN_MAX_PAGES
        print("S4 used all %d requests without reaching a short page: the week is partly read" % MAIN_MAX_PAGES)
        save()
    # S5: one page past the end, unless S4 already ended on an empty page.
    if state.get("main_complete") and state.get("main_last_rows", 0) > 0:
        step("S5", dict(week, PageSize=MAIN_PAGE_SIZE, Page=state["main_last_page"] + 1))
    else:
        print("S5 skipped: %s" % ("S4 ended on an empty page" if state.get("main_complete") else "the end of the week was not reached"))
    # S6/S7: are the window ends inclusive? Uses the exact time of one row already received.
    if "probe" not in state:
        state["probe"] = None
        raw = [r for meta, parsed, _ in livelib.read_raw() if meta["step"] == "S1" for r in (livelib.rows_of(parsed) or [])]
        mon = instant(start.replace(".000Z", "Z"))
        sun = instant(end.replace(".999Z", "Z"))
        for row in raw[2:3] + raw:
            if not isinstance(row, dict):
                continue
            names = sorted((k for k, v in row.items() if instant(v) and mon <= instant(v) <= sun),
                           key=lambda k: (0 if "date" in k.lower() else 1, k))
            if names:
                t = instant(row[names[0]])
                state["probe"] = {"field": names[0], "t": t.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (t.microsecond // 1000),
                                  "row_print": hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()}
                break
        save()
    probe = state["probe"]
    if probe:
        rows = step("S6", {"StartDate": probe["t"], "EndDate": probe["t"], "PageSize": 5, "Page": 1})
        got = state["done"]["S6"]["rows"]
        if got == 0:
            t = instant(probe["t"])
            later = (t + datetime.timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%S.") + probe["t"][-4:]
            earlier = (t - datetime.timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%S.") + probe["t"][-4:]
            step("S7.1", {"StartDate": probe["t"], "EndDate": later, "PageSize": 5, "Page": 1})
            step("S7.2", {"StartDate": earlier, "EndDate": probe["t"], "PageSize": 5, "Page": 1})
        else:
            print("S7 skipped: S6 returned at least one row")
    else:
        print("S6 and S7 skipped: no row carries a time inside the week that the script can use")
    # S8: one single-row probe of an old month.
    old_start, old_end = state["old_month"]
    step("S8", {"StartDate": old_start, "EndDate": old_end, "PageSize": 1, "Page": 1})
    print("requests used: %d of %d" % (client.count(), livelib.MAX_REQUESTS))
    return 0


if __name__ == "__main__":
    livelib.safe_main(main)

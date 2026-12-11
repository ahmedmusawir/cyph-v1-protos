"""The importer. It pulls one store's claims page by page from the feed and hands
each page to the database, which decides everything about storage.

  - The store is never passed. A run is opened with the store's key-and-NPI
    pair and every later call names the run (Addendum 01, Q4).
  - Only the seven named fields go any further than this file. Any other field
    is dropped here: its value is never stored, logged or passed on; only its
    name (if plain) and a count are (L-18, Addendum 01 Q2).
  - No copy of a page is kept (Addendum 01, Q6).
  - One page is one database transaction (L-12). Progress is recorded after it.
  - The last page is the first page with fewer rows than the page size
    (an ASSUMPTION about the feed, taken from Frank's code).
  - A row the database cannot store never stops a page: the database rejects
    that row alone (rework RW-2). If the database itself refuses a call, the
    run is closed as incomplete where that is still possible and run() returns
    the status "database_error" with the error class. No error text, which
    could hold a row value, is returned or printed.
"""
import csv
import json
import os
import re
import signal

from . import db, feed_client

NAMED_FIELDS = ("claim_id", "fill_date", "drug_code", "quantity", "paid", "last_changed", "location_npi")
PLAIN_NAME = re.compile(r"[A-Za-z0-9_]{1,64}")
FAULTS = ("kill_mid_page", "kill_after_store",      # test hooks: the importer kills itself as a process (L-10 b, c)
          "db_error")                               # test hook: the importer sends a page number the database refuses


def load_pair(label):
    """The store's own key-and-NPI pair, held on our side."""
    with open(os.path.join(db.MODULE_ROOT, "fixtures", "stores.csv"), encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["label"].endswith("(store %s)" % label):
                return {"customer_key": row["customer_key"], "npi": row["npi"]}
    raise SystemExit("no such store label: %s" % label)


def load_account():
    with open(os.path.join(db.MODULE_ROOT, "fixtures", "feed_account.json"), encoding="utf-8") as fh:
        return json.load(fh)


def at_the_door(body, adapter=None):
    """Raw page bytes -> (rows of named fields only, {unknown field name: count}). Raises FeedError if not a whole page."""
    try:
        page = json.loads(body.decode("utf-8"), parse_float=str, parse_int=str)   # numbers stay as written
    except ValueError:
        raise feed_client.FeedError("a page arrived cut short")
    rows = page.get("Claims") if isinstance(page, dict) else None
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        raise feed_client.FeedError("a page arrived cut short")
    kept, unknown = [], {}
    for row in rows:
        if adapter:
            row = adapter(row)
        kept.append({k: row[k] for k in NAMED_FIELDS if isinstance(row.get(k), str)})
        for name in row:
            if name not in NAMED_FIELDS:
                name = name if PLAIN_NAME.fullmatch(name) else "unnamed field"
                unknown[name] = unknown.get(name, 0) + 1
    return kept, unknown


def kill_self():
    os.kill(os.getpid(), signal.SIGKILL)


def run(pair, account, feed_url, start, end, page_size, resume=False, fault=None, live=False, adapter=None,
        quiet_errors=None, say=print):
    """One import run. Returns a small summary. No row value is ever printed."""
    feed_client.validate_address(feed_url)                # before any connection of any kind
    fault_kind, fault_page = (fault.split("@")[0], int(fault.split("@")[1])) if fault else (None, None)
    if fault_kind and fault_kind not in FAULTS:
        raise SystemExit("unknown fault: %s" % fault)
    s = db.connect("importer", "plb-importer", live=live, quiet_errors=quiet_errors).session()
    seen = {"run_id": None}
    try:
        return pages(s, seen, pair, account, feed_url, start, end, page_size, resume, fault_kind, fault_page, adapter, say)
    except db.DbError as e:
        # Only the class of the error (and our own PLBnn code) is reported: the message text may quote a row value.
        code = e.sqlstate + (" " + e.message.split()[0] if e.sqlstate == "P0001" and e.message.startswith("PLB") else "")
        closed = "the run was left open; the next run for this store will mark it incomplete"
        if seen["run_id"] is not None:
            try:
                s.call("ROLLBACK")                        # ends an open page, if there is one
                s.call("select plb.close_run(:run, false, 'a database error stopped the run')", run=seen["run_id"])
                closed = "run closed as incomplete"
            except db.DbError:
                pass
        say("DATABASE ERROR %s; %s" % (code, closed))
        return {"run_id": seen["run_id"], "status": "database_error"}
    finally:
        s.close()


def pages(s, seen, pair, account, feed_url, start, end, page_size, resume, fault_kind, fault_page, adapter, say):
    opened = json.loads(s.call("select plb.open_run(:'k', :'n', :'s'::date, :'e'::date, :'r'::boolean)",
                               k=pair["customer_key"], n=pair["npi"], s=start, e=end, r="true" if resume else "false")[0])
    run_id, page = opened["run_id"], opened["start_page"]
    seen["run_id"] = run_id
    say("run %s opened, starting at page %s" % (run_id, page))
    status = None
    while status is None:
        try:
            rows, unknown = at_the_door(feed_client.get_page(feed_url, account, pair, start, end, page_size, page), adapter)
        except feed_client.FeedError as e:
            status = json.loads(s.call("select plb.close_run(:run, false, :'why')", run=run_id, why=str(e))[0])["status"]
            say("page %s: %s; run closed as %s" % (page, e, status))
            break
        s.call("BEGIN")
        send_as = page + 5 if fault_kind == "db_error" and fault_page == page else page   # the test hook: a page number out of order
        result = json.loads(s.call("select plb.store_page(:run, :page, :'rows'::json, :'unknown'::jsonb)", run=run_id, page=send_as,
                                   rows=json.dumps(rows), unknown=json.dumps(unknown))[0])
        if fault_kind == "kill_mid_page" and fault_page == page:
            kill_self()                                   # the page is in the database but not committed
        s.call("COMMIT")
        if result["status"] == "refused_location":
            status = "refused_location"
            say("page %s: %s rows received, page refused for location; run stopped" % (page, len(rows)))
            break
        say("page %s: %s rows received, %s inserted, %s updated, %s unchanged, %s rejected" % (
            page, len(rows), result["inserted"], result["updated"], result["unchanged"], result["rejected"]))
        if fault_kind == "kill_after_store" and fault_page == page:
            kill_self()                                   # stored and committed; progress not yet recorded
        s.call("select plb.record_progress(:run, :page)", run=run_id, page=page)
        if len(rows) < page_size:
            status = json.loads(s.call("select plb.close_run(:run, true, 'reached the last page')", run=run_id)[0])["status"]
            say("page %s was the last page; run closed as %s" % (page, status))
        page += 1
    return {"run_id": run_id, "status": status}

#!/usr/bin/env python3
"""Part C: the saved real pages through our importer, locally. NUMBERS ONLY.

No Liberty call is made. A replay feed on 127.0.0.1 serves the pages saved by
Part B (step S4) from the live folder. An adapter maps Liberty's field names to
the importer's (scripts/live/adapter_map.json); every other field reaches the
importer's door and is dropped there, its name counted. The target is the
second database, cyph_proto_liberty_live, under the same guard.

What the adapter has to supply because /claims is not known to carry it:
  last_changed  the time the page was pulled (so a second import is "unchanged")
  location_npi  the store's own NPI (so the location check is NOT exercised here)

Prints counts only. Run through scripts/live/part_c.sh.
"""
import collections
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import livelib  # noqa: E402
from plb import db, importer  # noqa: E402
import reset_schema  # noqa: E402

G = livelib.group


def main():
    with open(os.path.join(HERE, "adapter_map.json"), encoding="utf-8") as fh:
        amap = json.load(fh)
    creds = livelib.load_credentials()
    live = livelib.live_dir()
    errlog = os.path.join(live, "log", "part_c_database_errors.log")
    pages = [(m, livelib.rows_of(p) or []) for m, p, _ in livelib.read_raw() if m["step"] == "S4" and m["status"] == 200]
    if not pages:
        print("PART C: BLOCKED. Part B saved no page of the week (step S4), so there is nothing to import.")
        return 2
    state = json.load(open(os.path.join(live, "state.json")))
    pulled = pages[0][0]["time_utc"]
    parts = amap["claim_id_parts"]

    def adapter(row):
        out = {k: v for k, v in row.items() if k not in parts and k not in (amap["fill_date"], amap["paid"], amap["drug_code"], amap["quantity"])}
        if row.get(parts[0]) is not None:
            out["claim_id"] = "%s-%s" % (row[parts[0]], row.get(parts[1]) if row.get(parts[1]) is not None else "0")
        for ours, theirs in (("paid", amap["paid"]), ("drug_code", amap["drug_code"]), ("quantity", amap["quantity"])):
            if isinstance(row.get(theirs), str):
                out[ours] = row[theirs]
        if isinstance(row.get(amap["fill_date"]), str):
            out["fill_date"] = row[amap["fill_date"]][:10]
        out["last_changed"], out["location_npi"] = pulled, creds["LIBERTY_NPI"]
        return out

    class Replay(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def log_message(self, *a):
            pass

        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            n = int(q.get("Page", ["1"])[0])
            body = json.dumps({"Claims": pages[n - 1][1] if n <= len(pages) else []}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Replay)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    feed = "http://127.0.0.1:%d" % server.server_address[1]

    # Setup: empty live database, schema, and the one real store (its pair goes in over stdin, never a command line).
    owner = reset_schema.reset(live=True, out=lambda t: None)
    s = owner.session()
    s.call("insert into plb.store values (1, 'the one live store', :'k', :'n', 'cyph_plb_reader_a')", k=creds["LIBERTY_CUSTOMER_KEY"], n=creds["LIBERTY_NPI"])
    s.close()
    pair = {"customer_key": creds["LIBERTY_CUSTOMER_KEY"], "npi": creds["LIBERTY_NPI"]}
    start, end = state["week"][0][:10], state["week"][1][:10]
    size = max(len(rows) for _, rows in pages)
    print("## Part C: the saved pages through the importer (numbers only)")
    print("pages replayed: %d; rows in them: %s; page size used: %d" % (len(pages), G(sum(len(r) for _, r in pages)), size))
    print("the week was read to its end in Part B: %s" % ("yes" if state.get("main_complete") else "NO, the week is partly read"))
    reader = None
    for attempt in ("first import", "second import of the same pages"):
        out = importer.run(pair, {"username": "replay", "password": "replay"}, feed, start, end, size, live=True, adapter=adapter,
                           quiet_errors=errlog, say=lambda t: None)
        reader = db.connect("reader_a", "plb-live-numbers", live=True, quiet_errors=errlog)
        r = reader.q("select status, pages_stored, received, inserted, updated, unchanged, rejected, stale, "
                     "received = inserted + updated + unchanged + rejected from plb.import_run where run_id = %d;" % int(out["run_id"]))[0]
        print("%s: status %s, pages stored %s, received %s, inserted %s, updated %s, unchanged %s, rejected %s; "
              "received = inserted + updated + unchanged + rejected: %s" % (attempt, r[0], r[1], G(r[2]), G(r[3]), G(r[4]), G(r[5]), G(r[6]),
                                                                           "holds" if r[8] == "t" else "DOES NOT HOLD"))
        for reason, n in reader.q("select reason, count(*) from plb.rejected_row where run_id = %d group by reason order by 2 desc, 1;" % int(out["run_id"])):
            print("  rejected, by reason: %s: %s" % (reason, G(n)))
    print("claims stored: %s; history entries: %s" % (G(reader.one("select count(*) from plb.claim;")), G(reader.one("select count(*) from plb.claim_history;"))))
    print("second import changed nothing: %s" % ("yes" if reader.one(
        "select inserted + updated = 0 from plb.import_run order by run_id desc limit 1;") == "t" else "NO"))
    names = reader.q("select key, value from plb.import_run, jsonb_each_text(unknown_fields) where run_id = 1 order by key collate \"C\";")
    print("unknown field names dropped at the door: %d" % len(names))
    for k, v in names:
        print("  dropped field %s: on %s rows" % (k, G(v)))
    # L-1 and L-2 against real data: is store plus claim identifier unique in the week?
    rows = [r for _, page in pages for r in page if isinstance(r, dict)]
    keys = collections.Counter((str(r.get(parts[0])), str(r.get(parts[1]))) for r in rows)
    scripts = collections.defaultdict(set)
    for (sn, rn) in keys:
        scripts[sn].add(rn)
    print("identifier check on the raw rows (%s + %s): rows %s, distinct identifiers %s, identifiers on more than one row %s, most rows for one identifier %d" % (
        parts[0], parts[1], G(len(rows)), G(len(keys)), G(sum(1 for n in keys.values() if n > 1)), max(keys.values(), default=0)))
    print("prescription numbers with more than one refill number in the week: %s (the refill part separates them: %s)" % (
        G(sum(1 for v in scripts.values() if len(v) > 1)), "yes" if all(n == 1 for n in keys.values()) else "no, some identifiers still repeat"))
    print("location check: NOT exercised (the adapter supplies the store's own NPI)")
    server.shutdown()
    return 0


if __name__ == "__main__":
    livelib.safe_main(main)

#!/usr/bin/env python3
"""The simulated feed. INVENTED data only. It listens on the literal address
127.0.0.1 and nowhere else. Every rule below is OUR ASSUMPTION about Liberty,
shaped on Frank's code (see FEED_ASSUMPTIONS.md); none was observed live.

  GET /claims?StartDate=&EndDate=&PageSize=&Page=   -> {"Claims": [ ... ]}
    sign-in     Basic (one shared account) plus Customer = base64("NPI:key")
    window      fill_date from StartDate's day to EndDate's day, both included
    order       fill_date, then claim_id
    paging      Page counts from 1; a page past the end is an empty list
  A value in a fixture may hold the marker <NUL>; it is sent as a NUL character.
  POST /_control   test instructions (which dataset to serve, one-shot faults).
                   Not part of the assumed Liberty service.
Usage: feed_sim.py FIXTURE_DIR PORT_FILE [LOG_FILE]
"""
import base64
import csv
import json
import os
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FIX = sys.argv[1]
ABSENT = "<absent>"
NUL = "<NUL>"
FIELDS = ("claim_id", "fill_date", "drug_code", "quantity", "paid", "last_changed", "location_npi")
NUMERIC = ("quantity", "paid")
LOCK = threading.Lock()
STATE = {"dataset": None, "faults": []}
with open(os.path.join(FIX, "stores.csv"), encoding="utf-8", newline="") as fh:
    PAIRS = {base64.b64encode(("%s:%s" % (r["npi"], r["customer_key"])).encode()).decode(): r["label"][-2] for r in csv.DictReader(fh)}
with open(os.path.join(FIX, "feed_account.json"), encoding="utf-8") as fh:
    ACCOUNT = json.load(fh)
BASIC = "Basic " + base64.b64encode(("%s:%s" % (ACCOUNT["username"], ACCOUNT["password"])).encode()).decode()


def load(dataset, store):
    with open(os.path.join(FIX, "feed", dataset + ".tsv"), encoding="utf-8") as fh:
        rows = [line.rstrip("\n").split("\t") for line in fh if line.strip() and not line.startswith("#")]
    return sorted((r for r in rows if r[0] == store), key=lambda r: (r[2], r[1]))


def is_number(text):
    import re
    return re.fullmatch(r"-?(0|[1-9][0-9]*)(\.[0-9]+)?", text) is not None


def to_json(row):
    """One row as JSON text. Numbers are written exactly as in the fixture (2.50 stays 2.50)."""
    parts = []
    for name, value in zip(FIELDS, row[1:8]):
        if value == ABSENT:
            continue
        parts.append("%s: %s" % (json.dumps(name), value if name in NUMERIC and is_number(value) else json.dumps(value.replace(NUL, "\x00"))))
    if len(row) > 9 and row[8]:
        parts.append("%s: %s" % (json.dumps(row[8]), json.dumps(row[9].replace(NUL, "\x00"))))
    return "{" + ", ".join(parts) + "}"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def note(self, text):
        if len(sys.argv) > 3:
            with LOCK, open(sys.argv[3], "a") as fh:
                fh.write(text + "\n")

    def send(self, status, body, cut=False):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body[: len(body) // 2] if cut else body)

    def do_POST(self):
        if self.path != "/_control":
            return self.send(404, b"{}")
        instruction = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
        with LOCK:
            STATE["dataset"], STATE["faults"] = instruction["dataset"], list(instruction.get("faults", []))
        self.note("control: dataset %s, faults %s" % (instruction["dataset"], json.dumps(instruction.get("faults", []))))
        self.send(200, b"{}")

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        store = PAIRS.get(self.headers.get("Customer", ""))
        if url.path != "/claims":
            return self.send(404, b"{}")
        if self.headers.get("Authorization") != BASIC or store is None:
            self.note("GET /claims sign-in refused: 401")
            return self.send(401, b"{}")
        if sorted(q) != ["EndDate", "Page", "PageSize", "StartDate"]:
            return self.send(400, b"{}")
        size, page = int(q["PageSize"]), int(q["Page"])
        with LOCK:
            fault = next((f for f in STATE["faults"] if f["store"] == store and f["page"] == page and f["type"] in ("feed_error", "cut_short")), None)
            if fault:
                STATE["faults"].remove(fault)
            dataset = STATE["dataset"]
            shift = next((f for f in STATE["faults"] if f["store"] == store and f["type"] == "shift_after" and f["page"] == page), None)
            if shift:                                  # this page is served from the old data; later pages from the new
                STATE["faults"].remove(shift)
                STATE["dataset"] = shift["dataset"]
        if fault and fault["type"] == "feed_error":
            self.note("GET /claims store %s page %d: 500 (instructed)" % (store, page))
            return self.send(500, b'{"error": "simulated failure"}')
        rows = [r for r in load(dataset, store) if q["StartDate"][:10] <= r[2] <= q["EndDate"][:10]]
        body = ('{"Claims": [' + ", ".join(to_json(r) for r in rows[(page - 1) * size: page * size]) + "]}").encode("utf-8")
        cut = bool(fault and fault["type"] == "cut_short")
        self.note("GET /claims store %s dataset %s page %d: 200, %d rows%s" % (
            store, dataset, page, len(rows[(page - 1) * size: page * size]), " (cut short, instructed)" if cut else ""))
        self.send(200, body, cut=cut)


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)       # the literal loopback address; the system picks a free port
with open(sys.argv[2], "w") as fh:
    fh.write(str(server.server_address[1]))
server.serve_forever()

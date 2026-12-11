#!/usr/bin/env python3
"""Budgeted public GET/HEAD fetcher for PROTO-FUL-API.

Standard library only. Every request, including each redirect hop and each
retry, is appended to evidence/requests.csv BEFORE the next one is sent, and
counts against the campaign budget in README section 3:

    120 HTTP requests, 20 downloaded resource files, 60 MiB in total.

Safeguards (review correction F-5):
  * The reported Content-Length is checked after the response headers arrive
    and before any body byte is read. Over the per-request cap or over the
    remaining byte budget -> the body is refused.
  * A body with no reported length is streamed under a byte cap. If the cap
    is hit the bytes go to scratch/quarantine/ and are marked TRUNCATED.
  * A body shorter than its reported length is marked INCOMPLETE.
  * Only "COMPLETE" rows may be treated as source artifacts.

Usage:
    ful_fetch.py head URL [--note TEXT]
    ful_fetch.py get  URL --save RELPATH [--cap BYTES] [--file] [--note TEXT]
    ful_fetch.py budget
"""
import argparse
import csv
import datetime
import hashlib
import http.client
import os
import ssl
import sys
import time
import urllib.parse

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(MODULE, "evidence", "requests.csv")
QUARANTINE = os.path.join(MODULE, "scratch", "quarantine")

MAX_REQUESTS = 120
MAX_FILES = 20
MAX_BYTES = 60 * 1024 * 1024
MAX_REDIRECTS = 5
MAX_RETRIES = 3
TIMEOUT_S = 60
USER_AGENT = "cyph-proto-ful-discovery/1.0 (python-http.client; public read-only)"
TOOL = "ful_fetch.py/1.0 python-%d.%d.%d" % sys.version_info[:3]

FIELDS = [
    "seq", "utc_timestamp", "method", "url", "parent_seq", "attempt",
    "http_status", "reason", "content_type", "content_length_header",
    "last_modified", "etag", "location", "bytes_received", "sha256",
    "saved_path", "completeness", "counts_as_file", "tool", "note", "error",
]


def read_ledger():
    if not os.path.exists(LEDGER):
        return []
    with open(LEDGER, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def budget(rows=None):
    rows = read_ledger() if rows is None else rows
    return {
        "requests_used": len(rows),
        "files_used": sum(1 for r in rows if r["counts_as_file"] == "yes"),
        "bytes_used": sum(int(r["bytes_received"] or 0) for r in rows),
    }


def append_row(row):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    new = not os.path.exists(LEDGER)
    with open(LEDGER, "a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
        if new:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in FIELDS})


def one_request(method, url, save_abs, cap, as_file, note, parent_seq, attempt):
    """Send exactly one request, log exactly one ledger row, return the row."""
    used = budget()
    if used["requests_used"] >= MAX_REQUESTS:
        sys.exit("BUDGET: request limit %d reached; nothing sent" % MAX_REQUESTS)
    if as_file and used["files_used"] >= MAX_FILES:
        sys.exit("BUDGET: file limit %d reached; nothing sent" % MAX_FILES)
    remaining = MAX_BYTES - used["bytes_used"]

    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https":
        sys.exit("REFUSED: only https is allowed: %s" % url)
    row = {
        "seq": used["requests_used"] + 1,
        "utc_timestamp": datetime.datetime.now(datetime.timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": method, "url": url, "parent_seq": parent_seq,
        "attempt": attempt, "tool": TOOL, "note": note,
        "counts_as_file": "no", "bytes_received": 0, "completeness": "NA",
    }
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    conn = http.client.HTTPSConnection(
        parts.netloc, timeout=TIMEOUT_S, context=ssl.create_default_context())
    try:
        conn.request(method, path, headers={
            "User-Agent": USER_AGENT, "Accept": "*/*",
            "Accept-Encoding": "identity", "Connection": "close"})
        resp = conn.getresponse()
        row.update({
            "http_status": resp.status, "reason": resp.reason,
            "content_type": resp.getheader("Content-Type", ""),
            "content_length_header": resp.getheader("Content-Length", ""),
            "last_modified": resp.getheader("Last-Modified", ""),
            "etag": resp.getheader("ETag", ""),
            "location": resp.getheader("Location", ""),
        })
        if method == "GET":
            reported = row["content_length_header"]
            limit = min(cap, remaining)
            if reported.isdigit() and int(reported) > limit:
                row["completeness"] = "REFUSED_OVER_BUDGET"
                row["error"] = ("reported %s bytes > limit %d "
                                "(cap %d, remaining budget %d); body not read"
                                % (reported, limit, cap, remaining))
            else:
                digest = hashlib.sha256()
                chunks, got, truncated = [], 0, False
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    if got + len(chunk) > limit:
                        chunk = chunk[: limit - got]
                        truncated = True
                    chunks.append(chunk)
                    got += len(chunk)
                    digest.update(chunk)
                    if truncated:
                        break
                body = b"".join(chunks)
                row["bytes_received"] = got
                row["sha256"] = digest.hexdigest()
                if truncated:
                    row["completeness"] = "TRUNCATED"
                elif reported.isdigit() and int(reported) != got:
                    row["completeness"] = "INCOMPLETE"
                else:
                    row["completeness"] = "COMPLETE"
                is_final = resp.status not in (301, 302, 303, 307, 308)
                if save_abs and is_final:
                    target = save_abs
                    if row["completeness"] != "COMPLETE":
                        os.makedirs(QUARANTINE, exist_ok=True)
                        target = os.path.join(
                            QUARANTINE, "seq%03d_%s.part"
                            % (row["seq"], os.path.basename(save_abs)))
                    elif os.path.exists(target):
                        # never overwrite captured evidence: keep revisions
                        root, ext = os.path.splitext(target)
                        target = "%s.seq%03d%s" % (root, row["seq"], ext)
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with open(target, "wb") as fh:
                        fh.write(body)
                    row["saved_path"] = os.path.relpath(target, MODULE)
                    if as_file and resp.status == 200:
                        row["counts_as_file"] = "yes"
    except Exception as exc:  # network errors are evidence too
        row["error"] = "%s: %s" % (type(exc).__name__, exc)
        row.setdefault("http_status", "")
    finally:
        conn.close()
        append_row(row)
    return row


def fetch(method, url, save_rel=None, cap=2 * 1024 * 1024, as_file=False, note=""):
    save_abs = os.path.join(MODULE, save_rel) if save_rel else None
    parent, hops = "", 0
    while True:
        row = None
        for attempt in range(1, MAX_RETRIES + 2):
            row = one_request(method, url, save_abs, cap, as_file, note,
                              parent, attempt)
            status = row.get("http_status")
            transient = (status == "" or
                         (isinstance(status, int) and status in (502, 503, 504)))
            if not transient or attempt > MAX_RETRIES:
                break
            time.sleep(2 ** attempt)
        print("seq=%s %s %s -> %s %s type=%s len=%s got=%s %s %s %s" % (
            row["seq"], method, url, row.get("http_status"),
            row.get("reason", ""), row.get("content_type", ""),
            row.get("content_length_header", ""), row["bytes_received"],
            row["completeness"], row.get("saved_path", ""),
            row.get("error", "")))
        if row.get("http_status") in (301, 302, 303, 307, 308) and row.get("location"):
            hops += 1
            if hops > MAX_REDIRECTS:
                sys.exit("REFUSED: more than %d redirects" % MAX_REDIRECTS)
            url = urllib.parse.urljoin(url, row["location"])
            parent = row["seq"]
            continue
        return row


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("head")
    h.add_argument("url")
    h.add_argument("--note", default="")
    g = sub.add_parser("get")
    g.add_argument("url")
    g.add_argument("--save", required=True)
    g.add_argument("--cap", type=int, default=2 * 1024 * 1024)
    g.add_argument("--file", action="store_true",
                   help="count as one of the 20 downloaded resource files")
    g.add_argument("--note", default="")
    sub.add_parser("budget")
    a = ap.parse_args()
    if a.cmd == "head":
        fetch("HEAD", a.url, note=a.note)
    elif a.cmd == "get":
        fetch("GET", a.url, a.save, a.cap, a.file, a.note)
    b = budget()
    print("BUDGET requests %d/%d files %d/%d bytes %d/%d" % (
        b["requests_used"], MAX_REQUESTS, b["files_used"], MAX_FILES,
        b["bytes_used"], MAX_BYTES))


if __name__ == "__main__":
    main()

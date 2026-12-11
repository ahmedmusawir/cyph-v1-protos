#!/usr/bin/env python3
"""The leak check (Addendum 02 section 5). Nothing made from real data is shown
or copied out of the live folder until it passes.

Usage: release.py FILE [FILE ...] [--copy-to DIR] [--quiet]
For each file: every value of four characters or more found in the saved raw
responses (text values, and numbers as written), every response header value,
and every credential value (with the host and the Customer header built from
them) is searched for in the file.
Not counted as a leak: a value equal to a field name; the lowest and highest
quantity/paid values and rate-limit header values that the profile printed on
purpose (it lists them in the live folder).
A clean file is printed (unless --quiet) and copied to --copy-to. A file that
fails is NOT printed: only the line numbers and the field names are.
"""
import base64
import json
import os
import re
import shutil
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livelib  # noqa: E402

MIN_LEN = 4


def collect(value, field, out, names):
    if isinstance(value, dict):
        for k, v in value.items():
            names.add(str(k))
            collect(v, str(k), out, names)
    elif isinstance(value, list):
        for v in value:
            collect(v, field, out, names)
    elif isinstance(value, str):                      # numbers were parsed as their literal text
        for piece in {value, value.strip()}:
            if len(piece) >= MIN_LEN:
                out.setdefault(piece, field)


def needles():
    values, names = {}, set()
    for meta, parsed, body in livelib.read_raw():
        if parsed is None and body:
            for token in re.findall(rb"[A-Za-z0-9@._-]{%d,}" % MIN_LEN, body):
                values.setdefault(token.decode("ascii", "replace"), "(unparsed body)")
        collect(parsed, "(top level)", values, names)
        for k, v in meta["headers"]:
            if len(v) >= MIN_LEN:
                values.setdefault(v, "(response header)")
        for k, v in meta["params"].items():
            if meta["step"] in ("S6", "S7") and len(v) >= MIN_LEN:
                values.setdefault(v, "(probe parameter)")
    allowed_path = os.path.join(livelib.live_dir(), "allowed_values.json")
    allowed = set(json.load(open(allowed_path))) if os.path.exists(allowed_path) else set()
    exempt = sum(1 for v in values if v in names or v in allowed)
    values = {v: f for v, f in values.items() if v not in names and v not in allowed}
    creds = livelib.load_credentials()
    if not livelib.dry_run_dir():
        host = urllib.parse.urlsplit(creds["LIBERTY_BASE_URL"]).hostname or ""
        secret = dict(creds, HOST=host, CUSTOMER_HEADER=base64.b64encode(
            ("%s:%s" % (creds["LIBERTY_NPI"], creds["LIBERTY_CUSTOMER_KEY"])).encode()).decode(),
            BASIC_HEADER=base64.b64encode(("%s:%s" % (creds["LIBERTY_USERNAME"], creds["LIBERTY_PASSWORD"])).encode()).decode())
        for k, v in secret.items():
            if len(v) >= MIN_LEN:
                values[v] = "(credential %s)" % k
    return values, exempt


def is_number(v):
    return re.fullmatch(r"-?\d+(\.\d+)?", v) is not None


def check(path, values):
    """Returns a list of (line number, field name). Numbers must match whole, not inside a longer number."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().split("\n")
    text = "\n".join(lines)
    hits = []
    for v, field in values.items():
        if v not in text:
            continue
        pattern = re.compile(r"(?<![0-9.])" + re.escape(v) + r"(?![0-9]|\.[0-9])") if is_number(v) else None
        for n, line in enumerate(lines, 1):
            if (pattern.search(line) if pattern else v in line):
                hits.append((n, field))
    return sorted(set(hits))


def main():
    args, copy_to, quiet = [], None, False
    argv = sys.argv[1:]
    while argv:
        a = argv.pop(0)
        if a == "--copy-to":
            copy_to = argv.pop(0)
        elif a == "--quiet":
            quiet = True
        else:
            args.append(a)
    values, exempt = needles()
    bad = 0
    for path in args:
        hits = check(path, values)
        name = os.path.basename(path)
        if hits:
            bad += 1
            print("LEAK CHECK FAILED for %s: %d line(s) hold a real value. The file is NOT shown." % (name, len({n for n, _ in hits})))
            for n, field in hits[:40]:
                print("  line %d holds a value of field %s" % (n, livelib_plain(field)))
            continue
        if not quiet:
            with open(path, encoding="utf-8", errors="replace") as fh:
                sys.stdout.write(fh.read())
        if copy_to:
            os.makedirs(copy_to, exist_ok=True)
            shutil.copyfile(path, os.path.join(copy_to, name))
        print("LEAK CHECK PASSED for %s: %s real values searched for, 0 found (%s not counted: field names and values printed on purpose)%s" % (
            name, livelib.group(len(values)), livelib.group(exempt), "" if livelib.read_raw() else " [no raw response exists yet]"))
    return 1 if bad else 0


def livelib_plain(field):
    return field if re.fullmatch(r"[A-Za-z0-9_() ]{1,64}", field) else "<non-plain key>"


if __name__ == "__main__":
    livelib.safe_main(main)

#!/usr/bin/env python3
"""Part B: reads the saved responses and prints structure only (Addendum 02 section 5).

Printed: field names, types, empty rates, counts; for fields not flagged as
person-related, masked patterns (digit -> 9, letter -> A) and length ranges;
paging and filter behaviour by fingerprint; response header names and
rate-limit header values. Never a real value, with one allowed exception: the
lowest and highest value of the fields named with --range (quantity and paid).

Usage: live_profile.py [--key A,B] [--range A,B]
  --key    fields that together identify a claim; duplicates are counted
  --range  fields whose lowest and highest value are printed (quantity, paid)
Run through scripts/live/gate.sh.
"""
import collections
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livelib  # noqa: E402
import live_pull  # noqa: E402

PERSON = ("patient", "name", "birth", "dob", "address", "street", "city", "state", "zip", "postal", "phone", "fax",
          "email", "member", "cardholder", "card", "prescriber", "doctor", "physician", "customer", "person", "first",
          "last", "middle", "gender", "sex", "ssn", "social", "subscriber", "insured", "guardian", "contact", "user",
          "employee", "pharmacist", "license", "dea", "npi", "note", "comment", "sig", "direction", "message", "id")
PLAIN = re.compile(r"[A-Za-z0-9_]{1,64}")
RATE = re.compile(r"(?i)rate|limit|retry|quota|throttle")
G = livelib.group


def plain(name):
    """A key is printed only if it is a plain name; a key can carry a value in a malformed feed."""
    return name if PLAIN.fullmatch(name) and not re.search(r"[0-9]{4,}", name) else "<non-plain key>"


def flagged(path):
    low = path.lower()
    return any(w in low for w in PERSON if w != "id") or bool(re.search(r"(^|[._])id$|Id$|ID$", path))


def mask(text):
    out = "".join("9" if ch.isdigit() else "A" if ch.isalpha() else ch for ch in text)
    return out if len(out) <= 40 else out[:40] + "(longer)"


def walk(value, path, out):
    """Flattens one row into (path, leaf) pairs. Lists are shown as name[]."""
    if isinstance(value, dict):
        if not value:
            out.append((path, {}))
        for k, v in value.items():
            walk(v, (path + "." if path else "") + plain(str(k)), out)
    elif isinstance(value, list):
        if not value:
            out.append((path + "[]", []))
        for v in value:
            walk(v, path + "[]", out)
    else:
        out.append((path, value))


def kind(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, str):
        return "text"
    return "empty object" if v == {} else "empty list"


def number_kind(raw):
    """JSON numbers were kept as their literal text; tell them from strings by a wrapper."""
    return "number (whole)" if re.fullmatch(r"-?\d+", raw) else "number (decimal)"


class Num(str):
    pass


def parse(body):
    try:
        return json.loads(body.decode("utf-8"), parse_float=Num, parse_int=Num)
    except ValueError:
        return None


def fingerprint(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()


def main():
    args = sys.argv[1:]
    opt = {"--key": [], "--range": []}
    while args:
        opt[args[0]] = [a for a in args[1].split(",") if a]
        args = args[2:]
    raw = [(m, parse(b), b) for m, _, b in livelib.read_raw()]
    by_step = collections.defaultdict(list)
    for meta, parsed, body in raw:
        by_step[meta["step"]].append((meta, livelib.rows_of(parsed), parsed, body))
    state = json.load(open(os.path.join(livelib.live_dir(), "state.json")))
    allowed = []                                    # real values deliberately printed (ranges, rate-limit headers)

    print("## 1. Requests")
    print("requests made: %d (limit %d)" % (len(raw), livelib.MAX_REQUESTS))
    for step in sorted(by_step):
        print("step %-3s requests %d  statuses %s  rows %s" % (
            step, len(by_step[step]), ",".join(sorted({str(m["status"] or m["failure"]) for m, *_ in by_step[step]})),
            ",".join(G(m["rows"]) if m["rows"] >= 0 else "none" for m, *_ in by_step[step])))

    print("\n## 2. Response envelope")
    shapes = collections.Counter()
    for meta, rows, parsed, body in ((x for s in by_step.values() for x in s)):
        if isinstance(parsed, dict):
            shapes["object with keys: " + ", ".join(sorted(plain(k) + ("(list)" if isinstance(v, list) else "") for k, v in parsed.items()))] += 1
        elif isinstance(parsed, list):
            shapes["a bare list"] += 1
        else:
            shapes["not JSON" if body else "empty body"] += 1
    for shape, n in shapes.most_common():
        print("%d responses: %s" % (n, shape))

    main_rows = [r for m, rows, *_ in by_step["S4"] for r in (rows or [])]
    print("\n## 3. Fields in the week's rows (%s rows)" % G(len(main_rows)))
    stats = collections.OrderedDict()
    for row in main_rows:
        leaves = []
        walk(row, "", leaves)
        seen = set()
        for path, v in leaves:
            s = stats.setdefault(path, {"rows": 0, "kinds": collections.Counter(), "empty": 0, "values": 0, "patterns": collections.Counter(),
                                        "lengths": [], "neg": 0, "zero": 0, "nums": [], "distinct": set(), "zone": collections.Counter()})
            if path not in seen:
                s["rows"] += 1
                seen.add(path)
            s["values"] += 1
            k = number_kind(v) if isinstance(v, Num) else kind(v)
            s["kinds"][k] += 1
            if v is None or v == "" or v == {} or v == [] or (isinstance(v, str) and not isinstance(v, Num) and not v.strip()):
                s["empty"] += 1
                continue
            text = "true" if v is True else "false" if v is False else str(v)
            s["distinct"].add(hashlib.sha256(text.encode()).digest()[:8])
            s["patterns"][mask(text)] += 1
            s["lengths"].append(len(text))
            if isinstance(v, Num) or re.fullmatch(r"-?\d+(\.\d+)?", text):
                f = float(text)
                s["neg"] += f < 0
                s["zero"] += f == 0
                s["nums"].append((f, text))
            if live_pull.ISO.match(text):
                s["zone"]["with a zone" if live_pull.ISO.match(text).group(8) else "no zone"] += 1
    print("field | in rows | types | empty | distinct | person-flag | length | most common masked patterns")
    for path, s in stats.items():
        base = "%s | %s | %s | %d%% | " % (path, G(s["rows"]), ", ".join("%s %s" % (k, G(n)) for k, n in s["kinds"].most_common()),
                                          round(100 * s["empty"] / max(1, s["values"])))
        if flagged(path):
            print(base + "withheld | YES | withheld | withheld")
        else:
            lengths = "%d-%d" % (min(s["lengths"]), max(s["lengths"])) if s["lengths"] else "-"
            pats = "; ".join("%s (%d%%)" % (p, round(100 * n / len(s["lengths"]))) for p, n in s["patterns"].most_common(3))
            print(base + "%s | no | %s | %s" % (G(len(s["distinct"])), lengths, pats or "-"))
    missing = [p for p, s in stats.items() if s["rows"] < len(main_rows)]
    print("fields not present in every row: %s" % (", ".join(missing) or "none"))

    print("\n## 4. Numbers and signs (fields not person-flagged)")
    for path, s in stats.items():
        if s["nums"] and not flagged(path):
            print("%s: numeric values %s, below zero %s, exactly zero %s" % (path, G(len(s["nums"])), G(s["neg"]), G(s["zero"])))
    for name in opt["--range"]:
        s = stats.get(name)
        if s and s["nums"] and not flagged(name):
            lo, hi = min(s["nums"])[1], max(s["nums"])[1]
            allowed += [lo, hi]
            print("RANGE %s: lowest %s, highest %s" % (name, lo, hi))
        else:
            print("RANGE %s: not printed (absent, not numeric, or person-flagged)" % name)

    print("\n## 5. Dates")
    mon = live_pull.instant(state["week"][0].replace(".000Z", "Z"))
    sun = live_pull.instant(state["week"][1].replace(".999Z", "Z"))
    for path, s in stats.items():
        if s["zone"] and not flagged(path):
            inside = total = 0
            for row in main_rows:
                leaves = []
                walk(row, "", leaves)
                for p, v in leaves:
                    if p == path and isinstance(v, str) and live_pull.instant(v):
                        total += 1
                        inside += mon <= live_pull.instant(v) <= sun
            print("%s: %s; inside the requested week %d%% of %s" % (
                path, ", ".join("%s %s" % (k, G(n)) for k, n in s["zone"].items()), round(100 * inside / max(1, total)), G(total)))
        elif s["zone"]:
            print("%s: date-like, person-flagged, details withheld" % path)

    print("\n## 6. Paging")
    prints = {step: [[fingerprint(r) for r in (rows or [])] for m, rows, *_ in by_step[step]] for step in by_step}
    if prints.get("S1") and prints.get("S2"):
        print("same request twice (S1, S2): same rows %s, same order %s" % (
            yes(sorted(prints["S1"][0]) == sorted(prints["S2"][0])), yes(prints["S1"][0] == prints["S2"][0])))
    if prints.get("S1") and prints.get("S3"):
        print("page 2 against page 1 at page size 5: rows in common %d" % len(set(prints["S1"][0]) & set(prints["S3"][0])))
        if prints.get("S4"):
            print("pages 1 and 2 at size 5 equal the first 10 rows at size 100: %s" % yes(prints["S1"][0] + prints["S3"][0] == prints["S4"][0][:10]))
    if prints.get("S4"):
        flat = [f for page in prints["S4"] for f in page]
        print("week at page size 100: pages %d, rows per page %s" % (len(prints["S4"]), ",".join(str(len(p)) for p in prints["S4"])))
        print("rows %s, distinct rows %s, rows seen on more than one page %s" % (G(len(flat)), G(len(set(flat))), G(len(flat) - len(set(flat)))))
        print("end of the week reached: %s" % yes(bool(state.get("main_complete"))))
    for meta, rows, parsed, body in by_step.get("S5", []):
        print("one page past the end (S5): status %s, rows %s, body bytes %s" % (meta["status"], "none" if rows is None else len(rows), G(len(body))))
    print("ordering across the week's rows, by field:")
    for path, s in stats.items():
        if flagged(path) or not (s["zone"] or s["nums"]) or s["rows"] < len(main_rows):
            continue
        seq = []
        for row in main_rows:
            v = row.get(path) if isinstance(row, dict) else None
            seq.append(live_pull.instant(v) if s["zone"] else (float(v) if v is not None and re.fullmatch(r"-?\d+(\.\d+)?", str(v)) else None))
        if any(x is None for x in seq) or len(seq) < 2:
            continue
        up, down = all(a <= b for a, b in zip(seq, seq[1:])), all(a >= b for a, b in zip(seq, seq[1:]))
        if up or down:
            print("  %s: %s" % (path, "never decreases" if up else "never increases"))
    print("  (fields not listed are not in order)")

    print("\n## 7. Window ends (S6, S7)")
    probe = state.get("probe")
    if probe:
        print("probe field: %s" % plain(probe["field"]))
        for step in ("S6", "S7"):
            for i, (meta, rows, *_r) in enumerate(by_step.get(step, []), 1):
                found = probe["row_print"] in [fingerprint(json.loads(json.dumps(r))) for r in (rows or [])]
                label = {"S6": "start and end both at the row's instant", "S7": ("end one second later", "start one second earlier")[i - 1]}[step] if step == "S6" or i <= 2 else "?"
                print("%s (%s): status %s, rows %s, the probed row is among them: %s" % (step, label, meta["status"], "none" if rows is None else len(rows), yes(found)))
    else:
        print("not tested: no usable time field")

    print("\n## 8. History (S8)")
    for meta, rows, *_r in by_step.get("S8", []):
        print("one row asked for from a month 24 months back: status %s, rows %s" % (meta["status"], "none" if rows is None else len(rows)))

    print("\n## 9. Response headers")
    names, rate = collections.Counter(), collections.OrderedDict()
    for meta, *_r in raw:
        for k, v in meta["headers"]:
            k = k if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", k) else "<non-plain name>"
            names[k] += 1
            if RATE.search(k):
                rate.setdefault(k, []).append(v)
    print("header names: " + (", ".join(sorted(names)) or "none"))
    if rate:
        for k, vals in rate.items():
            allowed += vals
            print("rate-limit header %s: first %s, last %s" % (k, vals[0], vals[-1]))
    else:
        print("rate-limit headers: none seen")

    if opt["--key"]:
        print("\n## 10. Identifier check: " + " + ".join(opt["--key"]))
        if any(flagged(k) and not k.lower().endswith("number") for k in opt["--key"]):
            print("not run: a key field is person-flagged")
        else:
            groups = collections.defaultdict(list)
            for row in main_rows:
                groups[tuple(str(row.get(k)) for k in opt["--key"])].append(row)
            dup = {k: v for k, v in groups.items() if len(v) > 1}
            print("rows %s, distinct keys %s, keys on more than one row %s, most rows for one key %d" % (
                G(len(main_rows)), G(len(groups)), G(len(dup)), max((len(v) for v in groups.values()), default=0)))
            differ = collections.Counter()
            identical = 0
            for rows in dup.values():
                keys = set().union(*(r.keys() for r in rows))
                d = [k for k in keys if len({json.dumps(r.get(k), sort_keys=True) for r in rows}) > 1]
                identical += not d
                for k in d:
                    differ[plain(k)] += 1
            print("of those keys: rows identical in every field %s" % G(identical))
            for k, n in differ.most_common(12):
                print("  field that differs between rows of one key: %s (%s keys)" % (k, G(n)))
    with open(os.open(os.path.join(livelib.live_dir(), "allowed_values.json"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as fh:
        json.dump(sorted(set(allowed)), fh)
    return 0


def yes(b):
    return "yes" if b else "no"


if __name__ == "__main__":
    livelib.safe_main(main)

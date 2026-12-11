#!/usr/bin/env python3
"""Grades one campaign's outcome files against the expected results. Reads files
only: no database, no importer code. Every check has a name; a failure prints
the first differing lines.

Usage: check_expectations.py EXPECTED_DIR ACTUAL_DIR [CAMPAIGN_DIR]
Exit code 0 only if every check passes.
"""
import csv
import os
import sys

EXP, ACT = sys.argv[1], sys.argv[2]
CAMP = sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(os.path.abspath(ACT))
KINDS = ("claims", "history", "runs", "rejected")
results, cells = [], 0


def read(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def check(name, ok, detail=""):
    results.append((name, ok))
    if not ok:
        print("FAIL %s%s" % (name, ("\n     " + detail) if detail else ""))


def same_file(name, exp_path, act_path):
    global cells
    e, a = read(exp_path), read(act_path)
    if e is None or a is None:
        return check(name, False, "missing file: %s" % (exp_path if e is None else act_path))
    cells += sum(len(r) for r in e[1:])
    if e == a:
        return check(name, True)
    diffs = []
    for i in range(max(len(e), len(a))):
        x, y = (e[i] if i < len(e) else None), (a[i] if i < len(a) else None)
        if x != y:
            diffs.append("line %d expected %s\n     line %d stored   %s" % (i + 1, x, i + 1, y))
    check(name, False, "\n     ".join(diffs[:3]) + ("\n     (%d differing lines)" % len(diffs) if len(diffs) > 3 else ""))


stages = sorted(d for d in os.listdir(EXP) if d.startswith("stage_"))
for d in stages + ["final"]:
    for store in "AB":
        for kind in KINDS:
            same_file("%s/%s.%s" % (d, store, kind), os.path.join(EXP, d, "%s.%s.csv" % (store, kind)), os.path.join(ACT, d, "%s.%s.csv" % (store, kind)))
for store in "AB":                         # nothing changed by the isolation and privilege attempts
    for kind in KINDS:
        same_file("after_isolation/%s.%s" % (store, kind), os.path.join(EXP, stages[-1], "%s.%s.csv" % (store, kind)), os.path.join(ACT, "after_isolation", "%s.%s.csv" % (store, kind)))
same_file("final/trials", os.path.join(EXP, "final", "trials.csv"), os.path.join(ACT, "final", "trials.csv"))

# Isolation and privilege checks, matched by name.
e, a = read(os.path.join(EXP, "isolation.csv")), read(os.path.join(ACT, "isolation.csv"))
got = {r[0]: r[1] for r in (a or [])[1:]}
for name, want in (e or [])[1:]:
    cells += 1
    check("isolation/" + name, got.get(name) == want, "expected %s, got %s" % (want, got.get(name, "no result")))
extra = sorted(set(got) - {r[0] for r in (e or [])[1:]})
check("isolation/no_unexpected_result", not extra, "results with no expectation: %s" % extra[:5])

# L-9: received = inserted + updated + unchanged + rejected, for every run record read back.
for store in "AB":
    for r in (read(os.path.join(ACT, "final", "%s.runs.csv" % store)) or [])[1:]:
        cells += 1
        check("identity/run_%02d" % int(r[0]), int(r[8]) == sum(int(x) for x in r[9:13]), "received %s, parts %s" % (r[8], r[9:13]))
for r in (read(os.path.join(ACT, "final", "trials.csv")) or [])[1:]:
    cells += 1
    check("identity/trial_%s_store_%s" % (r[0], r[1]), int(r[7]) == int(r[8]) + int(r[9]) + int(r[10]), "received %s" % r[7])

# L-4: a claim's last-updated value and fingerprint change only when a run changed the claim.
prev = {}
for d in stages:
    for store in "AB":
        claims = {r[0]: r[7] for r in (read(os.path.join(ACT, d, "%s.claims.csv" % store)) or [])[1:]}
        times = {r[1]: (r[2], r[4]) for r in (read(os.path.join(ACT, d, "%s.times.csv" % store)) or [])[1:] if r[0] == "claim"}
        bad = [c for c in claims if (store, c) in prev and prev[store, c][0] == claims[c] and prev[store, c][1] != times.get(c)]
        moved = [c for c in claims if (store, c) in prev and prev[store, c][0] != claims[c] and prev[store, c][1][0] == times.get(c, ("",))[0]]
        cells += len(claims)
        check("%s/%s.last_updated_and_fingerprint_stable" % (d, store), not bad and not moved and len(times) == len(claims),
              "changed without a run: %s; not moved by a run: %s" % (bad[:3], moved[:3]))
        for c in claims:
            prev[store, c] = (claims[c], times.get(c))

# L-19: non-local addresses are refused before any connection.
path = os.path.join(ACT, "address_check.txt")
lines = open(path, encoding="utf-8").read().splitlines() if os.path.exists(path) else []
for i, line in enumerate(lines[:-1], 1):
    check("address/refused_%d" % i, line.startswith("refused before any connection"), line)
check("address/importer_stops_with_code_4", bool(lines) and "exit code 4" in lines[-1] and "REFUSED" in lines[-1], lines[-1] if lines else "no result")

# L-18: the forbidden values are stored nowhere; the control proves the search can find them.
rows = (read(os.path.join(ACT, "forbidden_search.csv")) or [])[1:]
check("forbidden/search_ran", len(rows) >= 40, "%d result rows" % len(rows))
for what, where, hits in rows:
    cells += 1
    check("forbidden/%s | %s" % (what, where), hits == ("found" if where.startswith("CONTROL") else "0"), "hits: %s" % hits)

# L-17: after setup, no connection as a role that bypasses the barrier.
log = open(os.path.join(CAMP, "roles_used.tsv"), encoding="utf-8").read().split("--- setup ends")
check("roles/setup_is_the_only_owner_connection", len(log) == 2 and "cyph_plb_owner" in log[0] and all(l.split("\t")[2] == "plb-setup" for l in log[0].strip().splitlines()))
after = [l.split("\t") for l in log[-1].splitlines()[1:] if l.strip()]
check("roles/after_setup_only_importer_and_readers", len(after) > 100 and all(l[1] in ("cyph_plb_importer", "cyph_plb_reader_a", "cyph_plb_reader_b") for l in after),
      "connections after setup: %d" % len(after))
for r in (read(os.path.join(CAMP, "roles.csv")) or [])[1:]:
    if r[0] in ("cyph_plb_importer", "cyph_plb_reader_a", "cyph_plb_reader_b"):
        check("roles/%s_cannot_bypass" % r[0], r[1:] == ["f", "f", "f"], str(r))

# ---------------------------------------------------------------------------------------------------------
# REWORK part (QA Lead verdict of 2026-12-10). Every check below is new and its name starts with "rw/".
# The checks above are the first part, unchanged.
FIRST_PART, first_cells = len(results), cells
RW_EXP, RW_ACT = os.path.join(EXP, "rw"), os.path.join(ACT, "rw")
rw_stages = sorted(d for d in os.listdir(RW_EXP) if d.startswith("stage_")) if os.path.isdir(RW_EXP) else []
for d in rw_stages:
    for store in "AB":
        for kind in KINDS:
            same_file("rw/%s/%s.%s" % (d, store, kind), os.path.join(RW_EXP, d, "%s.%s.csv" % (store, kind)), os.path.join(RW_ACT, d, "%s.%s.csv" % (store, kind)))

# RW-1: the attack checks, matched by name.
e, a = read(os.path.join(RW_EXP, "attacks.csv")), read(os.path.join(RW_ACT, "attacks.csv"))
got = {r[0]: r[1] for r in (a or [])[1:]}
for name, want in (e or [])[1:]:
    cells += 1
    check("rw/attack/" + name, got.get(name) == want, "expected %s, got %s" % (want, got.get(name, "no result")))
extra = sorted(set(got) - {r[0] for r in (e or [])[1:]})
check("rw/attack/no_unexpected_result", bool(e) and not extra, "results with no expectation: %s" % extra[:5])

# RW-2: how each import ended as a process: its exit code, and no traceback.
e, a = read(os.path.join(RW_EXP, "importer_exits.csv")), read(os.path.join(RW_ACT, "importer_exits.csv"))
got = {r[0]: r[1:] for r in (a or [])[1:]}
for r in (e or [])[1:]:
    cells += 2
    check("rw/importer_exit/stage_%s" % r[0], got.get(r[0]) == r[1:], "expected exit code %s and %s traceback lines, got %s" % (r[1], r[2], got.get(r[0], "no result")))

# L-9 again: received = inserted + updated + unchanged + rejected, for every rework run read back.
for store in "AB":
    for r in (read(os.path.join(RW_ACT, rw_stages[-1], "%s.runs.csv" % store)) or [])[1:] if rw_stages else []:
        cells += 1
        check("rw/identity/run_%02d" % int(r[0]), int(r[8]) == sum(int(x) for x in r[9:13]), "received %s, parts %s" % (r[8], r[9:13]))

# L-4 again: a claim's last-updated value and fingerprint change only when a run changed the claim.
prev = {}
for d in rw_stages:
    for store in "AB":
        claims = {r[0]: r[7] for r in (read(os.path.join(RW_ACT, d, "%s.claims.csv" % store)) or [])[1:]}
        times = {r[1]: (r[2], r[4]) for r in (read(os.path.join(RW_ACT, d, "%s.times.csv" % store)) or [])[1:] if r[0] == "claim"}
        bad = [c for c in claims if (store, c) in prev and prev[store, c][0] == claims[c] and prev[store, c][1] != times.get(c)]
        moved = [c for c in claims if (store, c) in prev and prev[store, c][0] != claims[c] and prev[store, c][1][0] == times.get(c, ("",))[0]]
        cells += len(claims)
        check("rw/%s/%s.last_updated_and_fingerprint_stable" % (d, store), not bad and not moved and len(times) == len(claims),
              "changed without a run: %s; not moved by a run: %s" % (bad[:3], moved[:3]))
        for c in claims:
            prev[store, c] = (claims[c], times.get(c))

# RW-1 and RW-2: the forged claim, the over-long values and the dropped field value are stored nowhere.
rows = (read(os.path.join(RW_ACT, "forbidden_search.csv")) or [])[1:]
check("rw/forbidden/search_ran", len(rows) >= 40, "%d result rows" % len(rows))
for what, where, hits in rows:
    cells += 1
    check("rw/forbidden/%s | %s" % (what, where), hits == ("found" if where.startswith("CONTROL") else "0"), "hits: %s" % hits)

failed = [n for n, ok in results if not ok]
first_failed = [n for n, ok in results[:FIRST_PART] if not ok]
print("first part (unchanged):  checks: %d   passed: %d   failed: %d   values compared: %d" % (
    FIRST_PART, FIRST_PART - len(first_failed), len(first_failed), first_cells))
print("rework part (new):       checks: %d   passed: %d   failed: %d   values compared: %d" % (
    len(results) - FIRST_PART, len(results) - FIRST_PART - (len(failed) - len(first_failed)), len(failed) - len(first_failed), cells - first_cells))
print("checks: %d   passed: %d   failed: %d   values compared: %d" % (len(results), len(results) - len(failed), len(failed), cells))
print("CHECK-EXPECTATIONS: %s" % ("PASS" if not failed else "FAIL"))
sys.exit(1 if failed else 0)

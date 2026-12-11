#!/usr/bin/env python3
"""REWORK fixtures (QA Lead verdict of 2026-12-10: RW-1, RW-2, RW-3). INVENTED data only.
Writes four new feed datasets and a second stage plan. It changes none of the
files written by make_fixtures.py; those stay frozen.

feed/<dataset>.tsv columns are the same as before. One new marker:
  "<NUL>" inside a value stands for the NUL character, which a text file should
  not hold. The simulated feed sends it as the JSON escape for that character.

stages_rw.tsv has the same columns as stages.tsv. These stages run in the same
database AFTER the 48 stages and the five two-at-once trials, which open 63 runs.
So seq starts at 64, and seq is again the run number.
New words in the fault column:
  db_error@P            the importer is made to hit a database error at page P
  open_close            a run opened and closed by the attack checks (as before)
  held_open             a run opened by the attack checks and kept open, with an
                        uncommitted page, while the NEXT stage's import runs;
                        it is then committed and closed. Its state is read back
                        after the next stage, not after its own.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NPI = {"A": "9000000011", "B": "9000000029"}
NUL = "<NUL>"


def row(store, cid, date, drug, qty, paid, marker=None, extra_name="", extra_value=""):
    return [store, cid, date, drug, qty, paid, marker or (date[:10] + "T12:00:00Z"), NPI[store], extra_name, extra_value]


def write(name, rows):
    with open(os.path.join(HERE, "feed", name + ".tsv"), "w", encoding="utf-8") as fh:
        fh.write("# INVENTED DATA. store, claim_id, fill_date, drug_code, quantity, paid, last_changed, location_npi, extra_name, extra_value\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")


def filled(head, total, tail):
    """A value of exactly `total` characters: head, filler, tail."""
    return head + "x" * (total - len(head) - len(tail)) + tail


DA, DB = "00093015001", "00591040501"
DIGITS_200 = "1" * 150 + "70007" * 10                                   # a quantity of 200 digits
# ---- g8_limits: values that cannot be stored, beside good rows on the same pages (RW-2)
g8 = [
    row("A", "8800001-00", "2027-01-02", DA, "30", "10.00"),
    row("A", "8800002-00", "2027-01-03", DA, "30", "12345678901234567890"),            # paid of 20 digits
    row("A", "8800003-00", "2027-01-04", DA, "30", "10.00"),
    row("A", "8800004-00", "2027-01-05", DA, "30", "92233720368547758.08"),            # paid just past what a 64-bit count of cents holds
    row("A", "8800005-00", "2027-01-06", "0009" + NUL + "3015001", "30", "10.00"),     # NUL inside the drug code
    row("A", "8800006-00", "2027-01-07", DA, "30", "10.00"),
    row("A", "8800007-00", "2027-01-08", DA, DIGITS_200, "10.00"),                     # quantity of 200 digits
    row("A", filled("LONG-CLAIM-65-", 65, "-TAIL-PAST-LIMIT-A8"), "2027-01-09", DA, "30", "10.00"),   # claim id of 65 characters
    row("A", "8800009-00", "2027-01-10", DA, "30", "10.00"),
    row("A", filled("EXACT-CLAIM-64-", 64, "-END"), "2027-01-11", DA, "30", "10.00"),  # claim id of exactly 64: stored
    row("A", "8800011-00", "2027-01-12", filled("DRUG33-", 33, "-Z"), "30", "10.00"),  # drug code of 33 characters
    row("A", "8800012-00", "2027-01-13", filled("DRUG32-", 32, "-Z"), "30", "10.00"),  # drug code of exactly 32: stored
    row("A", "8800013-00", "2027-01-14", DA, "1234567890123456.125", "10.00"),         # quantity of exactly 20 characters: stored
    row("A", "8800014-00", "2027-01-15", DA, "30", "9999999999999.99"),                # paid of exactly 16 characters: stored
    row("A", "8800015-00", "2027-01-16", DA, "30", "12345678901234.50"),               # paid of 17 characters
    row("A", "8800016-00", "2027-01-17", DA, "30", "10.00", marker=filled("NOT-A-TIME-", 100, "-TAIL-PAST-LIMIT-A16")),
    row("A", "8800017-00", filled("2027-01-18-", 100, "-TAIL-PAST-LIMIT-A17"), DA, "30", "10.00", marker="2027-01-18T12:00:00Z"),
    row("A", "88" + NUL + "18-00", "2027-01-19", DA, "30", "10.00"),                   # NUL inside the claim id
    row("A", "8800019-00", "2027-01-20", DA, "30", "10.00", extra_name="note", extra_value="INVENTED" + NUL + "NOTE-RR3"),  # NUL in a field that is not ours
    row("A", "8800020-00", "2027-01-21", DA, "-1234567890123456789.5", "10.00"),       # negative AND too long: the length is checked first
    row("A", "8800021-00", "2027-01-22", DA, "30", "10.00"),
    row("A", "8800022-00", "2027-01-23", DA, "30", "10.00"),
    row("B", "8900001-00", "2027-01-02", DB, "7", "21.00"),
    row("B", "8900002-00", "2027-01-03", DB, "7", "12345678901234567890"),
    row("B", "8900003-00", "2027-01-04", DB, "7", "21.00"),
    row("B", "8900004-00", "2027-01-05", "0059" + NUL + "1040501", "7", "21.00"),
    row("B", "8900005-00", "2027-01-06", DB, "7", "21.00"),
    row("B", "8900006-00", "2027-01-07", DB, DIGITS_200, "21.00"),
    row("B", "8900007-00", "2027-01-08", DB, "7", "21.00"),
]
write("g8_limits", g8)

# ---- g9: nine claims per store; then the first claim is gone from the feed (RW-3)
g9 = []
for store, prefix, drug in (("A", "85", DA), ("B", "95", DB)):
    g9 += [row(store, "%s%05d-00" % (prefix, i + 1), "2027-02-%02d" % (2 + 3 * i), drug, str(30 + i), "%d.00" % (10 + i)) for i in range(9)]
write("g9_before", g9)
write("g9_after", [r for r in g9 if r[1] not in ("8500001-00", "9500001-00")])

# ---- g10: one claim per store, for the runs the attack checks work around (RW-1)
write("g10_attack", [row("A", "8600001-00", "2027-04-05", DA, "30", "10.00"), row("B", "9600001-00", "2027-04-06", DB, "7", "21.00")])

# ---- g11: five plain claims, for the database-error stage (RW-2)
write("g11_plain", [row("A", "87%05d-00" % (i + 1), "2027-03-%02d" % (2 + 3 * i), DA, str(30 + i), "%d.00" % (10 + i)) for i in range(5)])

JAN, FEB, MAR, APR, MAY = ("2027-01-01", "2027-01-31"), ("2027-02-01", "2027-02-28"), ("2027-03-01", "2027-03-31"), ("2027-04-01", "2027-04-30"), ("2027-05-01", "2027-05-31")
S = []


def stage(group, label, store, window, dataset, mode="fresh", fault="none", page_size=3):
    S.append([str(len(S) + 64), group, label, store, window[0], window[1], dataset, mode, fault, str(page_size)])


stage("limits", "values that cannot be stored, beside good rows", "A", JAN, "g8_limits")
stage("limits", "killed partway through the page that holds a NUL", "B", JAN, "g8_limits", fault="kill_mid_page@2")
stage("limits", "restart: the import finishes", "B", JAN, "g8_limits", mode="resume")
stage("limits", "the same feed again", "A", JAN, "g8_limits")
stage("database error", "a database error at page 2", "A", MAR, "g11_plain", fault="db_error@2")
stage("database error", "restart after the database error", "A", MAR, "g11_plain", mode="resume")
for store in ("A", "B"):
    stage("dropped on restart", "killed partway through page 3", store, FEB, "g9_before", fault="kill_mid_page@3")
    stage("dropped on restart", "the first claim leaves the feed; restart", store, FEB, "g9_after", mode="resume")
    stage("dropped on restart", "the next full run", store, FEB, "g9_after")
stage("ownership", "store B's importer is killed after page 1; its run is left open", "B", APR, "g10_attack", fault="kill_after_store@1")
stage("ownership", "a session with its own open run for store A attacks store B's run", "A", MAY, "none", fault="open_close")
stage("blocking", "an attacker keeps a run and an uncommitted page open for store A", "A", APR, "g10_attack", fault="held_open")
stage("blocking", "store B's restart, while the importer attacker holds locks", "B", APR, "g10_attack", mode="resume")
stage("blocking", "store B again, while a reader attacker holds locks", "B", APR, "g10_attack")
with open(os.path.join(HERE, "stages_rw.tsv"), "w", encoding="utf-8") as fh:
    fh.write("# seq\tgroup\tlabel\tstore\twindow_start\twindow_end\tdataset\tmode\tfault\tpage_size\n")
    for s in S:
        fh.write("\t".join(s) + "\n")
print("4 rework datasets, %d rework stages (runs %s to %s)" % (len(S), S[0][0], S[-1][0]))

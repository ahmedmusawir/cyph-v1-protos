#!/usr/bin/env python3
"""Writes the INVENTED feed datasets and the stage plan. Every pharmacy, key, NPI,
claim, drug code and amount here is made up. Nothing is computed about what the
importer should do with them: that is expected/make_expected.sh, in awk.

feed/<dataset>.tsv columns (tab separated):
  store  claim_id  fill_date  drug_code  quantity  paid  last_changed  location_npi  extra_name  extra_value
  "<absent>" means the feed leaves that field out of the row.
stages.tsv columns:
  seq  group  label  store  window_start  window_end  dataset  mode  fault  page_size
  seq is also the run number, because every stage opens exactly one run.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NPI = {"A": "9000000011", "B": "9000000029"}
ABSENT = "<absent>"


def row(store, cid, date, drug, qty, paid, marker, loc=None, extra_name="", extra_value=""):
    return [store, cid, date, drug, qty, paid, marker, NPI[store] if loc is None else loc, extra_name, extra_value]


def write(name, rows):
    with open(os.path.join(HERE, "feed", name + ".tsv"), "w", encoding="utf-8") as fh:
        fh.write("# INVENTED DATA. store, claim_id, fill_date, drug_code, quantity, paid, last_changed, location_npi, extra_name, extra_value\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")


def series(store, prefix, month, n, drug, first_day=2, step=3):
    """n plain claims in one month, e.g. series('A', '61', '2025-06', 8, ...)."""
    out = []
    for i in range(n):
        day = first_day + i * step
        out.append(row(store, "%s%05d-%02d" % (prefix, i + 1, i % 2), "%s-%02d" % (month, day), drug,
                       str(30 + i), "%d.%02d" % (10 + i, (i * 7) % 100), "%s-%02dT12:00:00Z" % (month, day)))
    return out


os.makedirs(os.path.join(HERE, "feed"), exist_ok=True)

# ---- group 1: identity, exact fields, replay, overlap, corrections, old versions, a vanished claim
A = [
    row("A", "0012345-00", "2025-01-02", "00093015001", "30", "12.34", "2025-01-03T09:00:00Z"),      # leading zeros kept
    row("A", "0012345-01", "2025-01-02", "00093015001", "30", "12.34", "2025-01-03T09:00:00Z"),      # the refill is another claim
    row("A", "2112702-00", "2025-01-05", "00378395105", "2.5", "0.01", "2025-01-06T09:00:00Z"),      # fractional quantity; also an id store B has
    row("A", "rx77-00", "2025-01-09", "50111043301", "0.125", "1234567.89", "2025-01-10T09:00:00Z"),  # lower case
    row("A", "RX77-00", "2025-01-09", "50111043301", "1", "5.00", "2025-01-10T09:00:00Z"),            # upper case: a different claim
    row("A", "3300001-00", "2025-01-15", "00000000042", "0", "7.10", "2025-01-16T09:00:00Z"),         # zero quantity is stored
    row("A", "3300002-00", "2025-01-22", "65862001005", "90", "0.00", "2025-01-22T23:59:59Z"),        # zero paid is stored
    row("A", "3300003-00", "2025-01-31", "65862001005", "60.000", "45.5", "2025-01-31T23:30:00Z"),    # last day, late marker
    row("A", "3300004-00", "2025-02-03", "65862001005", "15", "8.00", "2025-02-04T09:00:00Z"),
    row("A", "3300005-00", "2025-02-10", "65862001005", "15", "8.00", "2025-02-11T09:00:00Z"),        # on the window's last day
    row("A", "3300006-00", "2025-02-11", "65862001005", "15", "8.00", "2025-02-12T09:00:00Z"),        # one day past it
]
B = [
    row("B", "2112702-00", "2025-01-05", "00591040501", "10", "99.99", "2025-01-06T10:00:00Z"),      # same id as store A, another claim
    row("B", "0012345-00", "2025-01-06", "00591040501", "5", "3.00", "2025-01-07T10:00:00Z"),
    row("B", "4400001-00", "2025-01-20", "00591040501", "7", "21.00", "2025-01-21T10:00:00Z"),        # on the overlap window's first day
    row("B", "4400002-00", "2025-01-28", "00591040501", "7", "21.00", "2025-01-29T10:00:00Z"),
    row("B", "4400003-00", "2025-02-05", "00591040501", "7", "21.00", "2025-02-06T10:00:00Z"),
]


def changed(rows, cid, **new):
    out = []
    for r in rows:
        r = list(r)
        if r[1] == cid:
            for k, v in new.items():
                r[{"drug": 3, "qty": 4, "paid": 5, "marker": 6}[k]] = v
        out.append(r)
    return out


write("g1_v1", A + B)
A2 = changed(A, "2112702-00", paid="0.10", marker="2025-01-10T08:00:00Z")               # corrected paid
write("g1_v2", A2 + B)
A3 = changed(A2, "0012345-00", qty="28", drug="00093015005", marker="2025-01-11T08:00:00Z")  # corrected quantity and drug code
write("g1_v3", A3 + B)
A4 = changed(A3, "2112702-00", paid="0.01", marker="2025-01-12T08:00:00Z")               # a real change back, newer marker
write("g1_v4", A4 + B)
A5 = changed(A4, "rx77-00", paid="1234567.88")                                           # same marker, different content
write("g1_v5", A5 + B)
A6 = [r for r in A4 if r[1] != "3300001-00"]                                             # one claim is gone from the feed
B6 = changed(B, "0012345-00", paid="3.50", marker="2025-01-09T10:00:00Z")                # store B's own correction
write("g1_v6", A6 + B6)

# ---- group 2: rows that cannot be stored, and fields that are not ours
bad = [
    row("A", "5500001-00", "2025-03-01", "00093015001", "30", "10.00", "2025-03-02T09:00:00Z"),
    row("A", ABSENT, "2025-03-03", "00093015001", "30", "10.00", "2025-03-04T09:00:00Z"),
    row("A", "5500003-00", "2025-04-31", "00093015001", "30", "10.00", "2025-03-06T09:00:00Z"),       # no such day
    row("A", "5500004-00", "2025-03-07", "00093015001", "30", "12,50", "2025-03-08T09:00:00Z"),
    row("A", "5500005-00", "2025-03-09", "00093015001", "-3", "10.00", "2025-03-10T09:00:00Z"),
    row("A", "5500006-00", "2025-03-11", "00093015001", "30", "-4.00", "2025-03-12T09:00:00Z"),
    row("A", "5500007-00", "2025-03-13", "00093015001", "30", "10.00", ABSENT),
    row("A", "5500008-00", "2025-03-15", "00093015001", "30", "10.00", "2025-03-16 09:00:00"),
    row("A", "5500009-00", "2025-03-17", "00093015001", "30", "1.234", "2025-03-18T09:00:00Z"),
    row("A", "5500010-00", "2025-03-19", "", "30", "10.00", "2025-03-20T09:00:00Z"),
    row("A", "5500011-00", "2025-03-21", "00093015001", "30", "10.00", "2025-03-22T09:00:00Z",
        extra_name="patient_ref", extra_value="PATIENT-ID-INVENTED-ZZ9-NOT-A-REAL-PERSON"),
    row("A", "5500012-00", "2025-03-23", "00093015001", "30", "10.00", "2025-03-24T09:00:00Z",
        extra_name="weird name {INVENTED-VALUE-IN-A-NAME-QQ8}", extra_value="INVENTED-EXTRA-VALUE-KK4"),
    row("A", "5500013-00", "2025-03-25", "00093015001", "ten", "10.00", "2025-03-26T09:00:00Z"),
    row("B", "5600001-00", "2025-03-05", "00591040501", "7", "21.00", "2025-03-06T10:00:00Z"),
    row("B", "5600002-00", "2025-03-06", "00591040501", "7", "abc", "2025-03-07T10:00:00Z"),
    row("B", "5600003-00", "2025-03-07", "00591040501", ABSENT, "21.00", "2025-03-08T10:00:00Z"),
    row("B", "5600004-00", "2025-03-08", "00591040501", "7", "21.00", "2025-03-09T10:00:00Z",
        extra_name="member_birth_date", extra_value="INVENTED-BIRTH-DATE-VV6"),
]
write("g2_bad", bad)

# ---- group 3: the four failures; group 4: the feed that changes while it is read
g3 = []
for month, a_prefix, b_prefix in (("2025-06", "61", "71"), ("2025-07", "62", "72"), ("2025-08", "63", "73"), ("2025-09", "64", "74")):
    g3 += series("A", a_prefix, month, 8, "00093015001") + series("B", b_prefix, month, 7, "00591040501")
write("g3", g3)
before = series("A", "65", "2025-10", 7, "00093015001", first_day=5) + series("B", "75", "2025-10", 6, "00591040501", first_day=5)
write("g4_before", before)
write("g4_after", before + [row("A", "6599999-00", "2025-10-01", "00093015001", "1", "1.00", "2025-10-02T09:00:00Z"),
                            row("B", "7599999-00", "2025-10-01", "00591040501", "1", "1.00", "2025-10-02T09:00:00Z")])

# ---- group 6: pages that name another location
good = series("A", "66", "2025-11", 8, "00093015001") + series("B", "76", "2025-11", 4, "00591040501")
write("g6_good", good)
wrong = [list(r) for r in good]
wrong[4][7] = NPI["B"]                      # store A, page 2, middle row
wrong[4][1] = "OTHER-LOCATION-CLAIM-A-00"   # an id that must be stored nowhere
wrong[11][7] = NPI["A"]                     # store B, page 2, its only row
wrong[11][1] = "OTHER-LOCATION-CLAIM-B-00"
allwrong = [row("A", "OTHER-LOCATION-CLAIM-C-%02d" % i, "2025-12-%02d" % (3 + i), "00093015001", "30", "10.00",
                "2025-12-20T09:00:00Z", loc=NPI["B"]) for i in range(3)]
nolocation = [row("A", "6700001-00", "2026-01-05", "00093015001", "30", "10.00", "2026-01-06T09:00:00Z"),
              row("A", "OTHER-LOCATION-CLAIM-D-00", "2026-01-07", "00093015001", "30", "10.00", "2026-01-08T09:00:00Z", loc=ABSENT)]
write("g6_bad", wrong + allwrong + nolocation)

# ---- group 7: inside one run, an id the other store already has, then a row of the other location
write("g7_probe", [
    row("A", "4400001-00", "2026-06-01", "00093015001", "1", "1.00", "2026-06-02T09:00:00Z"),          # store B has this id too
    row("A", "0012345-00", "2026-06-02", "00591040501", "5", "3.50", "2026-06-03T09:00:00Z", loc=NPI["B"]),
    row("B", "3300001-00", "2026-06-01", "00591040501", "1", "1.00", "2026-06-02T09:00:00Z"),          # store A has this id too
    row("B", "3300002-00", "2026-06-02", "65862001005", "90", "0.00", "2026-06-03T09:00:00Z", loc=NPI["A"]),
])

# ---- group 5: two imports at once (run last; five trials, one month each)
g5 = []
for t in range(5):
    g5 += series("A", "8%d" % t, "2024-%02d" % (t + 1), 9, "00093015001") + series("B", "9%d" % t, "2024-%02d" % (t + 1), 6, "00591040501")
write("g5", g5)

W1, W2, W3 = ("2025-01-01", "2025-01-31"), ("2025-01-20", "2025-02-10"), ("2025-03-01", "2025-05-31")
S = []


def stage(group, label, store, window, dataset, mode="fresh", fault="none", page_size=3):
    S.append([str(len(S) + 1), group, label, store, window[0], window[1], dataset, mode, fault, str(page_size)])


stage("first", "first import", "A", W1, "g1_v1")
stage("first", "first import", "B", W1, "g1_v1")
stage("replay", "the same feed again", "A", W1, "g1_v1")
stage("replay", "the same feed again", "B", W1, "g1_v1")
stage("overlap", "a window that overlaps the first", "A", W2, "g1_v1")
stage("overlap", "a window that overlaps the first", "B", W2, "g1_v1")
stage("correction", "corrected paid amount", "A", W1, "g1_v2")
stage("correction", "corrected quantity and drug code", "A", W1, "g1_v3")
stage("old version", "the first version served again", "A", W1, "g1_v1")
stage("correction", "a real change back, newer marker", "A", W1, "g1_v4")
stage("contradiction", "same marker, different content", "A", W1, "g1_v5")
stage("vanished", "a claim is gone from the feed", "A", W1, "g1_v6")
stage("correction", "store B's corrected paid amount", "B", W1, "g1_v6")
stage("old version", "the first version served again", "B", W1, "g1_v1")
stage("bad rows", "rows that cannot be stored; extra fields", "A", W3, "g2_bad")
stage("bad rows", "the same page again", "A", W3, "g2_bad")
stage("bad rows", "rows that cannot be stored; extra field", "B", W3, "g2_bad")
for store in ("A", "B"):
    for month, last, kind, text in (("2025-06", "30", "feed_error@2", "the feed fails on page 2"),
                                    ("2025-07", "31", "kill_after_store@2", "killed after page 2 is stored, before progress"),
                                    ("2025-08", "31", "kill_mid_page@2", "killed partway through page 2"),
                                    ("2025-09", "30", "cut_short@2", "page 2 arrives cut short")):
        w = (month + "-01", month + "-" + last)
        stage("failure", text, store, w, "g3", fault=kind)
        stage("restart", "restart after: " + text, store, w, "g3", mode="resume")
for store in ("A", "B"):
    stage("shifting feed", "a claim appears after page 1 is read", store, ("2025-10-01", "2025-10-31"), "g4_before", fault="shift_after@1:g4_after")
    stage("shifting feed", "one further run", store, ("2025-10-01", "2025-10-31"), "g4_after")
NOV = ("2025-11-01", "2025-11-30")
stage("location", "one row on page 2 names the other store", "A", NOV, "g6_bad")
stage("location", "restart: the refused page is asked for again", "A", NOV, "g6_bad", mode="resume")
stage("location", "restart after the feed is put right", "A", NOV, "g6_good", mode="resume")
stage("location", "every row on the page names the other store", "A", ("2025-12-01", "2025-12-31"), "g6_bad")
stage("location", "one row names no location", "A", ("2026-01-01", "2026-01-31"), "g6_bad")
stage("location", "the only row on page 2 names the other store", "B", NOV, "g6_bad")
stage("location", "restart after the feed is put right", "B", NOV, "g6_good", mode="resume")
JUN = ("2026-06-01", "2026-06-30")
stage("cross-store", "an id store B has, then a row of store B's location", "A", JUN, "g7_probe", page_size=1)
stage("cross-store", "an id store A has, then a row of store A's location", "B", JUN, "g7_probe", page_size=1)
stage("probe", "a run opened and closed by the isolation checks", "B", ("2026-07-01", "2026-07-31"), "none", fault="open_close")
stage("probe", "a run opened and closed by the isolation checks", "A", ("2026-07-01", "2026-07-31"), "none", fault="open_close")
with open(os.path.join(HERE, "stages.tsv"), "w", encoding="utf-8") as fh:
    fh.write("# seq\tgroup\tlabel\tstore\twindow_start\twindow_end\tdataset\tmode\tfault\tpage_size\n")
    for s in S:
        fh.write("\t".join(s) + "\n")
print("%d datasets, %d stages" % (len(os.listdir(os.path.join(HERE, "feed"))), len(S)))

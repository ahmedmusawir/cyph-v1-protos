#!/usr/bin/env python3
"""Offline synthetic checks for PROTO-FUL-API. Standard library only.

Reads only ../fixtures relative to this script (or the fixtures directory
given as the single optional argument, used by the negative control). No
network, no database, no environment variables. Expected values come from the fixture files, which
were worked by hand; this script never derives an expectation from ful_lib.

Exit code 0 when every check passes, 1 otherwise.
"""
import csv
import datetime
import os
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = (os.path.abspath(sys.argv[1]) if len(sys.argv) > 1
       else os.path.join(os.path.dirname(HERE), "fixtures"))
sys.path.insert(0, HERE)
import ful_lib as L  # noqa: E402

passed, failed = 0, 0


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
    print("%s  %s %s" % ("PASS" if ok else "FAIL", name, detail))


def blob(*parts):
    with open(os.path.join(FIX, *parts), "rb") as fh:
        return fh.read()


def table(*parts):
    with open(os.path.join(FIX, *parts), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def rejects(func, payload):
    try:
        func(payload)
    except L.SourceFormatError as exc:
        return True, str(exc)
    return False, "accepted"


# --- parser: good CSV, decimal strings, leading zeros ---------------------
records = L.parse_csv_bytes(blob("responses", "ok_page.csv"))
check("P01 good CSV yields 3 records", len(records) == 3)
norm = [L.normalize_record(r, "synthetic") for r in records]
check("P02 raw rate strings are preserved exactly",
      [n["aca_ful_raw"] for n in norm] == ["1.250000", "0.00465", "10.5"])
check("P03 observed decimal scale recorded per value",
      [n["aca_ful_scale"] for n in norm] == [6, 5, 1])
check("P04 Decimal value keeps the source digits, no float",
      [n["aca_ful_decimal"] for n in norm] == ["1.250000", "0.00465", "10.5"]
      and isinstance(L.parse_decimal("0.1")[0], Decimal))
check("P05 leading zeros survive normalisation",
      norm[2]["raw_ndc"] == "00009-0003-01"
      and norm[2]["normalized_ndc"] == "00009000301")
check("P06 product group stays a separate text key, never an NDC",
      norm[0]["product_group_raw"] == "9001"
      and norm[0]["normalized_ndc"] == "99999000101")
check("P07 unit is carried raw, not defaulted",
      [n["unit_raw"] for n in norm] == ["CAP", "ML", "TAB"])
check("P08 calc period is built from raw year and month",
      norm[0]["calc_period"] == "2026-04"
      and norm[0]["year_raw"] == "2026" and norm[0]["month_raw"] == "4")

# --- parser: empty, HTML, wrong dataset, truncated, malformed -------------
for name, fixture in [("P09 empty body", "empty.csv"),
                      ("P10 HTML error page", "html_error.html"),
                      ("P11 other dataset header", "bad_header.csv"),
                      ("P12 truncated row", "truncated_row.csv")]:
    ok, why = rejects(L.parse_csv_bytes, blob("responses", fixture))
    check(name + " rejected", ok, "(%s)" % why)
bad = L.parse_csv_bytes(blob("responses", "bad_decimal.csv"))
ok, why = rejects(lambda r: L.normalize_record(r, "synthetic"), bad[0])
check("P13 malformed rate rejected, not coerced", ok, "(%s)" % why)
ok, why = rejects(L.parse_api_json, blob("responses", "api_error.json"))
check("P14 API error payload rejected", ok, "(%s)" % why)
ok, why = rejects(L.parse_api_json, blob("responses", "html_error.html"))
check("P15 HTML where JSON expected rejected", ok, "(%s)" % why)
ok, why = rejects(L.parse_api_json, blob("responses", "api_missing_fields.json"))
check("P16 record with missing fields rejected", ok, "(%s)" % why)
ok, why = rejects(L.parse_api_json, b"")
check("P17 empty JSON body rejected", ok, "(%s)" % why)
rows, count = L.parse_api_json(blob("responses", "api_nomatch.json"))
check("P18 no-match is an empty list with count 0, not an error and not a zero rate",
      rows == [] and count == 0)

# --- pagination: overlap and duplicates -----------------------------------
page1, _ = L.parse_api_json(blob("responses", "api_page1.json"))
page2, _ = L.parse_api_json(blob("responses", "api_page2_overlap.json"))
check("G01 overlap between pages is detected",
      L.page_overlap(page1, page2) == ["99999-0001-01"])
dup, _ = L.parse_api_json(blob("responses", "api_page_duplicate.json"))
check("G02 duplicate identifier inside one page is detected",
      L.find_duplicates(dup) == ["99999-0002-02"])
check("G03 a clean page reports no duplicates", L.find_duplicates(page1) == [])

# --- B-1 NDC normalisation -------------------------------------------------
for i, case in enumerate(table("ndc_cases.csv"), start=1):
    got = L.normalize_ndc(case["raw"])
    want = (case["expected_normalized"] or None, case["expected_method"],
            case["expected_outcome"])
    check("N%02d ndc %r -> %s" % (i, case["raw"], want[2]), got == want,
          "" if got == want else "got %r" % (got,))

# --- decimal strings -------------------------------------------------------
for i, case in enumerate(table("decimal_cases.csv"), start=1):
    try:
        value, scale = L.parse_decimal(case["raw"])
        got = ("yes", str(value), str(scale))
    except L.SourceFormatError:
        got = ("no", "", "")
    want = (case["valid"], case["expected_decimal"], case["expected_scale"])
    check("D%02d decimal %r valid=%s" % (i, case["raw"], want[0]),
          got == want, "" if got == want else "got %r" % (got,))

# --- effective-date rule ---------------------------------------------------
for i, (pub, eff) in enumerate([("2026-04-28", "2026-05-01"),
                                ("2026-05-31", "2026-06-01"),
                                ("2026-06-30", "2026-07-01"),
                                ("2026-07-29", "2026-08-01"),
                                ("2025-12-23", "2026-01-01")], start=1):
    got = L.effective_date_for_publication(
        datetime.date.fromisoformat(pub)).isoformat()
    check("E%02d publication %s -> effective %s" % (i, pub, eff), got == eff)

# --- date selection --------------------------------------------------------
grouped = {}
for row in table("selection", "publications.csv"):
    key = (row["effective_date"], int(row["version"]))
    grouped.setdefault(key, {})[row["normalized_ndc"]] = {
        "unit_raw": row["unit_raw"], "aca_ful_raw": row["aca_ful_raw"]}
publications = [{"effective_date": datetime.date.fromisoformat(k[0]),
                 "version": k[1], "rows": v} for k, v in grouped.items()]
expected = {r["case_id"]: r for r in table("selection", "expected.csv")}
for claim in table("selection", "claims.csv"):
    res = L.select_ful(publications,
                       datetime.date.fromisoformat(claim["claim_date"]),
                       claim["ndc"], claim["claim_unit"],
                       int(claim["lag_days"]))
    got = {
        "status": res["status"],
        "effective_date": res["effective_date"] or "",
        "version": "" if res["version"] is None else str(res["version"]),
        "versions_seen": "|".join(str(v) for v in res["versions_seen"]),
        "aca_ful_raw": res["aca_ful_raw"] or "",
    }
    want = {k: v for k, v in expected[claim["case_id"]].items()
            if k != "case_id"}
    check("%s %s" % (claim["case_id"], claim["scenario"]), got == want,
          "" if got == want else "got %r want %r" % (got, want))
try:
    L.select_ful(publications, datetime.date(2026, 6, 1), "99999000101",
                 "CAP", 31)
    check("S14 lag beyond the documented 30-day window is refused", False)
except ValueError:
    check("S14 lag beyond the documented 30-day window is refused", True)

print("\nOFFLINE CHECKS: %d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)

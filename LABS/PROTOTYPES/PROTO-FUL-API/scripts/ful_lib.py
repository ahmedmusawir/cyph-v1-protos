#!/usr/bin/env python3
"""Parsing, normalisation and date-selection helpers for PROTO-FUL-API.

Standard library only. No float is used for any rate: values stay as the raw
source string plus a decimal.Decimal built from that string.

Nothing here makes a policy ruling. select_ful() takes the implementation
lag as an explicit input because "Alabama FUL implementation timing" is an
OPEN decision (owner Director/Frank).
"""
import csv
import datetime
import io
import json
import re
from decimal import Decimal

# Column titles exactly as observed in the API CSV export (requests seq 29-33)
CSV_HEADER = [
    "Product Group", "Ingredient", "Strength", "Dosage", "Route",
    "MDR Unit Type", "Weighted Average of AMPs", "ACA FUL", "Package Size",
    "NDC", "A-Rated",
    "Multiplier Greater Than 175 Percent of Weighted Avg of AMPs",
    "Year", "Month",
]
# Machine names exactly as observed in the API JSON (request seq 10)
JSON_KEYS = [
    "product_group", "ingredient", "strength", "dosage", "route",
    "mdr_unit_type", "weighted_average_of_amps", "aca_ful", "package_size",
    "ndc", "arated",
    "multiplier_greater_than_175_percent_of_weighted_avg_of_amps",
    "year", "month",
]

DECIMAL_RE = re.compile(r"^[0-9]+(\.[0-9]+)?$")
NDC_HYPHEN_542_RE = re.compile(r"^[0-9]{5}-[0-9]{4}-[0-9]{2}$")
NDC_11_RE = re.compile(r"^[0-9]{11}$")
NDC_10_RE = re.compile(r"^[0-9]{10}$")


class SourceFormatError(ValueError):
    """The payload is not a FUL dataset payload and must not be parsed."""


def _reject_html(text):
    head = text.lstrip()[:200].lower()
    if head.startswith("<!doctype") or head.startswith("<html") or "<html" in head:
        raise SourceFormatError("HTML payload, not data")


def parse_csv_bytes(payload):
    """Parse an API CSV export. Returns a list of dicts keyed by JSON_KEYS."""
    if not payload or not payload.strip():
        raise SourceFormatError("empty payload")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceFormatError("not UTF-8: %s" % exc)
    _reject_html(text)
    if text.lstrip().startswith("{"):
        raise SourceFormatError("JSON payload where CSV was expected")
    rows = list(csv.reader(io.StringIO(text)))
    if rows[0] != CSV_HEADER:
        raise SourceFormatError("unexpected CSV header: %r" % rows[0][:4])
    records = []
    for line_no, row in enumerate(rows[1:], start=2):
        if not row:
            continue
        if len(row) != len(CSV_HEADER):
            raise SourceFormatError(
                "line %d has %d fields, expected %d (truncated or malformed)"
                % (line_no, len(row), len(CSV_HEADER)))
        records.append(dict(zip(JSON_KEYS, row)))
    return records


def parse_api_json(payload):
    """Parse an API JSON query response. Returns (records, count_or_None)."""
    if not payload or not payload.strip():
        raise SourceFormatError("empty payload")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceFormatError("not UTF-8: %s" % exc)
    _reject_html(text)
    try:
        doc = json.loads(text)
    except ValueError as exc:
        raise SourceFormatError("not JSON: %s" % exc)
    if not isinstance(doc, dict):
        raise SourceFormatError("JSON root is not an object")
    if "results" not in doc:
        if "message" in doc:
            raise SourceFormatError(
                "API error payload: status=%s message=%s"
                % (doc.get("status"), doc.get("message")))
        raise SourceFormatError("no 'results' member")
    for rec in doc["results"]:
        missing = [k for k in JSON_KEYS if k not in rec]
        if missing:
            raise SourceFormatError("record lacks fields: %s" % missing)
    return doc["results"], doc.get("count")


def parse_decimal(raw):
    """Return (Decimal, scale) from a plain decimal string, else raise.

    No float, no thousands separators, no sign, no exponent, no blanks.
    A missing or malformed rate is an error; it is never read as zero.
    """
    if raw is None or not DECIMAL_RE.match(raw):
        raise SourceFormatError("not a plain decimal string: %r" % (raw,))
    scale = len(raw.split(".")[1]) if "." in raw else 0
    return Decimal(raw), scale


def normalize_ndc(raw):
    """B-1: canonical NDC is text of exactly 11 ASCII digits, zeros preserved.

    Returns (normalized_or_None, method, outcome). The FUL source was observed
    to supply only hyphenated 5-4-2 tokens, which already hold 11 digits, so
    the only transformation applied is removing the two hyphens. Nothing is
    ever padded and nothing is parsed as an integer.
    """
    if raw is None or raw == "":
        return None, "NONE", "MISSING_NDC"
    if NDC_HYPHEN_542_RE.match(raw):
        return raw.replace("-", ""), "HYPHEN_5_4_2_STRIP", "OK"
    if NDC_11_RE.match(raw):
        return raw, "ALREADY_11_DIGITS", "OK"
    if NDC_10_RE.match(raw):
        return None, "NONE", "AMBIGUOUS_NDC"
    return None, "NONE", "INVALID_NDC"


def normalize_record(rec, source_ref):
    """Build the normalised observation record (README, evidence discipline)."""
    ndc, method, outcome = normalize_ndc(rec["ndc"])
    ful, ful_scale = parse_decimal(rec["aca_ful"])
    wavg, wavg_scale = parse_decimal(rec["weighted_average_of_amps"])
    pkg, pkg_scale = parse_decimal(rec["package_size"])
    if not re.match(r"^[0-9]{4}$", rec["year"]) or not re.match(
            r"^([1-9]|1[0-2])$", rec["month"]):
        raise SourceFormatError(
            "bad year/month: %r/%r" % (rec["year"], rec["month"]))
    return {
        "source_ref": source_ref,
        "raw_ndc": rec["ndc"],
        "normalized_ndc": ndc,
        "ndc_method": method,
        "ndc_outcome": outcome,
        "product_group_raw": rec["product_group"],   # grouping key, NOT an NDC
        "unit_raw": rec["mdr_unit_type"],            # never defaulted
        "aca_ful_raw": rec["aca_ful"],
        "aca_ful_decimal": str(ful),
        "aca_ful_scale": ful_scale,
        "weighted_average_of_amps_raw": rec["weighted_average_of_amps"],
        "weighted_average_scale": wavg_scale,
        "package_size_raw": rec["package_size"],
        "package_size_scale": pkg_scale,
        "a_rated_raw": rec["arated"],
        "basis_flag_raw":
            rec["multiplier_greater_than_175_percent_of_weighted_avg_of_amps"],
        "year_raw": rec["year"],
        "month_raw": rec["month"],
        "calc_period": "%s-%02d" % (rec["year"], int(rec["month"])),
    }


def effective_date_for_publication(publication_date):
    """DOCUMENTED CMS rule: effective on the first day of the month following
    the publication. Input and output are datetime.date."""
    year, month = publication_date.year, publication_date.month
    return (datetime.date(year + 1, 1, 1) if month == 12
            else datetime.date(year, month + 1, 1))


def find_duplicates(records, key="ndc"):
    seen, dupes = set(), []
    for rec in records:
        value = rec[key]
        if value in seen:
            dupes.append(value)
        seen.add(value)
    return sorted(set(dupes))


def page_overlap(page_a, page_b, key="ndc"):
    return sorted({r[key] for r in page_a} & {r[key] for r in page_b})


def select_ful(publications, claim_date, ndc, claim_unit, lag_days):
    """Choose the FUL observation that applies to one synthetic claim line.

    publications: list of dicts with
        effective_date (date), version (int), rows {normalized_ndc: record}
        where record has unit_raw and aca_ful_raw.
    lag_days: state implementation lag after the CMS effective date. 0 is the
        "CMS effective date" reading. 1..30 are illustrative delayed readings
        inside the documented "up to 30 days" window. Not a ruling.

    Returns a dict with status in:
        OK, NO_PUBLICATION_AVAILABLE, NO_MATCHING_IDENTIFIER, UNIT_MISMATCH
    A missing reference never yields a zero rate: aca_ful_raw is None unless
    status is OK.
    """
    if not 0 <= lag_days <= 30:
        raise ValueError("lag_days outside the documented 0..30 window")
    lag = datetime.timedelta(days=lag_days)
    # future-reference exclusion: only publications already in force
    in_force = [p for p in publications
                if p["effective_date"] + lag <= claim_date]
    result = {"status": None, "effective_date": None, "version": None,
              "versions_seen": [], "aca_ful_raw": None, "unit_raw": None}
    if not in_force:
        result["status"] = "NO_PUBLICATION_AVAILABLE"
        return result
    chosen_date = max(p["effective_date"] for p in in_force)
    candidates = [p for p in in_force if p["effective_date"] == chosen_date]
    result["versions_seen"] = sorted(p["version"] for p in candidates)
    # illustrative only: the highest retained version is used; which version
    # governs a claim adjudicated before a correction is an open policy point
    chosen = max(candidates, key=lambda p: p["version"])
    result["effective_date"] = chosen_date.isoformat()
    result["version"] = chosen["version"]
    row = chosen["rows"].get(ndc)
    if row is None:
        # no fall-back to an older publication: absence is reported, not hidden
        result["status"] = "NO_MATCHING_IDENTIFIER"
        return result
    result["unit_raw"] = row["unit_raw"]
    if row["unit_raw"] != claim_unit:
        result["status"] = "UNIT_MISMATCH"
        return result
    result["status"] = "OK"
    result["aca_ful_raw"] = row["aca_ful_raw"]
    return result

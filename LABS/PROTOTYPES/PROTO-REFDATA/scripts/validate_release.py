#!/usr/bin/env python3
"""Offline whole-release validator. No database, no network.

Usage: validate_release.py PROFILE FILE OUT_DIR

A release is accepted or rejected as a whole. On acceptance OUT_DIR/stage_rows.csv
holds line_no, ndc_raw, ndc11, rate_raw, unit for every row. OUT_DIR/reasons.csv
always exists: level (FILE or ROW), line_no, code, detail. Summary on stdout as
key=value lines. Exit 0 when a verdict was reached (valid or not), 2 on misuse.
"""
import csv
import hashlib
import io
import os
import re
import sys
from decimal import Decimal, InvalidOperation

FUL_HEADER = ["Product Group", "Ingredient", "Strength", "Dosage", "Route", "MDR Unit Type",
              "Weighted Average of AMPs", "ACA FUL", "Package Size", "NDC", "A-Rated",
              "Multiplier Greater Than 175 Percent of Weighted Avg of AMPs", "Year", "Month"]
PROFILES = {
    "FUL": {"header": FUL_HEADER, "ndc": "NDC", "rate": "ACA FUL", "unit": "MDR Unit Type"},
    "AAC_SYNTHETIC": {"header": ["NDC", "Drug Name", "AAC", "Unit"], "ndc": "NDC", "rate": "AAC", "unit": "Unit"},
    "WAC_SYNTHETIC": {"header": ["NDC", "Product", "WAC Unit Price", "Unit"], "ndc": "NDC", "rate": "WAC Unit Price", "unit": "Unit"},
}
NDC_HYPHENATED = re.compile(r"^[0-9]{5}-[0-9]{4}-[0-9]{2}$")   # [0-9]: ASCII digits only
NDC_PLAIN = re.compile(r"^[0-9]{11}$")
RATE = re.compile(r"^[0-9]+(\.[0-9]+)?$")


def normalize_ndc(raw):
    """11 ASCII digits as text, leading zeros kept, or None. No padding, no guessing."""
    if NDC_HYPHENATED.match(raw):
        return raw.replace("-", "")
    if NDC_PLAIN.match(raw):
        return raw
    return None


def validate(profile, raw):
    """Returns (rows, reasons). rows is empty whenever reasons is not."""
    p = PROFILES[profile]
    reasons = []
    if not raw.strip():
        return [], [("FILE", "", "EMPTY_FILE", "the file has no content")]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [], [("FILE", "", "NOT_UTF8", str(exc))]
    if text.startswith("﻿"):
        text = text[1:]
    probe = text.lstrip()[:1024].lower()
    if probe.startswith("<") or "<html" in probe or "<!doctype" in probe:
        return [], [("FILE", "", "HTML_BODY", "the body is HTML, not a price file")]
    try:
        records = [(reader_line, fields) for reader_line, fields in _read(text)]
    except csv.Error as exc:
        return [], [("FILE", "", "MALFORMED_CSV", str(exc))]
    header = p["header"]
    i_ndc, i_rate, i_unit = (header.index(p[k]) for k in ("ndc", "rate", "unit"))
    first = records[0][1]
    if first != header:
        if len(first) == len(header) and re.match(r"^[0-9-]+$", first[i_ndc]):
            return [], [("FILE", "", "MISSING_HEADER", "the first line is a data row, not the expected header")]
        return [], [("FILE", "", "WRONG_HEADER", "header does not match the expected %d columns" % len(header))]
    if len(records) == 1:
        return [], [("FILE", "", "NO_DATA_ROWS", "header only")]
    rows, seen = [], {}
    for line_no, fields in records[1:]:
        if len(fields) < len(header):
            reasons.append(("ROW", line_no, "TRUNCATED_ROW", "%d fields, expected %d" % (len(fields), len(header))))
            continue
        if len(fields) > len(header):
            reasons.append(("ROW", line_no, "EXTRA_FIELDS", "%d fields, expected %d" % (len(fields), len(header))))
            continue
        ndc_raw, rate_raw, unit = fields[i_ndc], fields[i_rate], fields[i_unit]
        ndc11 = normalize_ndc(ndc_raw)
        bad = False
        if ndc11 is None:
            digits = re.sub(r"-", "", ndc_raw)
            code = "TEN_DIGIT_NDC" if re.match(r"^[0-9]{10}$", digits) else "MALFORMED_NDC"
            reasons.append(("ROW", line_no, code, "identifier %r is not 11 digits in 5-4-2 or plain form; not padded" % ndc_raw))
            bad = True
        if not RATE.match(rate_raw):
            reasons.append(("ROW", line_no, "NON_DECIMAL_RATE", "rate %r is not a plain non-negative decimal" % rate_raw))
            bad = True
        else:
            try:
                Decimal(rate_raw)
            except InvalidOperation:
                reasons.append(("ROW", line_no, "NON_DECIMAL_RATE", "rate %r does not parse" % rate_raw))
                bad = True
        if unit == "":
            reasons.append(("ROW", line_no, "BLANK_UNIT", "no published unit"))
            bad = True
        if ndc11 is not None:
            if ndc11 in seen:
                reasons.append(("ROW", line_no, "DUPLICATE_NDC", "NDC %s already on line %d" % (ndc11, seen[ndc11])))
                bad = True
            else:
                seen[ndc11] = line_no
        if not bad:
            rows.append((line_no, ndc_raw, ndc11, rate_raw, unit))
    if reasons:
        return [], reasons
    return rows, []


def _read(text):
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    for fields in reader:
        if fields:
            yield reader.line_num, fields


def content_sha256(rows):
    """Hash of what a lookup can return: ndc11, raw rate string and unit, in NDC order."""
    canon = "".join("%s|%s|%s\n" % (r[2], r[3], r[4]) for r in sorted(rows, key=lambda r: r[2]))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in PROFILES:
        sys.exit("usage: validate_release.py %s FILE OUT_DIR" % "|".join(PROFILES))
    profile, path, out_dir = sys.argv[1:]
    raw = open(path, "rb").read()
    rows, reasons = validate(profile, raw)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "stage_rows.csv"), "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    with open(os.path.join(out_dir, "reasons.csv"), "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(reasons)
    print("valid=%s" % ("true" if not reasons else "false"))
    print("retrieval_sha256=%s" % hashlib.sha256(raw).hexdigest())
    print("content_sha256=%s" % (content_sha256(rows) if rows else ""))
    print("byte_count=%d" % len(raw))
    print("row_count=%d" % len(rows))
    print("reason_codes=%s" % " ".join(sorted({r[2] for r in reasons})))


if __name__ == "__main__":
    main()

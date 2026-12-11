"""The report's numbers and words. One selection of rows feeds everything.

Money is whole cents held as Python integers. There is no floating point here.
build() returns one dictionary of ready-to-print text; the preview and the PDF
both print from that same dictionary and compute nothing of their own.
"""
import csv
import datetime
import json
import os
import re

FILTERS = ("all", "positive", "negative")
HEADER = ["claim_id", "fill_date", "recorded_paid", "estimated_minimum"]
ROWS_FIRST_PAGE = 12
ROWS_LATER_PAGE = 22
AMOUNT = re.compile(r"[0-9]+\.[0-9]{2}")
CLAIM_ID = re.compile(r"[A-Z0-9][A-Z0-9-]{0,19}")
GENERATED_ON = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2} UTC")


class InputError(Exception):
    pass


def cents(text):
    """'24.50' -> 2450. Text in, integer out; the decimal point is removed, never computed."""
    if not AMOUNT.fullmatch(text):
        raise InputError("not an amount with two decimals: %r" % text)
    return int(text.replace(".", ""))


def money(c):
    """Unsigned display for paid and estimate amounts, and for zero."""
    return "$%s.%02d" % ("{:,}".format(abs(c) // 100), abs(c) % 100)


def signed_money(c):
    """Difference and Net Difference: '+' above zero, '-' below, no sign on zero."""
    return ("+" if c > 0 else "-" if c < 0 else "") + money(c)


def load_fixture(fixture_dir):
    with open(os.path.join(fixture_dir, "report.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    claims, seen = [], set()
    with open(os.path.join(fixture_dir, "claims.csv"), encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    if not rows or rows[0] != HEADER:
        raise InputError("claims.csv header must be " + ",".join(HEADER))
    for row in rows[1:]:
        if len(row) != 4:
            raise InputError("claims.csv row does not have 4 fields: %r" % row)
        claim_id, fill_date, paid, estimate = row
        if not CLAIM_ID.fullmatch(claim_id) or claim_id in seen:
            raise InputError("bad or repeated claim ID: %r" % claim_id)
        seen.add(claim_id)
        claims.append({"claim_id": claim_id,
                       "fill_date": datetime.date.fromisoformat(fill_date),
                       "paid": cents(paid),
                       "estimate": None if estimate == "" else cents(estimate)})
    return meta, claims


def difference(claim):
    """The one sign rule: estimated Alabama minimum minus recorded paid. None when not priced."""
    if claim["estimate"] is None:
        return None
    return claim["estimate"] - claim["paid"]


def select(claims, filter_key):
    """The selected rows, in report order: fill date, then claim ID."""
    if filter_key == "all":
        chosen = list(claims)
    elif filter_key == "positive":
        chosen = [c for c in claims if difference(c) is not None and difference(c) > 0]
    elif filter_key == "negative":
        chosen = [c for c in claims if difference(c) is not None and difference(c) < 0]
    else:
        raise InputError("unknown filter: %r" % filter_key)
    return sorted(chosen, key=lambda c: (c["fill_date"], c["claim_id"]))


def paginate(rows):
    pages = [rows[:ROWS_FIRST_PAGE]]
    rest = rows[ROWS_FIRST_PAGE:]
    while rest:
        pages.append(rest[:ROWS_LATER_PAGE])
        rest = rest[ROWS_LATER_PAGE:]
    return pages


def build(fixture_dir, filter_key, settings, generated_on):
    if not GENERATED_ON.fullmatch(generated_on):
        raise InputError("generated-on must look like '2026-12-09 15:00 UTC'")
    meta, claims = load_fixture(fixture_dir)
    selected = select(claims, filter_key)
    card_rows = [c for c in selected if c["estimate"] is not None]
    paid_total = sum(c["paid"] for c in card_rows)
    estimate_total = sum(c["estimate"] for c in card_rows)
    net = sum(difference(c) for c in card_rows)
    if net != estimate_total - paid_total:
        raise AssertionError("cards do not reconcile")
    unpriced = sum(1 for c in claims if c["estimate"] is None)
    months = settings["months"]
    rows = []
    for c in selected:
        d = difference(c)
        rows.append({
            "claim_id": c["claim_id"],
            "fill_date": "%s %02d, %04d" % (months[c["fill_date"].month - 1], c["fill_date"].day, c["fill_date"].year),
            "paid": money(c["paid"]),
            "estimate": settings["not_priced"] if d is None else money(c["estimate"]),
            "difference": settings["not_priced"] if d is None else signed_money(d),
            "priced": d is not None,
        })
    f = settings["filters"][filter_key]
    n = len(rows)
    return {
        "filter_key": filter_key,
        "settings": settings,
        "pharmacy_name": meta["pharmacy_name"],
        "store_label": meta["store_label"],
        "report_period": meta["report_period"],
        "generated_on": generated_on,
        "generated_text": settings["footer_generated"].format(when=generated_on),
        "filter_text": "%s %s" % (settings["filter_label"], f["name"]),
        "header_scope": f["header_scope"],
        "card_scope": f["card_scope"],
        "cards": [("paid", settings["card_recorded_paid"], money(paid_total), "plain"),
                  ("estimate", settings["card_estimated_minimum"], money(estimate_total), "plain"),
                  ("net", settings["card_net_difference"], signed_money(net),
                   "positive" if net > 0 else "negative" if net < 0 else "plain")],
        "unpriced_line": "" if unpriced == 0 else settings["unpriced_line_one"] if unpriced == 1
                         else settings["unpriced_line_many"].format(n=unpriced),
        "count_text": settings["count_one"] if n == 1 else settings["count_many"].format(n=n),
        "columns": [settings["column_claim_id"], settings["column_fill_date"], settings["column_paid"],
                    settings["column_estimate"], settings["column_difference"]],
        "notes": [settings["note_definition"], settings["note_direction"], settings["note_balance"]],
        "rows": rows,
        "pages": paginate(rows),
    }

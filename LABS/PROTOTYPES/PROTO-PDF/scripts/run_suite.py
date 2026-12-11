#!/usr/bin/env python3
"""PROTO-PDF suite: runs the generator as a separate program and checks what it wrote.

It never imports the generator and never reads its internal data. For every fixture
and filter it reads:
  - the preview: the HTML file the generator wrote, parsed here;
  - the PDF: text pulled out of the exported file by pdftotext (poppler);
and compares both with the expected files in expected/, which were written first
by shell and awk (expected/make_expected.sh).

  python3 -I scripts/run_suite.py --out /some/new/dir [--root MODULE_ROOT]

Writes <out>/outcomes/ (compared between two runs) and <out>/work/ (the files made).
Exit 0 only if every check passed.
"""
import argparse
import csv
import hashlib
import html.parser
import json
import os
import re
import shutil
import subprocess
import sys

GENERATED_ON = "2026-12-09 15:00 UTC"
FILTERS = ("all", "positive", "negative")
MONEY = re.compile(r"[+-]?\$[0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2}")
SHEET = (22.0, 22.0, 590.0, 770.0)           # the white sheet: nothing may be printed outside it
BANNED_COLUMN_WORDS = ("drug", "patient", "member", "name", "dob", "birth")


# ---------- the checker's own formatting (shares nothing with the generator) ----------

def show_money(cents_value):
    whole, part = divmod(abs(cents_value), 100)
    digits = str(whole)
    groups = []
    while len(digits) > 3:
        groups.insert(0, digits[-3:])
        digits = digits[:-3]
    groups.insert(0, digits)
    return "$" + ",".join(groups) + "." + str(part).rjust(2, "0")


def show_signed(cents_value):
    if cents_value > 0:
        return "+" + show_money(cents_value)
    if cents_value < 0:
        return "-" + show_money(cents_value)
    return show_money(0)


def show_date(iso, months):
    year, month, day = iso.split("-")
    return months[int(month) - 1] + " " + day + ", " + year


def read_money(text):
    """'+$1,234.56' -> 123456, by text only. None if it is not a money string."""
    if not MONEY.fullmatch(text):
        return None
    sign = -1 if text.startswith("-") else 1
    return sign * int(text.lstrip("+-").replace("$", "").replace(",", "").replace(".", ""))


def squash(text):
    return " ".join(text.split())


# ---------- reading the preview ----------

class PreviewReader(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.by_id, self.cards, self.headers, self.rows, self.notes, self.links = {}, {}, [], [], [], []
        self.urls = []
        self.stack = []                      # (tag, target) where target collects text

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for key in ("href", "src"):
            if key in a:
                self.urls.append(a[key])
        target = None
        cls = (a.get("class") or "").split()
        if "id" in a:
            target = ("id", a["id"])
            self.by_id[a["id"]] = ""
        if "card" in cls:
            self.card = a.get("data-card")
            self.cards[self.card] = {}
        for part in ("card-label", "card-scope", "card-value"):
            if part in cls:
                target = ("card", part)
                self.cards[self.card][part] = ""
        if tag == "th":
            self.headers.append("")
            target = ("th", None)
        if tag == "tr" and self.stack and any(t == "tbody" for t, _ in self.stack):
            self.rows.append([])
        if tag == "td":
            self.rows[-1].append("")
            target = ("td", None)
        if "note" in cls:
            self.notes.append("")
            target = ("note", None)
        if "filter-link" in cls:
            self.links.append({"href": a.get("href", ""), "current": "aria-current" in a, "text": ""})
            target = ("link", None)
        if tag not in ("meta", "br", "link"):
            self.stack.append((tag, target))

    def handle_endtag(self, tag):
        while self.stack:
            t, _ = self.stack.pop()
            if t == tag:
                break

    def handle_data(self, data):
        if any(t == "style" for t, _ in self.stack):
            self.urls += re.findall(r"url\('([^']*)'\)", data)
            return
        for _, target in self.stack:
            if not target:
                continue
            kind, key = target
            if kind == "id":
                self.by_id[key] += data
            elif kind == "card":
                self.cards[self.card][key] += data
            elif kind == "th":
                self.headers[-1] += data
            elif kind == "td":
                self.rows[-1][-1] += data
            elif kind == "note":
                self.notes[-1] += data
            elif kind == "link":
                self.links[-1]["text"] += data


def read_preview(path):
    reader = PreviewReader()
    with open(path, encoding="utf-8") as fh:
        reader.feed(fh.read())
    reader.by_id = {k: squash(v) for k, v in reader.by_id.items()}
    return reader


# ---------- reading the PDF ----------

def tool(argv):
    p = subprocess.run(argv, capture_output=True, text=True, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                                                                 "LC_ALL": "C.UTF-8"})
    if p.returncode != 0:
        raise RuntimeError("%s failed: %s" % (argv[0], p.stderr.strip()))
    return p.stdout


def read_pdf(path, settings, expected_ids):
    info = tool(["pdfinfo", path])
    pages = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    size = re.search(r"^Page size:\s+(.*)$", info, re.M).group(1).strip()
    tagged = re.search(r"^Tagged:\s+(\S+)", info, re.M).group(1)
    fonts = [line.split() for line in tool(["pdffonts", path]).splitlines()[2:] if line.strip()]
    np_label = settings["not_priced"]
    row_re = re.compile(r"^\s*(?P<id>[A-Z0-9][A-Z0-9-]*)\s+(?P<date>\S+ \S+ \S+)\s+(?P<paid>\S+)\s+"
                        r"(?P<est>%s|\S+)\s+(?P<diff>%s|\S+)\s*$" % (re.escape(np_label), re.escape(np_label)))
    out = {"pages": pages, "size": size, "tagged": tagged, "fonts": fonts, "page_text": [], "page_rows": [],
           "full_text": tool(["pdftotext", "-layout", path, "-"]), "words": []}
    for n in range(1, pages + 1):
        text = tool(["pdftotext", "-layout", "-f", str(n), "-l", str(n), path, "-"])
        out["page_text"].append(text)
        rows = []
        for line in text.splitlines():
            m = row_re.match(line)
            if m and m.group("id") in expected_ids:
                rows.append([m.group("id"), m.group("date"), m.group("paid"), m.group("est"), m.group("diff")])
        out["page_rows"].append(rows)
        boxes = tool(["pdftotext", "-bbox-layout", "-f", str(n), "-l", str(n), path, "-"])
        out["words"].append([(float(a), float(b), float(c), float(d), html_unescape(w)) for a, b, c, d, w in re.findall(
            r'<word xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" yMax="([0-9.]+)">(.*?)</word>', boxes)])
    return out


def html_unescape(text):
    return html.parser.unescape(text) if hasattr(html.parser, "unescape") else __import__("html").unescape(text)


def cards_from_page(text, settings):
    """The three card values: the first line after the card labels that holds three amounts."""
    lines = text.splitlines()
    labels = (settings["card_recorded_paid"], settings["card_estimated_minimum"], settings["card_net_difference"])
    for i, line in enumerate(lines):
        if all(label in line for label in labels):
            for later in lines[i + 1:i + 12]:
                found = MONEY.findall(later)
                if len(found) == 3:
                    return found
    return None


def name_shown(page_text, name):
    """True if the pharmacy name is printed whole, or shortened with '...' after 20 or more characters."""
    flat = squash(page_text)
    if name in flat:
        return True
    n = len(name)
    while n >= 20 and name[:n].rstrip() not in flat:
        n -= 1
    if n < 20:
        return False
    cut = name[:n].rstrip()
    return flat[flat.index(cut) + len(cut):].lstrip().startswith("...")


# ---------- the suite ----------

class Suite:
    def __init__(self, root, out):
        self.root, self.out = root, out
        self.results = []                    # (check id, PASS/FAIL, detail)
        self.comparisons = 0                 # single value comparisons made inside the checks

    def check(self, check_id, ok, detail=""):
        self.results.append((check_id, "PASS" if ok else "FAIL", "" if ok else detail))

    def same(self, check_id, got, want):
        self.comparisons += 1
        self.check(check_id, got == want, "got %r, expected %r" % (got, want))

    def generate(self, fixture, filter_key, out_dir, settings_path=None, fixture_dir=None):
        argv = [sys.executable, "-I", os.path.join(self.root, "generate.py"),
                "--fixture", fixture_dir or os.path.join(self.root, "fixtures", fixture), "--filter", filter_key,
                "--generated-on", GENERATED_ON, "--out", out_dir]
        if settings_path:
            argv += ["--settings", settings_path]
        return subprocess.run(argv, capture_output=True, text=True)


def load_expected(root, fixture, filter_key):
    summary = {}
    with open(os.path.join(root, "expected", "%s.%s.summary.txt" % (fixture, filter_key)), encoding="utf-8") as fh:
        for line in fh:
            key, _, value = line.strip().partition("=")
            summary[key] = value
    with open(os.path.join(root, "expected", "%s.%s.rows.csv" % (fixture, filter_key)), encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return summary, rows


def expected_cells(row, settings):
    if row["estimate_cents"] == "NOT_PRICED":
        est = diff = settings["not_priced"]
    else:
        est, diff = show_money(int(row["estimate_cents"])), show_signed(int(row["difference_cents"]))
    return [row["claim_id"], show_date(row["fill_date"], settings["months"]), show_money(int(row["paid_cents"])), est, diff]


def reconcile(cards, rows, not_priced):
    """Net = Estimate - Paid = sum of listed differences; card totals = sums of the priced rows listed."""
    if not cards or any(read_money(c) is None for c in cards):
        return False, "cards unreadable: %r" % (cards,)
    paid, est, net = (read_money(c) for c in cards)
    priced = [r for r in rows if r[3] != not_priced]
    vals = [(read_money(r[2]), read_money(r[3]), read_money(r[4])) for r in priced]
    if any(v is None for row in vals for v in row):
        return False, "a listed amount is unreadable"
    sums = tuple(sum(v[i] for v in vals) for i in range(3))
    ok = net == est - paid and sums == (paid, est, net) and all(d == e - p for p, e, d in vals)
    return ok, "cards %r, sums of listed rows %r" % ((paid, est, net), sums)


def check_case(s, fixture, filter_key, settings, work, extracted):
    cid = "%s.%s." % (fixture, filter_key)
    summary, exp_rows = load_expected(s.root, fixture, filter_key)
    exp_ids = [r["claim_id"] for r in exp_rows]
    exp_cells = [expected_cells(r, settings) for r in exp_rows]
    exp_cards = [show_money(int(summary["recorded_paid_cents"])), show_money(int(summary["estimated_minimum_cents"])),
                 show_signed(int(summary["net_difference_cents"]))]
    n = int(summary["claim_count"])
    exp_count = settings["count_one"] if n == 1 else settings["count_many"].replace("{n}", str(n))
    unpriced = int(summary["unpriced_in_fixture"])
    exp_unpriced = "" if unpriced == 0 else settings["unpriced_line_one"] if unpriced == 1 \
        else settings["unpriced_line_many"].replace("{n}", str(unpriced))
    unpriced_tail = settings["unpriced_line_many"].split("{n}")[-1].strip()
    f = settings["filters"][filter_key]
    exp_filter = settings["filter_label"] + " " + f["name"]
    with open(os.path.join(s.root, "fixtures", fixture, "report.json"), encoding="utf-8") as fh:
        meta = json.load(fh)

    out_dir = os.path.join(work, "out", fixture, filter_key)
    run = s.generate(fixture, filter_key, out_dir)
    s.check(cid + "generator.ran", run.returncode == 0, (run.stderr.strip().splitlines() or ["no message"])[-1])
    if run.returncode != 0:
        return
    # ----- preview -----
    pv = read_preview(os.path.join(out_dir, "preview.html"))
    current = [l for l in pv.links if l["current"]]
    s.same(cid + "preview.filter", (pv.by_id.get("active-filter"), [squash(l["text"]) for l in current]),
           (exp_filter, [f["name"]]))
    s.same(cid + "preview.filter_scope", (pv.by_id.get("filter-scope"),
                                          [squash(c.get("card-scope", "")) for c in pv.cards.values()]),
           (f["header_scope"], [f["card_scope"]] * 3))
    s.check(cid + "preview.scope_says_filter_only", filter_key == "all" or
            (bool(f["header_scope"]) and "only" in f["header_scope"].lower() and "only" in f["card_scope"].lower()),
            "a filtered view must say its figures cover that filter only")
    s.same(cid + "preview.count", pv.by_id.get("claim-count"), exp_count)
    pv_cards = [squash(pv.cards.get(k, {}).get("card-value", "")) for k in ("paid", "estimate", "net")]
    s.same(cid + "preview.card_paid", pv_cards[0], exp_cards[0])
    s.same(cid + "preview.card_estimate", pv_cards[1], exp_cards[1])
    s.same(cid + "preview.card_net", pv_cards[2], exp_cards[2])
    s.same(cid + "preview.card_labels", [squash(pv.cards.get(k, {}).get("card-label", "")) for k in ("paid", "estimate", "net")],
           [settings["card_recorded_paid"], settings["card_estimated_minimum"], settings["card_net_difference"]])
    s.same(cid + "preview.unpriced_line", pv.by_id.get("unpriced-line"), exp_unpriced)
    pv_rows = [[squash(c) for c in r] for r in pv.rows]
    s.same(cid + "preview.claim_ids", [r[0] for r in pv_rows if r], exp_ids)
    bad = [i + 1 for i, (got, want) in enumerate(zip(pv_rows, exp_cells)) if got != want]
    s.comparisons += 5 * len(exp_cells)
    s.check(cid + "preview.rows", len(pv_rows) == len(exp_cells) and not bad,
            "%d rows, expected %d; first differing row %s: got %r, expected %r" % (
                len(pv_rows), len(exp_cells), bad[:1], pv_rows[bad[0] - 1] if bad else None,
                exp_cells[bad[0] - 1] if bad else None))
    s.same(cid + "preview.empty_message", pv.by_id.get("empty-message"), settings["empty_message"] if n == 0 else None)
    columns = [settings["column_claim_id"], settings["column_fill_date"], settings["column_paid"],
               settings["column_estimate"], settings["column_difference"]]
    s.same(cid + "preview.columns", [squash(h) for h in pv.headers], columns)
    s.same(cid + "preview.notes", [squash(x) for x in pv.notes],
           [settings["note_definition"], settings["note_direction"], settings["note_balance"]])
    s.same(cid + "preview.identity", (pv.by_id.get("report-title"), pv.by_id.get("pharmacy-name"),
                                      pv.by_id.get("store-label"), pv.by_id.get("report-period"),
                                      pv.by_id.get("generated-on")),
           (settings["report_title"], squash(meta["pharmacy_name"]), meta["store_label"], meta["report_period"],
            settings["footer_generated"].replace("{when}", GENERATED_ON)))
    s.check(cid + "preview.no_network_address", not [u for u in pv.urls if "//" in u or u.startswith("http")],
            "preview refers to a network address: %r" % pv.urls)
    ok, detail = reconcile(pv_cards, pv_rows, settings["not_priced"])
    s.check(cid + "preview.reconcile", ok, detail)

    # ----- PDF -----
    pdf_path = os.path.join(out_dir, "report.pdf")
    pdf = read_pdf(pdf_path, settings, set(exp_ids) | {r[0] for r in pv_rows if r})
    exp_pages = int(summary["pages"])
    s.same(cid + "pdf.pages", pdf["pages"], exp_pages)
    s.same(cid + "pdf.page_size", pdf["size"], "612 x 792 pts (letter)")
    s.check(cid + "pdf.fonts_embedded", bool(pdf["fonts"]) and all(len(x) >= 6 and x[-5] == "yes" for x in pdf["fonts"]),
            "font listing: %r" % pdf["fonts"])
    first = pdf["page_text"][0] if pdf["page_text"] else ""
    pdf_cards = cards_from_page(first, settings) or ["", "", ""]
    s.same(cid + "pdf.card_paid", pdf_cards[0], exp_cards[0])
    s.same(cid + "pdf.card_estimate", pdf_cards[1], exp_cards[1])
    s.same(cid + "pdf.card_net", pdf_cards[2], exp_cards[2])
    pdf_rows = [r for page in pdf["page_rows"] for r in page]
    got_ids = [r[0] for r in pdf_rows]
    s.same(cid + "pdf.claim_ids", got_ids, exp_ids)
    s.check(cid + "pdf.each_claim_once", sorted(got_ids) == sorted(exp_ids) and len(set(got_ids)) == len(got_ids),
            "missing %r, repeated %r, not expected %r" % (
                sorted(set(exp_ids) - set(got_ids))[:5], sorted({i for i in got_ids if got_ids.count(i) > 1})[:5],
                sorted(set(got_ids) - set(exp_ids))[:5]))
    exp_by_page = [[r["claim_id"] for r in exp_rows if int(r["page"]) == p] for p in range(1, exp_pages + 1)]
    s.same(cid + "pdf.claims_per_page", [[r[0] for r in page] for page in pdf["page_rows"]], exp_by_page)
    bad = [i + 1 for i, (got, want) in enumerate(zip(pdf_rows, exp_cells)) if got != want]
    s.comparisons += 5 * len(exp_cells)
    s.check(cid + "pdf.rows", len(pdf_rows) == len(exp_cells) and not bad,
            "%d rows, expected %d; first differing row %s: got %r, expected %r" % (
                len(pdf_rows), len(exp_cells), bad[:1], pdf_rows[bad[0] - 1] if bad else None,
                exp_cells[bad[0] - 1] if bad else None))
    ok, detail = reconcile(pdf_cards, pdf_rows, settings["not_priced"])
    s.check(cid + "pdf.reconcile", ok, detail)

    # every page carries the required items
    missing = []
    for i, text in enumerate(pdf["page_text"], start=1):
        flat = squash(text)
        need = {"report title": settings["report_title"] in flat, "active filter": exp_filter in flat,
                "pharmacy name": name_shown(text, squash(meta["pharmacy_name"])),
                "page X of Y": settings["footer_page"].replace("{page}", str(i)).replace("{pages}", str(exp_pages)) in flat,
                "generated-on": settings["footer_generated"].replace("{when}", GENERATED_ON) in flat,
                "count": exp_count in flat, "filter scope": f["header_scope"] in flat}
        for column in columns:
            need["column " + column] = column in flat
        for key in ("note_definition", "note_direction", "note_balance"):
            need[key] = settings[key] in flat
        s.comparisons += len(need)
        missing += ["page %d: %s" % (i, k) for k, v in need.items() if not v]
    s.check(cid + "pdf.every_page_items", not missing and len(pdf["page_text"]) == exp_pages, "; ".join(missing[:6]))
    labels = (settings["card_recorded_paid"], settings["card_estimated_minimum"], settings["card_net_difference"])
    flat_pages = [squash(t) for t in pdf["page_text"]]
    full_first = bool(flat_pages) and all(x in flat_pages[0] for x in labels + (
        settings["brand_line"], settings["report_period_label"] + " " + meta["report_period"], settings["detail_title"]))
    s.check(cid + "pdf.page1_full_header_and_cards", full_first and flat_pages[0].count(f["card_scope"]) >= 3,
            "page 1 lacks the full header block, the three cards or the card scope lines")
    s.check(cid + "pdf.later_pages_compact", all(not any(l in p for l in labels) and settings["detail_title_continued"] in p
                                                 and settings["report_period_label"] in p for p in flat_pages[1:]),
            "a later page repeats the cards or lacks the compact header")
    s.same(cid + "pdf.unpriced_line", (exp_unpriced in flat_pages[0]) if exp_unpriced else (unpriced_tail not in flat_pages[0]), True)
    s.same(cid + "pdf.empty_message", settings["empty_message"] in pdf["full_text"], n == 0)

    # signs, decimals, dates
    full = pdf["full_text"]
    s.check(cid + "pdf.no_signed_zero", "-$0.00" not in re.sub(r"\$0\.00[0-9]", "", full) and "+$0.00" not in full
            and not re.search(r"[+-]\$0\.00(?![0-9])", full), "a signed zero is printed")
    sign_bad = []
    for r, want in zip(pdf_rows, exp_rows):
        s.comparisons += 3
        if read_money(r[2]) is None or r[2][0] in "+-":
            sign_bad.append("%s paid %s" % (r[0], r[2]))
        if want["estimate_cents"] == "NOT_PRICED":
            if r[3] != settings["not_priced"] or r[4] != settings["not_priced"] or "$" in r[3] + r[4]:
                sign_bad.append("%s unpriced shown as %s / %s" % (r[0], r[3], r[4]))
            continue
        d = int(want["difference_cents"])
        lead = "+" if d > 0 else "-" if d < 0 else "$"
        if read_money(r[3]) is None or r[3][0] in "+-" or read_money(r[4]) is None or r[4][0] != lead:
            sign_bad.append("%s estimate %s difference %s" % (r[0], r[3], r[4]))
    net = int(summary["net_difference_cents"])
    if pdf_cards[2][:1] != ("+" if net > 0 else "-" if net < 0 else "$") or pdf_cards[0][:1] != "$" or pdf_cards[1][:1] != "$":
        sign_bad.append("cards %r" % (pdf_cards,))
    s.check(cid + "pdf.signed_amounts", not sign_bad, "; ".join(sign_bad[:4]))
    s.check(cid + "pdf.dates_print_year", all(re.fullmatch(r"[A-Z][a-z]{2} [0-9]{2}, [0-9]{4}", r[1]) for r in pdf_rows),
            "a fill date lacks the year")
    s.check(cid + "pdf.no_drug_or_patient_column", not [c for c in columns for w in BANNED_COLUMN_WORDS if w in c.lower()]
            and len(columns) == 5, "columns: %r" % columns)

    # geometry from the PDF's own word boxes
    outside, overlap, ends = [], [], {"paid": set(), "estimate": set(), "difference": set()}
    np_words = len(settings["not_priced"].split())
    for page_no, words in enumerate(pdf["words"], start=1):
        for (x0, y0, x1, y1, w) in words:
            if x0 < SHEET[0] or y0 < SHEET[1] or x1 > SHEET[2] or y1 > SHEET[3]:
                outside.append("page %d %r" % (page_no, w))
        for i, a in enumerate(words):
            for b in words[i + 1:]:
                if min(a[2], b[2]) - max(a[0], b[0]) > 0.5 and min(a[3], b[3]) - max(a[1], b[1]) > 0.5:
                    overlap.append("page %d %r over %r" % (page_no, a[4], b[4]))
        s.comparisons += len(words)
        for (x0, y0, x1, y1, w) in words:
            if w in exp_ids:
                line = sorted([o for o in words if abs(o[1] - y0) < 3.0 and o[0] > x1], key=lambda o: o[0])[3:]
                if not line:
                    continue
                ends["paid"].add(round(line[0][2], 1))
                rest = line[1:]
                est_n = 1 if MONEY.fullmatch(rest[0][4]) else np_words
                ends["estimate"].add(round(rest[est_n - 1][2], 1))
                ends["difference"].add(round(rest[-1][2], 1))
    s.check(cid + "pdf.nothing_off_sheet", not outside, "; ".join(outside[:4]))
    s.check(cid + "pdf.no_text_overlap", not overlap, "; ".join(overlap[:4]))
    spread = {k: (max(v) - min(v)) for k, v in ends.items() if v}
    s.check(cid + "pdf.amounts_right_aligned", all(v <= 0.6 for v in spread.values()) and (n == 0 or len(spread) == 3),
            "right edges differ by (points): %r" % spread)

    # preview against PDF, directly
    s.comparisons += 5 * len(pv_rows) + 5
    s.check(cid + "preview_equals_pdf", pv_rows == pdf_rows and pv_cards == pdf_cards
            and pv.by_id.get("active-filter", "?") in flat_pages[0] and pv.by_id.get("claim-count", "?") in flat_pages[0],
            "the preview and the PDF do not show the same rows, cards, filter and count")

    # a second export of the same input
    again = os.path.join(work, "out_repeat", fixture, filter_key)
    run2 = s.generate(fixture, filter_key, again)
    if run2.returncode == 0:
        info2 = tool(["pdfinfo", os.path.join(again, "report.pdf")])
        same_text = tool(["pdftotext", "-layout", os.path.join(again, "report.pdf"), "-"]) == full
        with open(os.path.join(again, "preview.html"), "rb") as a, open(os.path.join(out_dir, "preview.html"), "rb") as b:
            same_preview = a.read() == b.read()
        s.check(cid + "repeat_export_identical", same_text and same_preview and
                int(re.search(r"^Pages:\s+(\d+)", info2, re.M).group(1)) == pdf["pages"],
                "second export differs in extracted text, page count or preview")
    else:
        s.check(cid + "repeat_export_identical", False, "second export failed")

    # what was read, kept as outcome files
    with open(os.path.join(extracted, "%s.%s.preview.csv" % (fixture, filter_key)), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["cards"] + pv_cards + [pv.by_id.get("claim-count"), pv.by_id.get("active-filter")])
        w.writerows(pv_rows)
    with open(os.path.join(extracted, "%s.%s.pdf.csv" % (fixture, filter_key)), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["cards"] + pdf_cards + ["pages=%d" % pdf["pages"], "tagged=%s" % pdf["tagged"]])
        for page_no, page in enumerate(pdf["page_rows"], start=1):
            w.writerows([[page_no] + r for r in page])
        w.writerows([["font"] + x for x in pdf["fonts"]])
    with open(os.path.join(extracted, "%s.%s.pdf.txt" % (fixture, filter_key)), "w", encoding="utf-8") as fh:
        fh.write(full)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def global_checks(s, settings, work):
    root = s.root
    # G: the checker's own formatting against strings typed by hand
    with open(os.path.join(root, "expected", "display_cases.csv"), encoding="utf-8", newline="") as fh:
        wrong = []
        for row in csv.DictReader(fh):
            got = {"plain": lambda v: show_money(int(v)), "signed": lambda v: show_signed(int(v)),
                   "date": lambda v: show_date(v, settings["months"])}[row["kind"]](row["input"])
            s.comparisons += 1
            if got != row["display"]:
                wrong.append("%s %s: %r, typed %r" % (row["kind"], row["input"], got, row["display"]))
    s.check("global.checker_formatting_matches_hand_typed", not wrong, "; ".join(wrong[:3]))

    # G: fixtures and expected files are the ones frozen before the generator existed
    changed = []
    with open(os.path.join(root, "expected", "FROZEN_BEFORE_GENERATOR_SHA256.txt"), encoding="utf-8") as fh:
        for line in fh.read().splitlines()[1:]:
            digest, _, rel = line.partition("  ")
            path = os.path.join(root, rel)
            s.comparisons += 1
            if not os.path.isfile(path) or sha256(path) != digest:
                changed.append(rel)
    s.check("global.expected_and_fixtures_unchanged_since_freeze", not changed, "changed: %r" % changed[:5])

    # G: the float trap is real: binary floating point gets this fixture wrong
    trap = {}
    for filter_key in FILTERS:
        summary, rows = load_expected(root, "float_trap", filter_key)
        paid = est = net = 0.0
        for r in rows:
            if r["estimate_cents"] != "NOT_PRICED":
                p, e = float(int(r["paid_cents"])) / 100.0, float(int(r["estimate_cents"])) / 100.0
                paid, est, net = paid + p, est + e, net + (e - p)
        trap[filter_key] = (int(paid * 100) - int(summary["recorded_paid_cents"]),
                            int(est * 100) - int(summary["estimated_minimum_cents"]),
                            int(net * 100) - int(summary["net_difference_cents"]), net)
    s.check("global.float_trap_is_real", trap["all"][0] == -1 and trap["positive"][1] == -1 and trap["positive"][2] == -1
            and trap["all"][3] != 0.0 and trap["all"][3] < 0, "float results: %r" % trap)

    # G: source scan: no floating point and no network code in the generator
    hits = []
    for rel in ("generate.py", "generator/report_model.py", "generator/render_pdf.py", "generator/render_preview.py",
                "generator/pdf_writer.py"):
        with open(os.path.join(root, rel), encoding="utf-8") as fh:
            src = fh.read()
        for word in ("socket", "urllib", "http.client", "requests", "os.environ", "getenv", "dotenv", "sqlite", "psycopg"):
            if word in src:
                hits.append("%s: %s" % (rel, word))
        if rel in ("generate.py", "generator/report_model.py") and re.search(r"\bfloat\b|[^/]/[^/]|\bround\(|Decimal", src.split('"""', 2)[-1]):
            hits.append("%s: float, division or rounding" % rel)
    s.check("global.source_scan_no_float_no_network", not hits, "; ".join(hits))

    # G: fixtures exercise the sort: scrambled file order, and tied fill dates
    notes = []
    for fixture in ("mixed", "pages3", "lastpage_full"):
        _, rows = load_expected(root, fixture, "all")
        with open(os.path.join(root, "fixtures", fixture, "claims.csv"), encoding="utf-8", newline="") as fh:
            file_order = [r["claim_id"] for r in csv.DictReader(fh)]
        dates = [r["fill_date"] for r in rows]
        if file_order == [r["claim_id"] for r in rows] or len(set(dates)) == len(dates):
            notes.append(fixture)
    s.check("global.fixtures_exercise_sort_and_ties", not notes, "no scramble or no tie in: %r" % notes)

    # G: wording lives in one file: change labels there, no code edit, both outputs change
    changed_settings = dict(settings)
    edits = {"column_difference": "Gap vs. Paid (label test)", "card_estimated_minimum": "ESTIMATED FLOOR (LABEL TEST)",
             "note_definition": "Changed note for the label test.", "column_estimate": "Estimated Floor (label test)",
             "note_balance": "Changed second note for the label test."}
    changed_settings.update(edits)
    path = os.path.join(work, "label_test_settings.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(changed_settings, fh, indent=2)
    code_before = [sha256(os.path.join(root, rel)) for rel in ("generate.py", "generator/report_model.py",
                                                                "generator/render_pdf.py", "generator/render_preview.py")]
    out_dir = os.path.join(work, "label_test", "positive")
    run = s.generate("mixed", "positive", out_dir, settings_path=path)
    ok = run.returncode == 0
    detail = run.stderr.strip()[-200:]
    if ok:
        with open(os.path.join(out_dir, "preview.html"), encoding="utf-8") as fh:
            preview = squash(html_unescape(re.sub(r"<[^>]+>", " ", fh.read())))
        text = squash(tool(["pdftotext", "-layout", os.path.join(out_dir, "report.pdf"), "-"]))
        for key, new in edits.items():
            for where, body in (("preview", preview), ("PDF", text)):
                s.comparisons += 2
                if new not in body or settings[key] in body:
                    ok, detail = False, "%s: new text for %s missing or old text still shown" % (where, key)
        code_after = [sha256(os.path.join(root, rel)) for rel in ("generate.py", "generator/report_model.py",
                                                                   "generator/render_pdf.py", "generator/render_preview.py")]
        ok = ok and code_before == code_after
    s.check("global.label_change_reaches_preview_and_pdf", ok, detail)

    # G: bad input is refused, not printed
    refusals = []
    for name, body in (("bad_amount", "claim_id,fill_date,recorded_paid,estimated_minimum\nBD-0001,2026-06-01,12.5,13.00\n"),
                       ("repeated_id", "claim_id,fill_date,recorded_paid,estimated_minimum\nBD-0001,2026-06-01,12.50,13.00\n"
                                       "BD-0001,2026-06-02,1.00,2.00\n")):
        d = os.path.join(work, "refusal_inputs", name)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "claims.csv"), "w", encoding="utf-8") as fh:
            fh.write(body)
        shutil.copy(os.path.join(root, "fixtures", "mixed", "report.json"), os.path.join(d, "report.json"))
        out_dir = os.path.join(work, "refusal_out", name)
        run = s.generate(name, "all", out_dir, fixture_dir=d)
        if run.returncode != 2 or os.path.exists(os.path.join(out_dir, "report.pdf")):
            refusals.append(name)
    s.check("global.bad_input_refused", not refusals, "not refused: %r" % refusals)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    a = ap.parse_args()
    root, out = os.path.abspath(a.root), os.path.abspath(a.out)
    if os.path.exists(out) and os.listdir(out):
        print("refusing to write into a directory that is not empty: " + out, file=sys.stderr)
        return 2
    for tool_name in ("pdftotext", "pdfinfo", "pdffonts"):
        if not shutil.which(tool_name):
            print("missing tool: %s (poppler-utils)" % tool_name, file=sys.stderr)
            return 2
    work, outcomes = os.path.join(out, "work"), os.path.join(out, "outcomes")
    extracted = os.path.join(outcomes, "extracted")
    os.makedirs(extracted)
    os.makedirs(work)
    with open(os.path.join(root, "settings", "report_settings.json"), encoding="utf-8") as fh:
        settings = json.load(fh)
    s = Suite(root, out)
    global_checks(s, settings, work)
    fixtures = sorted(d for d in os.listdir(os.path.join(root, "fixtures")) if os.path.isdir(os.path.join(root, "fixtures", d)))
    for fixture in fixtures:
        for filter_key in FILTERS:
            try:
                check_case(s, fixture, filter_key, settings, work, extracted)
            except Exception as err:                      # a crash in reading is a failed check, never a pass
                s.check("%s.%s.suite_could_read_outputs" % (fixture, filter_key), False, "%s: %s" % (type(err).__name__, err))
    with open(os.path.join(outcomes, "checks.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["check", "result", "detail"])
        w.writerows(s.results)
    passed = sum(1 for r in s.results if r[1] == "PASS")
    failed = len(s.results) - passed
    lines = ["checks=%d" % len(s.results), "passed=%d" % passed, "failed=%d" % failed,
             "value_comparisons_inside_checks=%d" % s.comparisons, "cases=%d" % (len(fixtures) * len(FILTERS)),
             "generated_on=%s" % GENERATED_ON]
    with open(os.path.join(outcomes, "summary.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(os.path.join(out, "runtime.txt"), "w", encoding="utf-8") as fh:
        fh.write("python %s\n%s\n" % (sys.version.split()[0], subprocess.run(
            ["pdftotext", "-v"], capture_output=True, text=True).stderr.splitlines()[0]))
    for r in s.results:
        if r[1] == "FAIL":
            print("FAIL %s: %s" % (r[0], r[2]))
    print("SUITE: %d checks, %d passed, %d failed (%d value comparisons)" % (len(s.results), passed, failed, s.comparisons))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

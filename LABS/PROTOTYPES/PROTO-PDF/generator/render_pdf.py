"""Draws the report dictionary as a US Letter PDF. Prints text; computes no amounts.

Layout is fixed: page 1 has the full header and the three cards and holds 12 rows;
each later page has a compact header and holds 22 rows. All distances are points
from the top-left corner of the page.
"""
import os

from . import pdf_writer

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
ROW_H = 24.0
ROWS_END = 678.0
LEFT, RIGHT = 40.0, 572.0
# Column anchors: left edge for text columns, right edge for money columns.
COL_ID, COL_DATE, COL_PAID, COL_EST, COL_DIFF = 64.0, 160.0, 300.0, 440.0, 548.0
ELLIPSIS = "..."


def fit(font, text, size, max_width, min_size):
    """Shrinks the type, then shortens the text, until it fits. Returns (text, size)."""
    while size > min_size and font.width(text, size) > max_width:
        size -= 0.5
    if font.width(text, size) > max_width:
        while text and font.width(text + ELLIPSIS, size) > max_width:
            text = text[:-1].rstrip()
        text += ELLIPSIS
    return text, size


def wrap(font, text, size, max_width, max_lines):
    """Word wrap. Text that does not fit in max_lines is shortened on the last line."""
    lines, current = [], ""
    for word in text.split():
        trial = (current + " " + word).strip()
        if font.width(trial, size) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + [" ".join(lines[max_lines - 1:])]
    return [fit(font, line, size, max_width, size)[0] for line in lines]


def render(report, colours, path):
    s = report["settings"]
    c = colours
    stamp = "".join(ch for ch in report["generated_on"] if ch.isdigit())
    doc = pdf_writer.Document(s["report_title"], stamp)
    doc.add_font("F1", os.path.join(ASSETS, "fonts", "LiberationSans-Regular.ttf"), "LiberationSans")
    doc.add_font("F2", os.path.join(ASSETS, "fonts", "LiberationSans-Bold.ttf"), "LiberationSans-Bold")
    regular, bold = doc.fonts["F1"], doc.fonts["F2"]
    pages = report["pages"]
    net_colour = {"positive": c["green"], "negative": c["red"], "plain": c["navy"]}

    def filter_line(page, x, baseline, size, max_width):
        text, size = fit(bold, report["filter_text"], size, max_width, 6.5)
        page.text(x, baseline, text, "F2", size, c["header_text"])
        used = bold.width(text, size) + 6
        if report["header_scope"]:
            scope, size = fit(regular, report["header_scope"], size, max_width - used, 6.5)
            page.text(x + used, baseline, scope, "F1", size, c["header_text"])

    for index, rows in enumerate(pages):
        page = doc.page()
        page.rect(0, 0, 612, 792, fill=c["page_background"])
        page.rect(22, 22, 568, 748, fill=c["sheet"], radius=16)
        draft, draft_size = fit(bold, s["draft_marker"], 8, 200, 6)

        if index == 0:
            # Full header block.
            page.gradient_rect(LEFT, 41, RIGHT - LEFT, 165, c["header_start"], c["header_end"], radius=18)
            brand, size = fit(bold, s["brand_line"], 8, 280, 6)
            page.text(58, 64, brand, "F2", size, c["header_text"])
            page.text(554, 64, draft, "F2", draft_size, c["header_text"], align="right")
            # Placeholder mark: no logo source file was supplied.
            page.rect(58, 80, 54, 54, fill=c["sheet"], radius=9)
            top, size = fit(bold, s["logo_placeholder_top"], 10, 46, 5)
            page.text(85 - bold.width(top, size) / 2, 107, top, "F2", size, c["navy"])
            bottom, size = fit(regular, s["logo_placeholder_bottom"], 6.5, 46, 4)
            page.text(85 - regular.width(bottom, size) / 2, 118, bottom, "F1", size, c["muted_text"])
            title, size = fit(bold, s["report_title"], 22, 428, 12)
            page.text(126, 104, title, "F2", size, c["header_text"])
            one_line = "%s  |  %s" % (report["pharmacy_name"], report["store_label"])
            if regular.width(one_line, 10.5) <= 428:
                page.text(126, 122, one_line, "F1", 10.5, c["header_text"])
            else:
                y = 122
                for line in wrap(regular, report["pharmacy_name"], 10.5, 428, 2):
                    page.text(126, y, line, "F1", 10.5, c["header_text"])
                    y += 13
                page.text(126, y, fit(regular, report["store_label"], 10.5, 428, 10.5)[0], "F1", 10.5, c["header_text"])
            label, size = fit(bold, s["report_period_label"], 9.5, 150, 7)
            page.text(58, 171, label, "F2", size, c["header_text"])
            period = fit(regular, report["report_period"], 9.5, 330, 9.5)[0]
            page.text(58 + bold.width(label, size) + 6, 171, period, "F1", 9.5, c["header_text"])
            filter_line(page, 58, 188, 9.5, 496)
            # The three cards.
            card_w = (RIGHT - LEFT - 26) / 3
            for i, (_, label, value, tone) in enumerate(report["cards"]):
                x = LEFT + i * (card_w + 13)
                page.rect(x, 218, card_w, 82, fill=c["sheet"], stroke=c["rule"], radius=12)
                text, size = fit(bold, label, 7.5, card_w - 28, 5.5)
                page.text(x + 14, 238, text, "F2", size, c["muted_text"])
                text, size = fit(regular, report["card_scope"], 7.5, card_w - 28, 5.5)
                page.text(x + 14, 250, text, "F1", size, c["muted_text"])
                text, size = fit(bold, value, 20, card_w - 28, 9)
                page.text(x + 14, 282, text, "F2", size, net_colour[tone] if i == 2 else c["navy"])
            if report["unpriced_line"]:
                page.text(44, 318, fit(regular, report["unpriced_line"], 9, 520, 9)[0], "F1", 9, c["muted_text"])
            card_top, title_base, band_top, band_h = 330.0, 354.0, 366.0, 22.0
            detail_title = s["detail_title"]
        else:
            # Compact header.
            page.rect(LEFT, 41, RIGHT - LEFT, 52, fill=c["header_end"], radius=12)
            title, size = fit(bold, s["report_title"], 12, 320, 8)
            page.text(56, 60, title, "F2", size, c["header_text"])
            page.text(556, 60, draft, "F2", draft_size, c["header_text"], align="right")
            store = "  |  " + fit(regular, report["store_label"], 9, 180, 9)[0]
            name = fit(regular, report["pharmacy_name"], 9, 500 - regular.width(store, 9), 9)[0]
            page.text(56, 74, name + store, "F1", 9, c["header_text"])
            period = fit(regular, "%s %s" % (s["report_period_label"], report["report_period"]), 8.5, 220, 6.5)
            page.text(556, 87, period[0], "F1", period[1], c["header_text"], align="right")
            filter_line(page, 56, 87, 8.5, 270)
            card_top, title_base, band_top, band_h = 105.0, 122.0, 128.0, 20.0
            detail_title = s["detail_title_continued"]

        # Detail card: title, count, column headers, rows, notes.
        page.rect(LEFT, card_top, RIGHT - LEFT, 734 - card_top, fill=c["sheet"], stroke=c["rule"], radius=12)
        text, size = fit(bold, detail_title, 14, 300, 9)
        page.text(58, title_base, text, "F2", size, c["navy"])
        page.text(554, title_base, fit(regular, report["count_text"], 9.5, 180, 9.5)[0], "F1", 9.5,
                  c["muted_text"], align="right")
        page.rect(52, band_top, 508, band_h, fill=c["table_band"], radius=5)
        head_base = band_top + band_h / 2 + 3
        widths = (COL_DATE - COL_ID - 8, COL_PAID - COL_DATE - 78, 70, COL_EST - COL_PAID - 12, COL_DIFF - COL_EST - 12)
        anchors = ((COL_ID, "left"), (COL_DATE, "left"), (COL_PAID, "right"), (COL_EST, "right"), (COL_DIFF, "right"))
        for label, width, (x, align) in zip(report["columns"], widths, anchors):
            text, size = fit(bold, label, 8.5, width, 6)
            page.text(x, head_base, text, "F2", size, c["navy"], align=align)
        y = band_top + band_h + 2
        if not report["rows"]:
            page.text(58, y + 30, fit(bold, s["empty_message"], 11, 480, 11)[0], "F2", 11, c["body_text"])
        for row in rows:
            base = y + 16
            page.text(COL_ID, base, row["claim_id"], "F1", 10, c["body_text"])
            page.text(COL_DATE, base, row["fill_date"], "F1", 10, c["body_text"])
            page.text(COL_PAID, base, row["paid"], "F1", 10, c["body_text"], align="right")
            if row["priced"]:
                page.text(COL_EST, base, row["estimate"], "F1", 10, c["body_text"], align="right")
                page.text(COL_DIFF, base, row["difference"], "F2", 10, c["body_text"], align="right")
            else:
                page.text(COL_EST, base, row["estimate"], "F1", 10, c["muted_text"], align="right")
                page.text(COL_DIFF, base, row["difference"], "F1", 10, c["muted_text"], align="right")
            y += ROW_H
            page.line(54, y, 558, y, c["rule"])
        assert y <= ROWS_END + 0.01, "rows ran past the table area"
        for i, note in enumerate(report["notes"]):
            font, key = (bold, "F2") if i == 0 else (regular, "F1")
            page.text(58, 696 + 13 * i, fit(font, note, 8.5, 496, 8.5)[0], key, 8.5, c["body_text"])
        # Footer on every page.
        footer = "%s  |  %s" % (report["generated_text"], s["footer_notice"])
        page.text(LEFT, 754, fit(regular, footer, 8, 400, 8)[0], "F1", 8, c["muted_text"])
        page.text(RIGHT, 754, s["footer_page"].format(page=index + 1, pages=len(pages)), "F1", 8,
                  c["muted_text"], align="right")
    return doc.save(path)

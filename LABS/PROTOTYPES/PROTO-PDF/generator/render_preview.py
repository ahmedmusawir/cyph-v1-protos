"""Writes the report dictionary as one static HTML preview file. Prints text; computes no amounts.

The preview is a screen view: one continuous table, no page breaks. It loads nothing
from the network: the style is inline and the typeface is the font file in assets/.
"""
import html
import os

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def e(text):
    return html.escape(text, quote=True)


def render(report, colours, path):
    s, c = report["settings"], colours
    fonts = os.path.relpath(os.path.join(ASSETS, "fonts"), os.path.dirname(os.path.abspath(path))).replace(os.sep, "/")
    tone = {"positive": c["green"], "negative": c["red"], "plain": c["navy"]}
    out = ["<!doctype html>", '<html lang="en"><head><meta charset="utf-8">',
           "<title>%s</title>" % e(s["report_title"]), "<style>",
           "@font-face{font-family:'Report Sans';src:url('%s/LiberationSans-Regular.ttf');font-weight:400}" % fonts,
           "@font-face{font-family:'Report Sans';src:url('%s/LiberationSans-Bold.ttf');font-weight:700}" % fonts,
           "body{margin:0;padding:22px;background:%s;font-family:'Report Sans',Arial,sans-serif;color:%s}"
           % (c["page_background"], c["body_text"]),
           ".sheet{max-width:816px;margin:0 auto;background:%s;border-radius:16px;padding:20px}" % c["sheet"],
           ".bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:14px;font-size:13px}",
           ".bar a{padding:6px 12px;border:1px solid %s;border-radius:16px;color:%s;text-decoration:none}"
           % (c["rule"], c["navy"]),
           ".bar a[aria-current]{background:%s;color:%s;font-weight:700}" % (c["navy"], c["header_text"]),
           ".bar .export{margin-left:auto;background:%s}" % c["table_band"],
           ".head{background:linear-gradient(110deg,%s,%s);color:%s;border-radius:18px;padding:22px 24px}"
           % (c["header_start"], c["header_end"], c["header_text"]),
           ".top{display:flex;justify-content:space-between;font-size:11px;font-weight:700}",
           ".id{display:flex;gap:18px;align-items:center;margin:18px 0}",
           ".logo{flex:none;width:72px;height:72px;border-radius:12px;background:%s;color:%s;display:flex;"
           "flex-direction:column;align-items:center;justify-content:center;font-weight:700;font-size:13px}"
           % (c["sheet"], c["navy"]),
           ".logo small{font-weight:400;font-size:9px;color:%s}" % c["muted_text"],
           "h1{margin:0 0 6px;font-size:29px}", ".who{font-size:14px;overflow-wrap:anywhere}",
           ".meta{font-size:13px;margin-top:4px}",
           ".cards{display:flex;gap:16px;margin:16px 0 8px}",
           ".card{flex:1;min-width:0;border:1px solid %s;border-radius:12px;padding:16px 18px}" % c["rule"],
           ".card-label{font-size:10px;font-weight:700;color:%s}" % c["muted_text"],
           ".card-scope{font-size:10px;color:%s;margin-top:3px}" % c["muted_text"],
           ".card-value{font-size:26px;font-weight:700;color:%s;margin-top:10px;overflow-wrap:anywhere}" % c["navy"],
           "#unpriced-line{font-size:12px;color:%s;margin:0 4px 10px;min-height:14px}" % c["muted_text"],
           ".detail{border:1px solid %s;border-radius:12px;padding:18px 22px}" % c["rule"],
           ".dh{display:flex;justify-content:space-between;align-items:baseline}",
           "h2{margin:0;font-size:19px;color:%s}" % c["navy"], "#claim-count{font-size:13px;color:%s}" % c["muted_text"],
           "table{width:100%;border-collapse:collapse;margin-top:12px;font-size:13px}",
           "th{background:%s;color:%s;font-size:11px;padding:8px 10px;text-align:left}" % (c["table_band"], c["navy"]),
           "td{padding:8px 10px;border-bottom:1px solid %s}" % c["rule"],
           ".r{text-align:right}", "td.diff{font-weight:700}", "td.np{font-weight:400;color:%s}" % c["muted_text"],
           "#empty-message{font-weight:700;margin:22px 0}", ".note{font-size:11px;margin:4px 0}",
           ".note:first-of-type{font-weight:700;margin-top:16px}",
           ".foot{font-size:11px;color:%s;margin-top:14px}" % c["muted_text"],
           "</style></head><body><div class=\"sheet\">"]
    out.append('<div class="bar"><span id="preview-banner">%s</span>' % e(s["preview_banner"]))
    for key in ("all", "positive", "negative"):
        current = ' aria-current="page"' if key == report["filter_key"] else ""
        out.append('<a class="filter-link" href="../%s/preview.html"%s>%s</a>' % (key, current, e(s["filters"][key]["name"])))
    out.append('<a class="export" id="export-link" href="report.pdf">%s</a></div>' % e(s["preview_export_link"]))
    out.append('<div class="head"><div class="top"><span id="brand-line">%s</span><span id="draft-marker">%s</span></div>'
               % (e(s["brand_line"]), e(s["draft_marker"])))
    out.append('<div class="id"><div class="logo"><span>%s</span><small>%s</small></div><div>'
               % (e(s["logo_placeholder_top"]), e(s["logo_placeholder_bottom"])))
    out.append('<h1 id="report-title">%s</h1>' % e(s["report_title"]))
    out.append('<div class="who"><span id="pharmacy-name">%s</span> | <span id="store-label">%s</span></div></div></div>'
               % (e(report["pharmacy_name"]), e(report["store_label"])))
    out.append('<div class="meta"><b>%s</b> <span id="report-period">%s</span></div>'
               % (e(s["report_period_label"]), e(report["report_period"])))
    out.append('<div class="meta"><b id="active-filter">%s</b> <span id="filter-scope">%s</span></div></div>'
               % (e(report["filter_text"]), e(report["header_scope"])))
    out.append('<div class="cards">')
    for key, label, value, kind in report["cards"]:
        style = ' style="color:%s"' % tone[kind] if key == "net" else ""
        out.append('<div class="card" data-card="%s"><div class="card-label">%s</div><div class="card-scope">%s</div>'
                   '<div class="card-value"%s>%s</div></div>' % (key, e(label), e(report["card_scope"]), style, e(value)))
    out.append('</div><div id="unpriced-line">%s</div>' % e(report["unpriced_line"]))
    out.append('<div class="detail"><div class="dh"><h2 id="detail-title">%s</h2><span id="claim-count">%s</span></div>'
               % (e(s["detail_title"]), e(report["count_text"])))
    out.append('<table id="claims"><thead><tr>')
    for i, label in enumerate(report["columns"]):
        out.append('<th%s>%s</th>' % (' class="r"' if i >= 2 else "", e(label)))
    out.append("</tr></thead><tbody>")
    for row in report["rows"]:
        np = "" if row["priced"] else " np"
        out.append('<tr><td>%s</td><td>%s</td><td class="r">%s</td><td class="r%s">%s</td><td class="r diff%s">%s</td></tr>'
                   % (e(row["claim_id"]), e(row["fill_date"]), e(row["paid"]), np, e(row["estimate"]), np, e(row["difference"])))
    out.append("</tbody></table>")
    if not report["rows"]:
        out.append('<div id="empty-message">%s</div>' % e(s["empty_message"]))
    for note in report["notes"]:
        out.append('<p class="note">%s</p>' % e(note))
    out.append('</div><div class="foot"><span id="generated-on">%s</span> | <span id="footer-notice">%s</span></div>'
               % (e(report["generated_text"]), e(s["footer_notice"])))
    out.append("</div></body></html>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")

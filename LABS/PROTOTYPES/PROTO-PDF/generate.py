#!/usr/bin/env python3
"""PROTO-PDF generator: one fixture and one filter in, a preview file and a PDF out.

  python3 -I generate.py --fixture fixtures/mixed --filter positive \
      --generated-on "2026-12-09 15:00 UTC" --out /some/dir/positive

Writes <out>/preview.html and <out>/report.pdf from the same selected rows.
The preview's filter links point at ../all, ../positive and ../negative, so put the
three filters of one fixture in sibling directories with those names.
Local files only. No database, no network, no environment file, no clock:
the generated-on time is whatever the caller supplies.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from generator import render_pdf, render_preview, report_model  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fixture", required=True, help="directory holding claims.csv and report.json")
    ap.add_argument("--filter", required=True, choices=report_model.FILTERS)
    ap.add_argument("--generated-on", required=True, help="'YYYY-MM-DD HH:MM UTC', printed as given")
    ap.add_argument("--out", required=True, help="output directory (created if missing)")
    ap.add_argument("--settings", default=os.path.join(HERE, "settings", "report_settings.json"))
    a = ap.parse_args()
    with open(a.settings, encoding="utf-8") as fh:
        settings = json.load(fh)
    with open(os.path.join(HERE, "assets", "brand_colors.json"), encoding="utf-8") as fh:
        colours = json.load(fh)
    try:
        report = report_model.build(a.fixture, a.filter, settings, a.generated_on)
    except report_model.InputError as err:
        print("INPUT REFUSED: %s" % err, file=sys.stderr)
        return 2
    os.makedirs(a.out, exist_ok=True)
    render_preview.render(report, colours, os.path.join(a.out, "preview.html"))
    pages = render_pdf.render(report, colours, os.path.join(a.out, "report.pdf"))
    print("%s %s: %s, %d page(s)" % (os.path.basename(os.path.normpath(a.fixture)), a.filter, report["count_text"], pages))
    return 0


if __name__ == "__main__":
    sys.exit(main())

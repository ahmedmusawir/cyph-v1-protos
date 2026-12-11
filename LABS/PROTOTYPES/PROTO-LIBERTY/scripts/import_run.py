#!/usr/bin/env python3
"""Runs one import for one store against the simulated feed.
Usage: import_run.py --store A|B --start YYYY-MM-DD --end YYYY-MM-DD --feed http://127.0.0.1:PORT
                     [--page-size N] [--resume] [--fault kill_mid_page@P|kill_after_store@P|db_error@P]
Exit code: 0 succeeded, 10 incomplete, 11 refused for location, 12 a database error stopped the run,
4 the feed address was refused, 13 anything else. It never ends in a traceback."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plb import feed_client, importer  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--store", required=True, choices=("A", "B"))
ap.add_argument("--start", required=True)
ap.add_argument("--end", required=True)
ap.add_argument("--feed", required=True)
ap.add_argument("--page-size", type=int, default=3)
ap.add_argument("--resume", action="store_true")
ap.add_argument("--fault")
a = ap.parse_args()
try:
    out = importer.run(importer.load_pair(a.store), importer.load_account(), a.feed, a.start, a.end, a.page_size,
                       resume=a.resume, fault=a.fault)
except feed_client.FeedRefused as e:
    print("REFUSED: %s" % e)
    sys.exit(4)
except Exception as e:                      # the kind of failure only; its text could hold a row value
    print("IMPORTER STOPPED: unexpected %s" % type(e).__name__)
    sys.exit(13)
sys.exit({"succeeded": 0, "incomplete": 10, "refused_location": 11, "database_error": 12}[out["status"]])

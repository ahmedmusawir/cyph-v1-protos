#!/usr/bin/env python3
"""Controls: prove the suite can fail. Each one runs on a temporary COPY of the module.

  0  wrong expectation   one expected total changed by a cent
  1  planted defect      cards computed from all rows while the table is filtered
  2  planted defect      a zero balance let into Positive
  3a planted defect      the sign flipped in the one difference rule
  3b planted defect      the sign flipped AND the generator's own reconciliation
                         self-check flipped with it, so only the suite can catch it

A control passes when the suite FAILS on every named check. The real module is
never edited; its file hashes are compared before and after.

  python3 -I scripts/run_controls.py --out /some/new/dir
"""
import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPIED = ("generate.py", "generator", "scripts", "settings", "assets", "fixtures", "expected")
MODEL = "generator/report_model.py"

CONTROLS = [
    ("0_wrong_expectation", "an expected total changed by one cent (4616 -> 4617)",
     [("expected/mixed.positive.summary.txt", "net_difference_cents=4616", "net_difference_cents=4617")],
     ["mixed.positive.preview.card_net", "mixed.positive.pdf.card_net",
      "global.expected_and_fixtures_unchanged_since_freeze"]),
    ("1_cards_from_all_rows", "cards computed from all rows while the table is filtered",
     [(MODEL, 'card_rows = [c for c in selected if c["estimate"] is not None]',
       'card_rows = [c for c in claims if c["estimate"] is not None]')],
     ["mixed.positive.preview.card_paid", "mixed.positive.preview.card_estimate", "mixed.positive.preview.card_net",
      "mixed.positive.pdf.card_paid", "mixed.positive.pdf.card_estimate", "mixed.positive.pdf.card_net",
      "mixed.positive.preview.reconcile", "mixed.positive.pdf.reconcile", "mixed.negative.pdf.reconcile"]),
    ("2_zero_in_positive", "a zero balance let into Positive",
     [(MODEL, "difference(c) is not None and difference(c) > 0]", "difference(c) is not None and difference(c) >= 0]")],
     ["mixed.positive.preview.claim_ids", "mixed.positive.pdf.claim_ids", "mixed.positive.preview.count",
      "mixed.positive.pdf.each_claim_once", "mixed.positive.pdf.rows", "float_trap.positive.pdf.claim_ids",
      "none_positive.positive.pdf.empty_message"]),
    ("3a_sign_flipped", "the sign flipped in the difference rule; the generator's self-check left in place",
     [(MODEL, 'return claim["estimate"] - claim["paid"]', 'return claim["paid"] - claim["estimate"]')],
     ["mixed.all.generator.ran", "mixed.positive.generator.ran", "mixed.negative.generator.ran"]),
    ("3b_sign_flipped_self_check_too", "the sign flipped, and the generator's self-check flipped to agree with it",
     [(MODEL, 'return claim["estimate"] - claim["paid"]', 'return claim["paid"] - claim["estimate"]'),
      (MODEL, "if net != estimate_total - paid_total:", "if net != paid_total - estimate_total:")],
     ["mixed.all.preview.rows", "mixed.all.pdf.rows", "mixed.all.preview.card_net", "mixed.all.pdf.card_net",
      "mixed.all.pdf.reconcile", "mixed.all.pdf.signed_amounts", "mixed.positive.pdf.claim_ids",
      "mixed.negative.pdf.claim_ids", "stress.all.pdf.rows"]),
]


def tree_hash(root):
    h = hashlib.sha256()
    for name in COPIED:
        path = os.path.join(root, name)
        files = [path] if os.path.isfile(path) else sorted(
            os.path.join(d, f) for d, _, fs in os.walk(path) for f in fs if "__pycache__" not in d)
        for f in files:
            h.update(os.path.relpath(f, root).encode())
            with open(f, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    before = tree_hash(ROOT)
    all_ok = True
    for name, what, edits, named in CONTROLS:
        with tempfile.TemporaryDirectory(prefix="proto_pdf_control_") as tmp:
            copy = os.path.join(tmp, "module")
            os.makedirs(copy)
            for item in COPIED:
                src = os.path.join(ROOT, item)
                if os.path.isdir(src):
                    shutil.copytree(src, os.path.join(copy, item), ignore=shutil.ignore_patterns("__pycache__"))
                else:
                    shutil.copy(src, os.path.join(copy, item))
            for rel, old, new in edits:
                path = os.path.join(copy, rel)
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
                if text.count(old) != 1:
                    print("CONTROL %s: the line to change was not found exactly once in %s" % (name, rel))
                    return 2
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text.replace(old, new))
            run = subprocess.run([sys.executable, "-I", os.path.join(copy, "scripts", "run_suite.py"),
                                  "--out", os.path.join(tmp, "run")], capture_output=True, text=True)
            with open(os.path.join(tmp, "run", "outcomes", "checks.csv"), encoding="utf-8", newline="") as fh:
                results = {r["check"]: r for r in csv.DictReader(fh)}
        failed = sorted(k for k, r in results.items() if r["result"] == "FAIL")
        caught = [k for k in named if results.get(k, {}).get("result") == "FAIL"]
        ok = run.returncode == 1 and len(caught) == len(named)
        all_ok = all_ok and ok
        with open(os.path.join(out, "control_%s.log" % name), "w", encoding="utf-8") as fh:
            fh.write("control: %s\nwhat was planted: %s\n" % (name, what))
            for rel, old, new in edits:
                fh.write("file: %s\n  was: %s\n  now: %s\n" % (rel, old, new))
            fh.write("suite exit code: %d (1 = failed, as it should)\n" % run.returncode)
            fh.write("checks: %d, failed: %d\n" % (len(results), len(failed)))
            fh.write("named checks (each must FAIL):\n")
            for k in named:
                r = results.get(k, {"result": "ABSENT", "detail": ""})
                fh.write("  %s  %s  %s\n" % (r["result"], k, r["detail"]))
            fh.write("all failed checks:\n")
            for k in failed:
                fh.write("  %s\n" % k)
            fh.write("CONTROL RESULT: %s\n" % ("CAUGHT" if ok else "NOT CAUGHT"))
        print("control %s: suite failed %d of %d checks; named caught %d of %d -> %s" % (
            name, len(failed), len(results), len(caught), len(named), "CAUGHT" if ok else "NOT CAUGHT"))
    unchanged = tree_hash(ROOT) == before
    print("real module files unchanged by the controls: %s" % ("yes" if unchanged else "NO"))
    with open(os.path.join(out, "controls_summary.txt"), "w", encoding="utf-8") as fh:
        fh.write("controls=%d\nall_caught=%s\nreal_module_unchanged=%s\n" % (
            len(CONTROLS), "yes" if all_ok else "no", "yes" if unchanged else "no"))
    return 0 if all_ok and unchanged else 1


if __name__ == "__main__":
    sys.exit(main())

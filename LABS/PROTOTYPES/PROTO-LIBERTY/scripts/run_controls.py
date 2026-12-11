#!/usr/bin/env python3
"""Controls (L-22). Each must make the suite FAIL on the checks named for it,
judged from rows read back from the database.

  0  a wrong expectation: one expected value is changed in a temporary copy of
     the expected results; the real outcome files are graded against it
  1  the claim key loses the store      2  progress is recorded before the page is stored
  3  replay inserts duplicates          4  the read barrier between stores is removed
Rework (QA Lead verdict of 2026-12-10):
  0R a wrong expectation in the rework part
  5  the ownership check is removed (required by RW-1)
  6  ownership is checked for the session but not for the run
  7  a lock that any caller can take by hand is put back into the import path
  8  the length limit on the paid amount is removed
For 1 to 8 a temporary copy of the module is made, the defect is planted in the
copy, a whole campaign is run from the copy and graded against the REAL
expected results. The real files are hashed before and after.

Usage: run_controls.py OUTPUT_DIR GOOD_CAMPAIGN_DIR
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT, GOOD = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PY = [sys.executable, "-I"]


def swap(path, old, new, count=1):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if text.count(old) != count:
        raise SystemExit("planting failed: %r occurs %d times in %s, expected %d" % (old[:50], text.count(old), os.path.basename(path), count))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text.replace(old, new))


def plant_1(m):
    swap(m + "/sql/10_schema.sql", "  PRIMARY KEY (store_id, claim_id)\n", "  PRIMARY KEY (claim_id)\n")
    swap(m + "/sql/10_schema.sql", ",\n  FOREIGN KEY (store_id, claim_id) REFERENCES plb.claim\n", "\n")
    swap(m + "/sql/20_functions.sql", "WHERE store_id = v_run.store_id AND claim_id = v_claim FOR UPDATE;", "WHERE claim_id = v_claim FOR UPDATE;")
    swap(m + "/sql/20_functions.sql", "       WHERE store_id = v_run.store_id AND claim_id = v_claim;", "       WHERE claim_id = v_claim;")


def plant_2(m):
    swap(m + "/scripts/plb/importer.py", "        s.call(\"BEGIN\")\n", "        s.call(\"select plb.record_progress(:run, :page)\", run=run_id, page=page)\n        s.call(\"BEGIN\")\n")
    swap(m + "/scripts/plb/importer.py", "            kill_self()                                   # stored and committed; progress not yet recorded\n"
         "        s.call(\"select plb.record_progress(:run, :page)\", run=run_id, page=page)\n",
         "            kill_self()                                   # stored and committed; progress not yet recorded\n")
    swap(m + "/sql/20_functions.sql", "  IF p_page <> v_run.progress_page + 1 OR p_page > v_run.last_stored_page THEN", "  IF p_page <> v_run.progress_page + 1 THEN")
    swap(m + "/sql/10_schema.sql", "  CONSTRAINT run_progress_not_ahead CHECK (progress_page <= last_stored_page),", "")
    swap(m + "/sql/20_functions.sql", "  IF p_page < v_run.start_page OR (p_page <> v_run.last_stored_page + 1 AND p_page <> v_run.last_stored_page) THEN",
         "  IF p_page < v_run.start_page THEN")


def plant_3(m):
    swap(m + "/sql/10_schema.sql", "  updated_at   timestamptz NOT NULL,\n  PRIMARY KEY (store_id, claim_id)\n", "  updated_at   timestamptz NOT NULL\n")
    swap(m + "/sql/10_schema.sql", ",\n  FOREIGN KEY (store_id, claim_id) REFERENCES plb.claim\n", "\n")
    swap(m + "/sql/20_functions.sql", "        IF NOT FOUND THEN\n          INSERT INTO plb.claim (", "        IF true THEN\n          INSERT INTO plb.claim (")


def plant_4(m):
    swap(m + "/sql/10_schema.sql", "FOR SELECT USING (store_id = plb.my_store());", "FOR SELECT USING (true);", count=4)


MINE = ("$$ SELECT EXISTS (SELECT 1 FROM plb.run_session s WHERE s.run_id = p_run AND s.backend_pid = pg_backend_pid()\n"
        "                  AND s.backend_start = plb.my_session_start()) $$;")


def plant_5(m):
    swap(m + "/sql/20_functions.sql", MINE, "$$ SELECT true $$;")


def plant_6(m):
    swap(m + "/sql/20_functions.sql", MINE, MINE.replace("s.run_id = p_run AND ", ""))


def plant_7(m):
    with open(m + "/sql/20_functions.sql", encoding="utf-8") as fh:
        n = fh.read().count("FOR NO KEY UPDATE;")
    if n != 2:
        raise SystemExit("planting failed: the store lock occurs %d times, expected 2" % n)
    swap(m + "/sql/20_functions.sql", "  PERFORM 1 FROM plb.store WHERE store_id = v_store FOR NO KEY UPDATE;",
         "  PERFORM pg_advisory_xact_lock(8, v_store);")
    swap(m + "/sql/20_functions.sql", "  PERFORM 1 FROM plb.store WHERE store_id = v_run.store_id FOR NO KEY UPDATE;",
         "  PERFORM pg_advisory_xact_lock(8, v_run.store_id);")


def plant_8(m):
    swap(m + "/sql/20_functions.sql", "IF t IS NULL OR char_length(t) > 16 OR t !~", "IF t IS NULL OR t !~")


CONTROLS = [
    ("1", "the claim key loses the store", plant_1, ["stage_02/A.claims", "stage_02/B.claims"]),
    ("2", "progress is recorded before the page is stored", plant_2, ["stage_23/A.claims", "stage_31/B.claims", "stage_23/A.runs"]),
    ("3", "replay inserts duplicates", plant_3, ["stage_03/A.claims", "stage_04/B.claims"]),
    ("4", "the read barrier between stores is removed", plant_4, ["isolation/read.a.claim.list_other_store", "isolation/read.b.claim.list_other_store",
                                                                    "isolation/read.a.claim.other_store_by_identifier", "isolation/read.b.import_run.count_other_store",
                                                                    "isolation/read.a.claim_history.count_other_store", "isolation/read.a.rejected_row.count_other_store",
                                                                    "stage_02/A.claims"]),
    ("5", "the ownership check is removed", plant_5, ["rw/attack/a.importer.hand_lock_then_store_page", "rw/attack/a.importer.hand_lock_then_record_progress",
                                                       "rw/attack/a.importer.hand_lock_then_close_run", "rw/stage_77/B.claims", "rw/stage_77/B.runs",
                                                       "isolation/run.A.store_page_from_another_session", "isolation/run.B.close_run_from_another_session"]),
    ("6", "ownership is checked for the session but not for the run", plant_6, [
        "rw/attack/b.importer_with_own_run_for_A.hand_lock_then_store_page", "rw/attack/b.importer_with_own_run_for_A.hand_lock_then_close_run",
        "rw/stage_77/B.claims", "rw/stage_77/B.runs"]),
    ("7", "a lock that any caller can take by hand is put back into the import path", plant_7, [
        "rw/attack/c.importer_holds_locks_and_an_uncommitted_page_for_A.store_B_import", "rw/attack/c.reader_a_holds_locks.store_B_import",
        "rw/importer_exit/stage_79", "rw/stage_79/B.runs"]),
    ("8", "the length limit on the paid amount is removed", plant_8, ["rw/stage_64/A.rejected", "rw/stage_64/A.claims", "rw/stage_66/B.rejected"]),
]


def real_hashes():
    h = hashlib.sha256()
    for sub in ("sql", "scripts", "fixtures", "expected"):
        for root, dirs, files in sorted(os.walk(os.path.join(ROOT, sub))):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for f in sorted(files):
                with open(os.path.join(root, f), "rb") as fh:
                    h.update(os.path.relpath(os.path.join(root, f), ROOT).encode() + b"\0" + fh.read())
    return h.hexdigest()


def grade(expected, actual, campaign, log_path):
    p = subprocess.run(PY + [os.path.join(HERE, "check_expectations.py"), expected, actual, campaign], capture_output=True, text=True)
    with open(log_path, "w") as fh:
        fh.write(p.stdout + p.stderr)
    lines = p.stdout.splitlines()
    failed = {}
    for i, line in enumerate(lines):
        if line.startswith("FAIL "):
            failed[line[5:]] = lines[i + 1].strip() if i + 1 < len(lines) and lines[i + 1].startswith("     ") else ""
    return p.returncode, failed, [l for l in lines if l.startswith("checks:")]


def verdict(label, title, rc, failed, summary, required, log):
    by_data = [n for n in required if n in failed and "missing file" not in failed[n] and failed[n]]
    caught = rc != 0 and len(by_data) == len(required)
    log.append("")
    log.append("CONTROL %s: %s" % (label, title))
    log.append("  suite exit code %d; %s" % (rc, summary[-1] if summary else "no summary line"))
    for n in required:
        log.append("  named check %-52s %s" % (n, ("FAILED: " + failed[n][:150]) if n in failed else "did NOT fail"))
    log.append("CONTROL-%s: %s" % (label, "CAUGHT" if caught else "NOT CAUGHT"))
    return caught


def main():
    if os.path.exists(OUT):
        raise SystemExit("REFUSED: %s already exists" % OUT)
    os.makedirs(OUT)
    before, log, all_caught = real_hashes(), [], True
    # Control 0: a wrong expectation.
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(ROOT, "expected"), tmp + "/expected")
        swap(tmp + "/expected/stage_07/A.claims.csv", "2112702-00,2025-01-05,00378395105,2.5,10,", "2112702-00,2025-01-05,00378395105,2.5,11,")
        rc, failed, summary = grade(tmp + "/expected", os.path.join(GOOD, "actual"), GOOD, os.path.join(OUT, "control_0_check.txt"))
        all_caught &= verdict("0", "a wrong expectation (corrected paid amount expected as 11 cents, not 10)", rc, failed, summary, ["stage_07/A.claims"], log)
        swap(tmp + "/expected/stage_07/A.claims.csv", "2112702-00,2025-01-05,00378395105,2.5,11,", "2112702-00,2025-01-05,00378395105,2.5,10,")
        swap(tmp + "/expected/rw/stage_72/A.claims.csv", "8500007-00,2027-02-20,00093015001,36,1600,", "8500007-00,2027-02-20,00093015001,36,1601,")
        rc, failed, summary = grade(tmp + "/expected", os.path.join(GOOD, "actual"), GOOD, os.path.join(OUT, "control_0R_check.txt"))
        all_caught &= verdict("0R", "a wrong expectation in the rework part (the claim found by the next full run expected as 1601 cents, not 1600)",
                              rc, failed, summary, ["rw/stage_72/A.claims"], log) and len(failed) == 1
    for label, title, plant, required in CONTROLS:
        with tempfile.TemporaryDirectory() as tmp:
            copy = tmp + "/module"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("evidence", "__pycache__", "QA_RECORDS", "*.md"))
            plant(copy)
            camp = os.path.join(OUT, "control_%s_campaign" % label)
            p = subprocess.run(PY + [os.path.join(HERE, "run_campaign.py"), camp, "--module", copy], capture_output=True, text=True)
            with open(os.path.join(OUT, "control_%s_campaign_output.txt" % label), "w") as fh:
                fh.write(p.stdout + p.stderr)
            rc, failed, summary = grade(os.path.join(ROOT, "expected"), os.path.join(camp, "actual"), camp, os.path.join(OUT, "control_%s_check.txt" % label))
            ok = verdict(label, title + " (campaign exit code %d)" % p.returncode, rc, failed, summary, required, log)
            if label in "5678":                 # the rework controls must also run to their end: caught by named checks, not by a crash
                ended = p.returncode == 0 and "campaign finished" in p.stdout
                log.insert(len(log) - 1, "  the campaign ran to its end without crashing: %s" % ("yes" if ended else "NO"))
                if ok and not ended:
                    log[-1] = "CONTROL-%s: NOT CAUGHT (the campaign crashed)" % label
                ok = ok and ended
            all_caught &= ok
            shutil.rmtree(os.path.join(camp, "actual"), ignore_errors=True)     # the defective outcome files are not kept; the check log is
    restored = real_hashes() == before
    log.append("")
    log.append("REAL FILES UNCHANGED (sql, scripts, fixtures, expected hashed before and after): %s" % ("yes" if restored else "NO"))
    log.append("CONTROLS: %s" % ("ALL CAUGHT" if all_caught and restored else "FAILED"))
    with open(os.path.join(OUT, "controls.log"), "w") as fh:
        fh.write("\n".join(log) + "\n")
    print("\n".join(log))
    sys.exit(0 if all_caught and restored else 1)


if __name__ == "__main__":
    main()

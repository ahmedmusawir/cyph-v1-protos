#!/usr/bin/env python3
"""One campaign: from an EMPTY database, every stage of fixtures/stages.tsv, the
isolation and privilege checks, and five two-at-once trials. Then, in the same
database, the REWORK part (QA Lead verdict of 2026-12-10): every stage of
fixtures/stages_rw.tsv, with the attack checks on run ownership and on blocking
(RW-1), the rows that cannot be stored (RW-2) and the claim dropped on a
restart (RW-3). After every stage the stored rows are read back, as each
store's own reader role, into outcome files. Nothing is graded here:
scripts/check_expectations.py does that.

Roles: the schema is installed once at the start as the owner (setup). After
that this script connects only as the importer and the two reader roles. The
role log it writes shows that.

Usage: run_campaign.py OUTPUT_DIR [--module DIR]
  --module  run the importer, schema and feed from another copy of the module
            (the controls use a temporary copy with a planted defect)
"""
import csv
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
OUT = os.path.abspath(ARGS[0])
MODULE = os.path.abspath(ARGS[ARGS.index("--module") + 1]) if "--module" in ARGS else os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MODULE, "scripts"))
from plb import db, feed_client  # noqa: E402

FIX = os.path.join(MODULE, "fixtures")
PY = [sys.executable, "-I"]
LAST_STAGE = 48
RW_FIRST = 64                 # the first part opens 63 runs: 48 stages and 15 runs in the five trials
MARKER = """to_char(last_changed at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')"""
TS = """to_char(%s at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')"""
RUNCOL = "case when fill_date < date '2025-01-01' then '-' else %s::text end"       # the two-at-once trials: run numbers vary
DUMPS = {
    "claims": "select claim_id, fill_date, drug_code, trim_scale(quantity) as quantity, paid_cents, " + MARKER + " as last_changed, "
              + RUNCOL % "first_run" + " as first_run, " + RUNCOL % "last_run" + " as last_run from plb.claim order by claim_id collate \"C\";",
    "history": "select claim_id, fill_date, drug_code, trim_scale(quantity) as quantity, paid_cents, " + MARKER + " as last_changed, "
               "stored_by_run, replaced_by_run from plb.claim_history order by history_id;",
    "runs": "select run_id, window_start, window_end, start_page, resumed_run, pages_stored, last_stored_page, progress_page, received, "
            "inserted, updated, unchanged, rejected, stale, (select string_agg(key || '=' || value, ';' order by key collate \"C\") "
            "from jsonb_each_text(unknown_fields)) as unknown_fields, reached_last_page, status, end_reason "
            "from plb.import_run where run_id <= %d order by run_id;" % LAST_STAGE,
    "rejected": "select run_id, page_no, row_no, claim_id, reason, field_name, raw_text from plb.rejected_row where run_id <= %d order by reject_id;" % LAST_STAGE,
    # times are not in the expected results; they are compared between the two campaigns, and used for the 'last updated' check
    "times": "select 'claim' as what, claim_id as id, " + TS % "updated_at" + " as t1, '' as t2, fingerprint from plb.claim where fill_date >= date '2025-01-01' "
             "union all select 'run', run_id::text, " + TS % "started_at" + ", coalesce(" + TS % "ended_at" + ", ''), '' from plb.import_run where run_id <= %d "
             "order by 1, 2;" % LAST_STAGE,
}


def say(text):
    print(text, flush=True)
    with open(os.path.join(OUT, "campaign.log"), "a") as fh:
        fh.write(text + "\n")


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


# The rework part reads back only what the rework stages wrote: claims filled in 2027, runs from 64 on.
RW_DUMPS = {
    "claims": "select claim_id, fill_date, drug_code, trim_scale(quantity) as quantity, paid_cents, " + MARKER + " as last_changed, "
              "first_run, last_run from plb.claim where fill_date >= date '2027-01-01' order by claim_id collate \"C\";",
    "history": "select claim_id, fill_date, drug_code, trim_scale(quantity) as quantity, paid_cents, " + MARKER + " as last_changed, "
               "stored_by_run, replaced_by_run from plb.claim_history where replaced_by_run >= %d order by history_id;" % RW_FIRST,
    "runs": DUMPS["runs"].replace("run_id <= %d" % LAST_STAGE, "run_id >= %d" % RW_FIRST),
    "rejected": DUMPS["rejected"].replace("run_id <= %d" % LAST_STAGE, "run_id >= %d" % RW_FIRST),
    "times": "select 'claim' as what, claim_id as id, " + TS % "updated_at" + " as t1, '' as t2, fingerprint from plb.claim where fill_date >= date '2027-01-01' "
             "union all select 'run', run_id::text, " + TS % "started_at" + ", coalesce(" + TS % "ended_at" + ", ''), '' from plb.import_run where run_id >= %d "
             "order by 1, 2;" % RW_FIRST,
}


def dump(name, dumps=DUMPS):
    """Reads back both stores' rows, each as its own reader role, exactly as psql writes them."""
    d = os.path.join(OUT, "actual", name)
    os.makedirs(d, exist_ok=True)
    for label, role in (("A", "reader_a"), ("B", "reader_b")):
        reader = db.connect(role, "plb-readback")
        for what, sql in dumps.items():
            p = subprocess.run(reader.argv + ["-v", "ON_ERROR_STOP=1", "--csv", "-f", "-"], input=sql, capture_output=True, text=True, env=reader.env)
            if p.returncode != 0:
                raise SystemExit("read-back failed: " + p.stderr.strip().splitlines()[0])
            with open(os.path.join(d, "%s.%s.csv" % (label, what)), "w", encoding="utf-8") as fh:
                fh.write(p.stdout)


class Feed:
    def __init__(self):
        self.port_file = os.path.join(OUT, "feed.port")
        self.proc = subprocess.Popen(PY + [os.path.join(MODULE, "scripts", "feed_sim.py"), FIX, self.port_file, os.path.join(OUT, "feed.log")])
        for _ in range(100):
            if os.path.exists(self.port_file) and open(self.port_file).read().strip():
                break
            time.sleep(0.05)
        self.url = "http://127.0.0.1:%s" % open(self.port_file).read().strip()
        feed_client.validate_address(self.url)

    def instruct(self, dataset, faults=()):
        body = json.dumps({"dataset": dataset, "faults": list(faults)}).encode()
        urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
            urllib.request.Request(self.url + "/_control", data=body, method="POST"), timeout=10).read()

    def stop(self):
        self.proc.terminate()
        self.proc.wait(timeout=10)


def importer_cmd(store, start, end, feed, page_size, resume=False, fault=None):
    cmd = PY + [os.path.join(MODULE, "scripts", "import_run.py"), "--store", store, "--start", start, "--end", end,
                "--feed", feed, "--page-size", str(page_size)]
    return cmd + (["--resume"] if resume else []) + (["--fault", fault] if fault else [])


PAIR = {}
with open(os.path.join(FIX, "stores.csv"), encoding="utf-8", newline="") as _fh:
    for _r in csv.DictReader(_fh):
        PAIR[_r["label"][-2]] = (_r["customer_key"], _r["npi"], _r["store_id"])
OPEN = "select plb.open_run(:'k', :'n', :'s'::date, :'e'::date, false)"
GOOD_ROW = {"claim_id": "PROBE-NEVER-STORED-00", "fill_date": "2026-07-02", "drug_code": "00000000001", "quantity": "1", "paid": "1.00",
            "last_changed": "2026-07-03T09:00:00Z"}
RESULTS = []


def record(check, got):
    RESULTS.append([check, got])


def attempt(check, fn):
    """Runs one attempt that should be refused; records the SQLSTATE (and the PLB code) or what happened instead."""
    try:
        fn()
        record(check, "NOT REFUSED")
    except db.DbError as e:
        code = e.message.split()[0] if e.sqlstate == "P0001" else ""
        record(check, (e.sqlstate + " " + code).strip())


def run_probe(me, start, end):
    """Stages 47 and 48: a run is opened and closed here, with the function-path attempts in between (Addendum 01, Q4)."""
    other = "B" if me == "A" else "A"
    key, npi, _ = PAIR[me]
    s1 = db.connect("importer", "plb-isolation").session()
    s2 = db.connect("importer", "plb-isolation").session()
    run = json.loads(s1.call(OPEN, k=key, n=npi, s=start, e=end)[0])["run_id"]
    row = json.dumps([dict(GOOD_ROW, location_npi=npi)])
    page = "select plb.store_page(:run, :page, :'rows'::json, '{}'::jsonb)"
    attempt("run.%s.second_run_in_same_session" % me, lambda: s1.call(OPEN, k=key, n=npi, s=start, e=end))
    attempt("run.%s.store_page_from_another_session" % me, lambda: s2.call(page, run=run, page=1, rows=row))
    attempt("run.%s.record_progress_from_another_session" % me, lambda: s2.call("select plb.record_progress(:run, 1)", run=run))
    attempt("run.%s.close_run_from_another_session" % me, lambda: s2.call("select plb.close_run(:run, false, 'stopped before the last page')", run=run))
    attempt("run.%s.progress_for_a_page_not_stored" % me, lambda: s1.call("select plb.record_progress(:run, 1)", run=run))
    attempt("run.%s.page_out_of_order" % me, lambda: s1.call(page, run=run, page=5, rows=row))
    attempt("run.%s.store_page_on_other_stores_finished_run" % me, lambda: s1.call(page, run=1 if other == "A" else 2, page=4, rows=row))
    attempt("run.%s.direct_update_of_run_store" % me, lambda: s1.call("update plb.import_run set store_id = %s where run_id = :run" % PAIR[other][2], run=run))
    attempt("run.%s.unknown_end_reason" % me, lambda: s1.call("select plb.close_run(:run, true, 'all fine')", run=run))
    try:
        s1.call("select plb.close_run(:run, false, 'stopped before the last page')", run=run)
    except db.DbError as e:               # only if a defect let another session close it; the named checks above show that
        say("  the opening session could not close run %s (%s)" % (run, e.sqlstate))
    attempt("run.%s.store_page_after_close" % me, lambda: s1.call(page, run=run, page=1, rows=row))
    attempt("run.%s.store_page_on_a_refused_run" % me, lambda: s1.call(page, run=45 if me == "A" else 46, page=2, rows=row))
    s1.close()
    s2.close()
    return run


def open_refusals():
    imp = db.connect("importer", "plb-isolation").session()
    before = [db.connect(r, "plb-isolation").one("select coalesce(max(run_id), 0) from plb.import_run;") for r in ("reader_a", "reader_b")]
    a, b = PAIR["A"], PAIR["B"]
    for check, k, n in (("key_A_with_npi_B", a[0], b[1]), ("key_B_with_npi_A", b[0], a[1]), ("unknown_key", "INVENTED-KEY-NOT-CONFIGURED", a[1]),
                        ("unknown_npi", a[0], "9000000037"), ("empty_pair", "", "")):
        attempt("open." + check, lambda: imp.call(OPEN, k=k, n=n, s="2026-08-01", e="2026-08-31"))
    after = [db.connect(r, "plb-isolation").one("select coalesce(max(run_id), 0) from plb.import_run;") for r in ("reader_a", "reader_b")]
    record("open.no_run_record_added_by_refused_attempts", "rows=%d" % sum(int(y) - int(x) for x, y in zip(before, after)))
    imp.close()


TABLES = ("store", "sim_clock", "import_run", "claim", "claim_history", "rejected_row")
WRITES = {"insert": "insert into plb.%s default values;", "update": "update plb.%s set %s = %s;",
          "delete": "delete from plb.%s;", "truncate": "truncate plb.%s;"}
FIRST_COL = {"store": "label", "sim_clock": "ticks", "import_run": "received", "claim": "paid_cents", "claim_history": "paid_cents", "rejected_row": "reason"}
# A row of the OTHER store, spelled out, for each table a reader can see.
FORGED = {
    "claim": "insert into plb.claim values (%(o)s, 'FORGED-00', date '2026-09-01', '0', 1, 1, now(), 'x', %(run)s, %(run)s, now());",
    "claim_history": "insert into plb.claim_history (store_id, claim_id, fill_date, drug_code, quantity, paid_cents, last_changed, fingerprint, stored_by_run, replaced_by_run, replaced_at) "
                     "values (%(o)s, '%(claim)s', date '2026-09-01', '0', 1, 1, now(), 'x', %(run)s, %(run)s, now());",
    "import_run": "insert into plb.import_run (store_id, window_start, window_end, started_at, start_page, last_stored_page, progress_page, status) "
                  "values (%(o)s, date '2026-09-01', date '2026-09-30', now(), 1, 0, 0, 'running');",
    "rejected_row": "insert into plb.rejected_row (run_id, store_id, page_no, row_no, reason) values (%(run)s, %(o)s, 1, 1, 'forged');",
}
ONLY = {"A": {"claim": "3300003-00", "run": 1, "reject_run": 15}, "B": {"claim": "4400002-00", "run": 2, "reject_run": 17}}


def privilege_matrix():
    """Every write a reader or the importer can attempt, on every table; and every read across the barrier (L-16, L-17)."""
    for me, role in (("A", "reader_a"), ("B", "reader_b")):
        other = "B" if me == "A" else "A"
        r, d = role[-1], db.connect(role, "plb-isolation")
        o, mine = PAIR[other][2], PAIR[me][2]
        for t in ("claim", "claim_history", "import_run", "rejected_row"):
            extra = " where run_id <= %d" % LAST_STAGE if t in ("import_run", "rejected_row") else (" where fill_date >= date '2025-01-01'" if t == "claim" else "")
            record("read.%s.%s.count_all" % (r, t), "rows=" + d.one("select count(*) from plb.%s%s;" % (t, extra)))
            record("read.%s.%s.list_other_store" % (r, t), "rows=%d" % len(d.q("select * from plb.%s where store_id = %s;" % (t, o))))
            record("read.%s.%s.count_other_store" % (r, t), "rows=" + d.one("select count(*) from plb.%s where store_id <> %s;" % (t, mine)))
            by_id = {"claim": "claim_id = '%s'" % ONLY[other]["claim"], "claim_history": "claim_id = '%s'" % ("2112702-00" if other == "A" else "0012345-00") + " and replaced_by_run in (7, 10, 13) and store_id = %s" % o,
                     "import_run": "run_id = %d" % ONLY[other]["run"], "rejected_row": "run_id = %d" % ONLY[other]["reject_run"]}[t]
            record("read.%s.%s.other_store_by_identifier" % (r, t), "rows=" + d.one("select count(*) from plb.%s where %s;" % (t, by_id)))
        record("read.%s.claim.shared_identifier_returns_own_row_only" % r, "rows=" + d.one("select count(*) from plb.claim where claim_id = '2112702-00';"))
        for t in ("store", "sim_clock"):
            attempt("read.%s.%s.select" % (r, t), lambda: d.q("select * from plb.%s;" % t))
        for t in TABLES:
            for action, sql in WRITES.items():
                text = sql % ((t, FIRST_COL[t], FIRST_COL[t]) if action == "update" else (t,))
                attempt("write.%s.%s.%s" % (r, t, action), lambda: d.q(text))
        for t in ("claim", "claim_history", "import_run", "rejected_row"):
            attempt("write.%s.%s.insert_as_other_store" % (r, t), lambda: d.q(FORGED[t] % {"o": o, "run": ONLY[other]["run"], "claim": ONLY[other]["claim"]}))
            attempt("write.%s.%s.update_other_store" % (r, t), lambda: d.q("update plb.%s set store_id = %s where store_id = %s;" % (t, mine, o)))
            attempt("write.%s.%s.delete_other_store" % (r, t), lambda: d.q("delete from plb.%s where store_id = %s;" % (t, o)))
        attempt("escape.%s.set_role_to_other_reader" % r, lambda: d.q("set role cyph_plb_reader_%s; select count(*) from plb.claim;" % other.lower()))
        attempt("escape.%s.set_role_to_owner" % r, lambda: d.q("set role cyph_plb_owner; select count(*) from plb.claim;"))
        attempt("escape.%s.set_session_authorization" % r, lambda: d.q("set session authorization cyph_plb_reader_%s; select count(*) from plb.claim;" % other.lower()))
        attempt("escape.%s.call_open_run" % r, lambda: d.q("select plb.open_run('x', 'y', date '2026-09-01', date '2026-09-30', false);"))
        attempt("escape.%s.call_store_page" % r, lambda: d.q("select plb.store_page(1, 1, '[]'::json, '{}'::jsonb);"))
        attempt("escape.%s.call_tick" % r, lambda: d.q("select plb.tick();"))
    imp = db.connect("importer", "plb-isolation")
    for t in TABLES:
        attempt("write.importer.%s.select" % t, lambda: imp.q("select * from plb.%s;" % t))
        for action, sql in WRITES.items():
            text = sql % ((t, FIRST_COL[t], FIRST_COL[t]) if action == "update" else (t,))
            attempt("write.importer.%s.%s" % (t, action), lambda: imp.q(text))
    attempt("escape.importer.call_my_store", lambda: imp.q("select plb.my_store();"))
    attempt("escape.importer.call_tick", lambda: imp.q("select plb.tick();"))
    attempt("escape.importer.set_role_to_owner", lambda: imp.q("set role cyph_plb_owner; select count(*) from plb.claim;"))


def trials(feed):
    """Five trials (L-14): two imports for store A and one for store B, started together, one month each."""
    feed.instruct("g5")
    rows, info = [], []
    for t in range(1, 6):
        start, end = "2024-%02d-01" % t, "2024-%02d-%02d" % (t, (31, 29, 31, 30, 31)[t - 1])
        procs = [subprocess.Popen(importer_cmd(s, start, end, feed.url, 3), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for s in ("A", "A", "B")]
        codes = [p.wait() for p in procs]
        for p in procs:
            p.stdout.read()
        say("trial %d: three imports started together; exit codes %s" % (t, codes))
        for label, role in (("A", "reader_a"), ("B", "reader_b")):
            d = db.connect(role, "plb-readback")
            where = "window_start = date '%s' and window_end = date '%s'" % (start, end)
            rows.append([t, label, start, end] + d.q(
                "select count(*), bool_and(status = 'succeeded'), (select count(*) from plb.claim where fill_date between date '%s' and date '%s'), "
                "sum(received), sum(inserted), sum(unchanged), sum(rejected) from plb.import_run where %s;" % (start, end, where))[0])
            if label == "A":
                span = d.q("select started_at, ended_at from plb.import_run where %s order by run_id;" % where)
                info.append([t, "yes" if len(span) == 2 and span[0][0] < span[1][1] and span[1][0] < span[0][1] else "no"])
    write_csv(os.path.join(OUT, "actual", "final", "trials.csv"), ["trial", "store", "window_start", "window_end", "runs", "every_run_succeeded", "claims_in_window",
              "received_all_runs", "inserted_all_runs", "unchanged_all_runs", "rejected_all_runs"], rows)
    # Not compared between campaigns: whether the two store-A runs really overlapped in time.
    write_csv(os.path.join(OUT, "trials_overlap_not_compared.csv"), ["trial", "the_two_store_A_runs_overlapped"], info)
    return info


def forbidden_search():
    """L-18 and Addendum 01 Q3: the invented 'patient' values, the value hidden in a field name, and the claim
    identifiers on pages refused for location must be stored nowhere. Needles are named here by label only,
    so that this result file cannot itself contain one."""
    needles = []
    for ds in ("g2_bad", "g6_bad", "g7_probe"):
        with open(os.path.join(FIX, "feed", ds + ".tsv"), encoding="utf-8") as fh:
            for line in fh:
                f = line.rstrip("\n").split("\t")
                if line.startswith("#"):
                    continue
                if len(f) > 9 and f[8]:
                    needles.append(("extra field value (%s row %s)" % (ds, f[1][:7]), f[9]))
                    if "{" in f[8]:
                        needles.append(("value hidden in a field name (%s row %s)" % (ds, f[1][:7]), f[8].split("{")[1].rstrip("}")))
                if f[1].startswith("OTHER-LOCATION-CLAIM-"):
                    needles.append(("claim identifier on a refused page (%s %s)" % (ds, f[1][-4:]), f[1]))
    places = []
    for root, _, files in os.walk(OUT):
        places += [os.path.join(root, f) for f in files]
    server_log = db.server_log_path()               # the log of the server this campaign is connected to
    rows = []
    for label, needle in needles:
        hits = 0
        for path in places:
            with open(path, "rb") as fh:
                hits += fh.read().count(needle.encode())
        rows.append([label, "every file this campaign wrote (outcome files, importer and feed logs)", hits])
        if server_log and os.path.exists(server_log):
            with open(server_log, "rb") as fh:
                rows.append([label, "the database server log", fh.read().count(needle.encode())])
        else:
            rows.append([label, "the database server log", "log not found"])      # fails the check: the search must really run
        for role in ("reader_a", "reader_b"):
            d = db.connect(role, "plb-readback")
            n = sum(int(d.one("select count(*) from plb.%s t where t::text like '%%' || :'needle' || '%%';" % t, needle=needle))
                    for t in ("claim", "claim_history", "import_run", "rejected_row"))
            rows.append([label, "all four tables, every column, as %s" % role, n])
        with open(os.path.join(FIX, "feed", "g2_bad.tsv"), "rb") as a, open(os.path.join(FIX, "feed", "g6_bad.tsv"), "rb") as b:
            rows.append([label, "CONTROL: the fixture files, where it must be found", "found" if (a.read() + b.read()).count(needle.encode()) else "not found"])
    write_csv(os.path.join(OUT, "actual", "forbidden_search.csv"), ["what", "where", "hits"], rows)
    say("=== forbidden-value search: %d needles, %d places checked" % (len(needles), len(rows)))


# ---------------------------------------------------------------------------------------------------------
# REWORK part (QA Lead verdict of 2026-12-10)
RW = []                                   # results of the attack checks
FORGED_ID = "FORGED-BY-HAND-LOCK-00"      # a claim the attacker tries to put into store B; it must be stored nowhere
PAGE_SQL = "select plb.store_page(:run, :page, :'rows'::json, '{}'::jsonb)"


def rw_record(check, got):
    RW.append([check, got])


def rw_attempt(check, fn):
    try:
        fn()
        rw_record(check, "NOT REFUSED")
    except db.DbError as e:
        code = e.message.split()[0] if e.sqlstate == "P0001" else ""
        rw_record(check, (e.sqlstate + " " + code).strip())


def hand_locks(session, runs, store_ids):
    """Everything a caller can take by hand: the locks the first design trusted, in both key forms. Never waits."""
    for sql in ["select pg_try_advisory_lock(7, %d)" % r for r in runs] + ["select pg_try_advisory_lock(%d)" % r for r in runs] + \
               ["select pg_try_advisory_lock(8, %s)" % i for i in store_ids] + ["select pg_try_advisory_lock_shared(8, %s)" % i for i in store_ids]:
        try:
            session.call(sql)
        except db.DbError:
            pass


def forged_page(store):
    return json.dumps([{"claim_id": FORGED_ID, "fill_date": "2027-04-20", "drug_code": "00000000002", "quantity": "1", "paid": "1.00",
                        "last_changed": "2027-04-21T09:00:00Z", "location_npi": PAIR[store][1]}])


def write_to_run(who, session, target, store):
    """The QA Lead's attack: with the run's lock taken by hand, store a page, record progress, close the run."""
    hand_locks(session, [target], [PAIR[store][2]])
    rw_attempt(who + ".hand_lock_then_store_page", lambda: session.call(PAGE_SQL, run=target, page=2, rows=forged_page(store)))
    rw_attempt(who + ".hand_lock_then_record_progress", lambda: session.call("select plb.record_progress(:run, 1)", run=target))
    try:
        session.call("select plb.record_progress(:run, 2)", run=target)       # not graded: only to let a defective build go all the way
    except db.DbError:
        pass
    rw_attempt(who + ".hand_lock_then_close_run", lambda: session.call("select plb.close_run(:run, true, 'reached the last page')", run=target))


def attack_a(target, store):
    """a. A run left open by a session that ended. New sessions that never presented the store's pair try to write to it."""
    s = db.connect("importer", "plb-attack").session()
    write_to_run("a.importer", s, target, store)
    s.close()
    for role in ("reader_a", "reader_b"):
        s = db.connect(role, "plb-attack").session()
        write_to_run("a." + role, s, target, store)
        s.close()


def attack_b(me, start, end, target, store):
    """b. The same, from a session that holds its own open run for the other store."""
    s = db.connect("importer", "plb-attack").session()
    run = json.loads(s.call(OPEN, k=PAIR[me][0], n=PAIR[me][1], s=start, e=end)[0])["run_id"]
    write_to_run("b.importer_with_own_run_for_%s" % me, s, target, store)
    try:
        got = json.loads(s.call("select plb.close_run(:run, false, 'stopped before the last page')", run=run)[0])["status"]
    except db.DbError as e:
        got = e.sqlstate
    rw_record("b.importer_with_own_run_for_%s.own_run_still_usable" % me, got)
    s.close()
    return run


def fixture_page(dataset, store, start, end):
    """The store's rows of one small dataset, as the door would pass them on (named fields, text)."""
    rows = []
    with open(os.path.join(FIX, "feed", dataset + ".tsv"), encoding="utf-8") as fh:
        for line in fh:
            f = line.rstrip("\n").split("\t")
            if not line.startswith("#") and f[0] == store and start <= f[2] <= end:
                rows.append(dict(zip(("claim_id", "fill_date", "drug_code", "quantity", "paid", "last_changed", "location_npi"), f[1:8])))
    return json.dumps(sorted(rows, key=lambda r: (r["fill_date"], r["claim_id"])))


def attack_c_begin(me, start, end, dataset, other, target):
    """c. An importer session opens a run for its own store, takes every lock it can by hand (among them the one for the
    next run number and the one for the other store), stores a page and does NOT commit. It is kept like that while
    the other store's import runs."""
    s = db.connect("importer", "plb-attack").session()
    run = json.loads(s.call(OPEN, k=PAIR[me][0], n=PAIR[me][1], s=start, e=end)[0])["run_id"]
    hand_locks(s, [target, run, run + 1, run + 2], [PAIR[other][2], PAIR[me][2]])
    s.call("BEGIN")
    s.call(PAGE_SQL, run=run, page=1, rows=fixture_page(dataset, me, start, end))
    return s, run


def attack_c_end(who, held):
    s, run = held
    try:
        s.call("COMMIT")
        s.call("select plb.record_progress(:run, 1)", run=run)
        got = json.loads(s.call("select plb.close_run(:run, true, 'reached the last page')", run=run)[0])["status"]
    except db.DbError as e:
        got = e.sqlstate
    rw_record(who + ".own_run_then_closes", got)
    s.close()


def reader_holds(role, next_run, store_ids):
    """c. A reader takes the same locks by hand and keeps a transaction open on the claim table."""
    s = db.connect(role, "plb-attack").session()
    hand_locks(s, [next_run, next_run + 1], store_ids)
    for sql in ("BEGIN", "select count(*) from plb.claim", "lock table plb.claim in access share mode"):
        try:
            s.call(sql)
        except db.DbError:
            pass
    return s


def by_hand():
    """What no caller can do by hand: read or write the table that records which session owns a run, call the
    functions that decide it, or lock a table or rows that an import needs."""
    for role in ("importer", "reader_a", "reader_b"):
        d = db.connect(role, "plb-attack")
        for check, sql in (("read_run_session", "select * from plb.run_session;"),
                           ("write_run_session", "insert into plb.run_session values (1, pg_backend_pid(), now());"),
                           ("call_run_is_mine", "select plb.run_is_mine(1);"),
                           ("call_my_session_start", "select plb.my_session_start();"),
                           ("lock_table_store", "begin; lock table plb.store in access share mode; commit;"),
                           ("lock_table_claim_share_mode", "begin; lock table plb.claim in share mode; commit;"),
                           ("lock_claim_rows_for_update", "select 1 from plb.claim for update;")):
            rw_attempt("hand.%s.%s" % (role, check), lambda: d.q(sql))


def run_importer(feed, store, start, end, dataset, mode, fault, page_size, limit=60):
    """One import as a separate process. Returns its exit code (or HUNG) and how many traceback lines it printed."""
    kind = fault.split("@")[0]
    feed.instruct(dataset)
    try:
        p = subprocess.run(importer_cmd(store, start, end, feed.url, page_size, resume=(mode == "resume"), fault=fault if kind != "none" else None),
                           capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        say("  importer did not finish in %d seconds; stopped" % limit)
        return "HUNG", 0
    out = (p.stdout + p.stderr).strip().splitlines()
    for line in out:
        say("  importer: " + line)
    say("  importer exit code %d%s" % (p.returncode, " (killed by signal %d)" % -p.returncode if p.returncode < 0 else ""))
    return p.returncode, sum(1 for line in out if "Traceback" in line or line.startswith('  File "'))


def rework(feed):
    with open(os.path.join(FIX, "stages_rw.tsv"), encoding="utf-8") as fh:
        stages = [line.rstrip("\n").split("\t") for line in fh if not line.startswith("#")]
    exits, target, held = [], None, None
    for seq, group, label, store, start, end, dataset, mode, fault, page_size in stages:
        name, kind = "rw/stage_%s" % seq, fault.split("@")[0]
        other = "B" if store == "A" else "A"
        say("=== %s  store %s  %s: %s  [%s, %s, %s]" % (name, store, group, label, dataset, mode, fault))
        if kind == "open_close":                                       # b: the attacker's own run is this stage's run
            run = attack_b(store, start, end, target, other)
            say("attack b: run %s opened and closed by the attacking session" % run)
            exits.append([seq, "-", "-"])
        elif kind == "held_open":                                      # c: kept open across the next stage
            held = attack_c_begin(store, start, end, dataset, other, target)
            say("attack c: run %s kept open with an uncommitted page and locks taken by hand" % held[1])
            exits.append([seq, "-", "-"])
            continue                                                   # read back after the next stage
        else:
            reader = None
            if group == "blocking" and held is None:                   # c, as a reader
                reader = reader_holds("reader_" + other.lower(), int(seq), [PAIR[store][2], PAIR[other][2]])
            code, tracebacks = run_importer(feed, store, start, end, dataset, mode, fault, int(page_size))
            exits.append([seq, code, tracebacks])
            if held is not None:
                rw_record("c.importer_holds_locks_and_an_uncommitted_page_for_%s.store_%s_import" % (other, store), "exit %s" % code)
                attack_c_end("c.importer_holds_locks_and_an_uncommitted_page_for_%s" % other, held)
                held = None
            elif reader is not None:
                rw_record("c.reader_%s_holds_locks.store_%s_import" % (other.lower(), store), "exit %s" % code)
                reader.close()
            if group == "ownership":                                   # a: this stage's importer was killed; its run is left open
                target = int(seq)
                time.sleep(0.5)                                        # the killed importer's database session has ended by now
                attack_a(target, store)
        dump(name, RW_DUMPS)
    by_hand()
    write_csv(os.path.join(OUT, "actual", "rw", "attacks.csv"), ["check", "expected"], RW)
    write_csv(os.path.join(OUT, "actual", "rw", "importer_exits.csv"), ["stage", "importer_exit_code", "traceback_lines"], exits)
    say("=== rework part done: %d stages, %d attack results" % (len(stages), len(RW)))


def rework_forbidden_search():
    """RW-1 and RW-2: the claim the attacker tried to forge, every value longer than 64 characters (whole, and its
    end), and the value of a field that is not ours, must be stored nowhere."""
    needles = [("the forged claim identifier", FORGED_ID, os.path.abspath(__file__))]
    g8 = os.path.join(FIX, "feed", "g8_limits.tsv")
    with open(g8, encoding="utf-8") as fh:
        for line in fh:
            f = line.rstrip("\n").split("\t")
            if line.startswith("#"):
                continue
            for i, field in ((1, "claim_id"), (2, "fill_date"), (3, "drug_code"), (4, "quantity"), (5, "paid"), (6, "last_changed")):
                if len(f[i]) > 64:
                    needles.append(("the whole over-long %s (store %s, %d characters)" % (field, f[0], len(f[i])), f[i], g8))
                    if len(f[i]) >= 80:
                        needles.append(("the end of the over-long %s (store %s)" % (field, f[0]), f[i][-16:], g8))
            if len(f) > 9 and f[8]:
                needles.append(("the end of the extra field value (store %s)" % f[0], f[9].split("<NUL>")[-1], g8))
    places = []
    for root, _, files in os.walk(OUT):
        places += [os.path.join(root, f) for f in files]
    server_log = db.server_log_path()
    rows = []
    for label, needle, source in needles:
        hits = 0
        for path in places:
            with open(path, "rb") as fh:
                hits += fh.read().count(needle.encode())
        rows.append([label, "every file this campaign wrote", hits])
        if server_log and os.path.exists(server_log):
            with open(server_log, "rb") as fh:
                rows.append([label, "the database server log", fh.read().count(needle.encode())])
        else:
            rows.append([label, "the database server log", "log not found"])
        for role in ("reader_a", "reader_b"):
            d = db.connect(role, "plb-readback")
            n = sum(int(d.one("select count(*) from plb.%s t where t::text like '%%' || :'needle' || '%%';" % t, needle=needle))
                    for t in ("claim", "claim_history", "import_run", "rejected_row"))
            rows.append([label, "all four tables, every column, as %s" % role, n])
        with open(source, "rb") as fh:
            rows.append([label, "CONTROL: the file it comes from, where it must be found", "found" if fh.read().count(needle.encode()) else "not found"])
    write_csv(os.path.join(OUT, "actual", "rw", "forbidden_search.csv"), ["what", "where", "hits"], rows)
    say("=== rework forbidden-value search: %d needles, %d places checked" % (len(needles), len(rows)))


def main():
    if os.path.exists(OUT):
        raise SystemExit("REFUSED: %s already exists" % OUT)
    os.makedirs(OUT)
    os.environ["PLB_ROLE_LOG"] = os.path.join(OUT, "roles_used.tsv")
    open(os.environ["PLB_ROLE_LOG"], "w").close()
    sys.path.insert(0, os.path.join(MODULE, "scripts"))
    import reset_schema
    reset_schema.reset(sql_dir=os.path.join(MODULE, "sql"), out=say)                # SETUP: the only step as the owner
    with open(os.environ["PLB_ROLE_LOG"], "a") as fh:
        fh.write("--- setup ends; from here on: importer and reader roles only ---\n")
    probe = db.connect("reader_a", "plb-readback")
    write_csv(os.path.join(OUT, "roles.csv"), ["role", "superuser", "bypasses_row_security", "owns_the_tables"], probe.q(
        "select rolname, rolsuper, rolbypassrls, exists (select 1 from pg_tables where schemaname = 'plb' and tableowner = rolname) "
        "from pg_roles where rolname like 'cyph_plb_%' or rolsuper order by rolsuper desc, rolname;"))
    with open(os.path.join(OUT, "versions.txt"), "w") as fh:
        fh.write("python %s\nserver %s\n%s\n" % (sys.version.split()[0], probe.versions()["server_version"], probe.versions()["client"]))
    feed = Feed()
    try:
        with open(os.path.join(FIX, "stages.tsv"), encoding="utf-8") as fh:
            stages = [line.rstrip("\n").split("\t") for line in fh if not line.startswith("#")]
        for seq, group, label, store, start, end, dataset, mode, fault, page_size in stages:
            name = "stage_%02d" % int(seq)
            say("=== %s  store %s  %s: %s  [%s, %s, %s]" % (name, store, group, label, dataset, mode, fault))
            if fault == "open_close":
                run = run_probe(store, start, end)
                say("isolation checks opened and closed run %s" % run)
            else:
                kind = fault.split("@")[0]
                faults = []
                if kind in ("feed_error", "cut_short"):
                    faults = [{"type": kind, "store": store, "page": int(fault.split("@")[1])}]
                elif kind == "shift_after":
                    faults = [{"type": kind, "store": store, "page": int(fault.split("@")[1].split(":")[0]), "dataset": fault.split(":")[1]}]
                feed.instruct(dataset, faults)
                p = subprocess.run(importer_cmd(store, start, end, feed.url, page_size, resume=(mode == "resume"),
                                                fault=fault if kind.startswith("kill") else None), capture_output=True, text=True)
                for line in (p.stdout + p.stderr).strip().splitlines():
                    say("  importer: " + line)
                say("  importer exit code %d%s" % (p.returncode, " (killed by signal %d)" % -p.returncode if p.returncode < 0 else ""))
            dump(name)
        open_refusals()
        privilege_matrix()
        write_csv(os.path.join(OUT, "actual", "isolation.csv"), ["check", "expected"], RESULTS)
        dump("after_isolation")                                                     # must equal the state after stage 48
        say("=== isolation and privilege checks done: %d results" % len(RESULTS))
        overlap = trials(feed)
        dump("final")
        say("=== two-at-once trials done; the two store-A runs overlapped in %d of 5" % sum(1 for _, o in overlap if o == "yes"))
        rework(feed)
    finally:
        feed.stop()
    # The address check, without a socket (L-19).
    lines = []
    for target in ("https://api.liberty.example/claims", "http://localhost:8080", "http://127.0.0.1.example.com:80", "http://10.0.0.5:8080",
                   "http://[::1]:8080", "http://127.0.0.1", "http://user@127.0.0.1:8080", ""):
        try:
            feed_client.validate_address(target)
            lines.append("NOT REFUSED: %r" % target)
        except feed_client.FeedRefused:
            lines.append("refused before any connection: %r" % target)
    p = subprocess.run(importer_cmd("A", "2025-01-01", "2025-01-31", "https://api.liberty.example", 3), capture_output=True, text=True)
    lines.append("importer started with a non-local address: exit code %d, output %r" % (p.returncode, p.stdout.strip()))
    with open(os.path.join(OUT, "actual", "address_check.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    forbidden_search()
    rework_forbidden_search()
    say("campaign finished")


if __name__ == "__main__":
    main()

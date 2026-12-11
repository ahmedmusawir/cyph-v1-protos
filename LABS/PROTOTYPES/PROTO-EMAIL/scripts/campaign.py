#!/usr/bin/env python3
"""One campaign of the replay suite, from an EMPTY dedicated database.

Usage: campaign.py EVIDENCE_DIR        (the directory must not exist yet)

Order: reset; start the simulator; simulator rules (S); identity and
preparation (A, B); rejections (R); timeouts (T); crashes (K); delivery
reports (E); two workers at once (C); direct writes (H); the state matrix (X);
totals (Z); then, added by rework RW-1 and run AFTER the totals so that nothing above
changes: status queries with no usable answer (Q) and end-of-run totals (N).
Then the outcome files in EVIDENCE_DIR/actual are compared with
fixtures/expected.

Every duplicate scenario is judged by what THE SIMULATOR holds (E-5). The
ledger's own counters are shown beside it, never instead of it.

Outcome files carry no wall-clock time, process id or database sequence value.
Time in them is the simulated clock.
"""
import csv
import datetime
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pem import db, render, runtime, transport, worker  # noqa: E402
import check_expectations  # noqa: E402
import reset_schema  # noqa: E402

ROOT = db.MODULE_ROOT
FIX = os.path.join(ROOT, "fixtures")
STORE = os.path.join(FIX, "reports")
V1 = os.path.join(STORE, "placeholder_report_v1.txt")
V2 = os.path.join(STORE, "placeholder_report_v2.txt")
RC = "billing@pbm-one.example"
TRIALS = 200
STATES = ["PREPARED", "CLAIMED", "ACCEPTED", "REJECTED", "UNRESOLVED", "DELIVERED", "BOUNCED", "COMPLAINED"]
ALLOWED = [("PREPARED", "CLAIMED"), ("CLAIMED", "ACCEPTED"), ("CLAIMED", "REJECTED"), ("CLAIMED", "UNRESOLVED"), ("REJECTED", "CLAIMED"),
           ("UNRESOLVED", "ACCEPTED"), ("UNRESOLVED", "REJECTED"), ("ACCEPTED", "DELIVERED"), ("ACCEPTED", "BOUNCED"),
           ("ACCEPTED", "COMPLAINED"), ("DELIVERED", "COMPLAINED")]
KEY_CANARY = "CANARY-PROVIDER-KEY-do-not-use-91c2"
CONTENT_CANARY = "CANARY-REPORT-CONTENT-7f3a91"
CANARY_ENV = {n: KEY_CANARY for n in ("PROVIDER_API_KEY", "RESEND_API_KEY", "SENDGRID_API_KEY", "POSTMARK_SERVER_TOKEN",
                                      "MAILGUN_API_KEY", "SMTP_PASSWORD")}
LEDGER_TABLES = [("send", "send_id"), ("send_history", "history_id"), ("provider_event", "event_seq"), ("report_version", "report_id, version_no"),
                 ("pharmacy", "pharmacy_id"), ("pharmacy_recipient", "pharmacy_id, recipient_norm"), ("report", "report_id"), ("setting", "name")]


def sha_file(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def key_for(report, content_sha, recipient_norm):
    """The idempotency key, computed here independently of the database."""
    return "pem-" + hashlib.sha256(("%s\n%s\n%s" % (report, content_sha, recipient_norm)).encode("utf-8")).hexdigest()[:40]


def token(e):
    """A refusal as a short word: the function's own token, or the SQLSTATE."""
    return "REFUSED:" + (e.token if e.token.replace("_", "").isalpha() and e.token.isupper() else e.sqlstate)


class Campaign:
    def __init__(self, ev_dir, extra_sql=None):
        self.ev = ev_dir
        self.actual = os.path.join(ev_dir, "actual")
        os.makedirs(self.actual)
        self.logf = open(os.path.join(ev_dir, "campaign.log"), "w")
        self.files = {}
        self.worker_log = os.path.join(ev_dir, "worker.log")
        self.journal = os.path.join(ev_dir, "simulator_journal.jsonl")
        self.started = datetime.datetime.now(datetime.timezone.utc)
        os.environ.update(CANARY_ENV)      # a provider key is on offer in the environment; nothing may pick it up
        self.say("== reset ==")
        self.owner = reset_schema.reset(extra_sql, out=self.say)
        self.rt = db.connect("runtime", appname="pem-campaign")
        self.identity = self.rt.verify_identity()
        self.run_dir = runtime.new_run_dir()
        runtime.set_clock(self.run_dir, runtime.T0)
        with open(os.path.join(self.run_dir, "transport.target"), "w") as fh:
            fh.write("unix:" + os.path.join(self.run_dir, "sim.sock") + "\n")
        self.sim_proc = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "provider_sim.py"), self.run_dir, self.journal],
                                         stdout=subprocess.PIPE, text=True)
        self.say("simulator: " + self.sim_proc.stdout.readline().strip().replace(self.run_dir, "<run-dir>"))
        self.ctx = worker.Ctx(self.run_dir, STORE, self.worker_log, "w1", db=self.rt)
        self.sends = {}       # label -> (report, content_sha, recipient_norm, send_id)

    # ---- plumbing ---------------------------------------------------------
    def say(self, text=""):
        self.logf.write(text + "\n")
        self.logf.flush()
        print(text, flush=True)

    def row(self, name, **cols):
        if name not in self.files:
            fh = open(os.path.join(self.actual, name + ".csv"), "w", newline="", encoding="utf-8")
            w = csv.DictWriter(fh, fieldnames=list(cols), lineterminator="\n")
            w.writeheader()
            self.files[name] = (fh, w)
        self.files[name][1].writerow(cols)
        self.files[name][0].flush()
        self.say("  [%s] %s" % (name, " ".join("%s=%s" % kv for kv in cols.items())))

    def tick(self, seconds):
        runtime.set_clock(self.run_dir, runtime.now(self.run_dir) + seconds)

    def sim(self, **req):
        kind, reply = transport.call(self.ctx.target, req)
        return reply if kind == "reply" else {"_kind": kind}

    def inject(self, *faults):
        self.sim(op="ctl_inject", faults=list(faults))

    def case(self, name, title):
        left = self.sim(op="ctl_clear_faults").get("cleared", 0)
        self.tick(60)
        self.say("\n-- %s  %s%s" % (name, title, "  (unused scripted faults discarded: %d)" % left if left else ""))

    def ledger_hash(self, tables=LEDGER_TABLES):
        parts = " || '|' || ".join("(select coalesce(string_agg(t::text, E'\\n' order by %s), '') from email.%s t)" % (order, name)
                                   for name, order in tables)
        return self.rt.one("select encode(sha256(convert_to(%s, 'UTF8')), 'hex');" % parts)

    def pair_rows(self, label):
        report, sha, rcpt, _ = self.sends[label]
        cols = ["send_id", "state", "acceptance_basis", "reject_kind", "reject_reason", "unresolved_reason", "delivery_status", "provider_calls",
                "provider_message_id", "idempotency_key", "predecessor_send_id", "rendered_sha256"]
        rows = self.rt.q("select %s from email.send where report_id = :'r' and content_sha256 = :'h' and recipient_norm = :'c' order by send_id;"
                         % ", ".join(cols), r=report, h=sha, c=rcpt)
        return [dict(zip(cols, r)) for r in rows]

    def cp(self, check, label, result=""):
        """A checkpoint: the ledger record for the pair, and what the SIMULATOR holds for its key."""
        report, sha, rcpt, _ = self.sends[label]
        rows = self.pair_rows(label)
        r = rows[0] if rows else {}
        detail = {"REJECTED": "%s:%s" % (r.get("reject_kind"), r.get("reject_reason")), "UNRESOLVED": r.get("unresolved_reason")}.get(
            r.get("state"), r.get("acceptance_basis") or "")
        c = self.sim(op="ctl_counts", key=key_for(report, sha, rcpt))
        self.row("scenarios", check=check, result=result, state=r.get("state", ""), detail=detail, delivery=r.get("delivery_status", ""),
                 ledger_rows=len(rows), ledger_calls=sum(int(x["provider_calls"]) for x in rows),
                 sim_calls=c["send_calls_received"], sim_dropped=c["send_calls_dropped_before_receipt"], sim_messages=c["messages_held"])

    def refusal(self, check, fn):
        """Something that must be refused with nothing queued: ledger hash and simulator totals before and after."""
        h0, c0 = self.ledger_hash(), self.sim(op="ctl_counts")
        try:
            res = fn()
            res = res["result"] if isinstance(res, dict) else str(res)
        except db.DbError as e:
            res = token(e)
        except transport.TransportRefused as e:
            res = "REFUSED:" + str(e).split(":")[0]
        c1 = self.sim(op="ctl_counts")
        self.row("refusals", check=check, result=res, ledger_unchanged="yes" if self.ledger_hash() == h0 else "NO",
                 sim_calls_delta=c1["send_calls_received"] + c1["send_calls_dropped_before_receipt"] - c0["send_calls_received"] - c0["send_calls_dropped_before_receipt"],
                 sim_messages_delta=c1["messages_held"] - c0["messages_held"])

    # ---- worker steps -----------------------------------------------------
    def register(self, report, content=V1):
        return worker.op_register(self.ctx, report, content)

    def request(self, label, report, recipient=RC, pharmacy="PH-A", content=V1, mode="LINK", **kw):
        res = worker.op_request(self.ctx, pharmacy, report, content, recipient, mode, **kw)
        if "send_id" in res:
            known = self.sends.get(label)
            self.sends[label] = (report, sha_file(content), recipient.strip(" \t\r\n").lower(), known[3] if known else res["send_id"])
        return res

    def new(self, label, report=None, **kw):
        """Register the report version and queue the send. Returns the send id."""
        report = report or "RPT-" + label
        self.register(report, kw.get("content", V1))
        res = self.request(label, report, **kw)
        return res["send_id"]

    def send(self, sid):
        return worker.op_send(self.ctx, sid)

    def auto(self):
        return worker.op_run_due(self.ctx)["provider_calls_started"]

    def accepted(self, label, **kw):
        sid = self.new(label, **kw)
        self.send(sid)
        return sid

    def message_id(self, label):
        report, sha, rcpt, _ = self.sends[label]
        k = key_for(report, sha, rcpt)
        ids = [m["provider_message_id"] for m in self.sim(op="ctl_messages")["messages"] if m["ref"] == k]
        return ids[0] if ids else None

    def emit(self, label, etype, mid=None):
        return self.sim(op="ctl_emit", provider_message_id=mid or self.message_id(label), type=etype)

    def event(self, check, label, ev):
        d = worker.op_event(self.ctx, ev)["result"]
        r = self.pair_rows(label)[0] if label else {}
        self.row("events", check=check, disposition=d, state_after=r.get("state", ""), delivery_after=r.get("delivery_status", ""))

    def spawn(self, name, *args, flags=()):
        argv = [sys.executable, "-I", os.path.join(HERE, "worker.py"), "--run-dir", self.run_dir, "--report-store", STORE,
                "--log", self.worker_log, "--worker", name] + list(flags) + list(args)
        return subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    # ---- S: the simulator's own rules (E-12) ------------------------------
    def section_simulator(self):
        self.say("\n===== S. Simulator rules, called directly (no ledger) =====")
        pay = lambda note: render.render("reports@send.cyph-proto.test", "billing@alpha-pharmacy.example", "sim-test@pbm-one.example",
                                          "simulator rule test " + note, "RPT-SIM", sha_file(V1), "LINK")
        send = lambda key, note="a": self.sim(op="send", idempotency_key=key, payload=pay(note))
        counts = lambda key: self.sim(op="ctl_counts", key=key)

        def srow(check, key, result):
            c = counts(key)
            self.row("simulator", check=check, result=result, sim_calls=c["send_calls_received"], sim_dropped=c["send_calls_dropped_before_receipt"],
                     sim_messages=c["messages_held"])

        self.case("S01", "same key, same message, inside the window")
        a, b = send("sim-s01"), send("sim-s01")
        srow("S01", "sim-s01", "second_call=%s same_message_id=%s" % (b.get("status"), "yes" if a.get("provider_message_id") == b.get("provider_message_id") else "no"))
        self.case("S02", "same key, different message, inside the window")
        send("sim-s02", "a")
        srow("S02", "sim-s02", "second_call=%s" % send("sim-s02", "b").get("status"))
        self.case("S03", "same key after the retention window")
        a = send("sim-s03")
        self.tick(86399)
        b = send("sim-s03")
        srow("S03.1", "sim-s03", "at_86399s same_message_id=%s" % ("yes" if a.get("provider_message_id") == b.get("provider_message_id") else "no"))
        self.tick(1)
        c = send("sim-s03")
        srow("S03.2", "sim-s03", "at_86400s second_call=%s same_message_id=%s" % (c.get("status"), "yes" if a.get("provider_message_id") == c.get("provider_message_id") else "no"))
        self.case("S04", "status lookup by the sender's reference")
        f, n = self.sim(op="status", ref="sim-s03"), self.sim(op="status", ref="sim-none")
        srow("S04", "sim-s03", "expired_key_ref found=%s count=%s unknown_ref found=%s" % (f.get("found"), f.get("count"), n.get("found")))
        self.case("S05", "the two timeouts as the sender sees them")
        self.inject("drop_before_receipt")
        a = send("sim-s05")
        srow("S05.1", "sim-s05", "never_received sender_sees=%s" % a.get("_kind"))
        self.inject("lost_response")
        a = send("sim-s05")
        srow("S05.2", "sim-s05", "accepted_response_lost sender_sees=%s" % a.get("_kind"))
        self.case("S06", "a rejected call does not bind the key")
        self.inject("reject_temporary:429 rate limited")
        a, b = send("sim-s06"), send("sim-s06")
        srow("S06", "sim-s06", "first=%s:%s second=%s" % (a.get("status"), a.get("kind"), b.get("status")))

    # ---- A, B: identity, preparation, boundaries ---------------------------
    def section_identity(self):
        self.say("\n===== A/B. Send identity, preparation, pharmacy boundary =====")
        self.case("A01", "a plain send is accepted by the provider")
        self.accepted("A01")
        self.cp("A01", "A01", "ACCEPTED")

        self.case("A02", "E-1: mixed case and trailing space are the same pair")
        sid = self.new("A02", recipient="Billing@PBM-One.Example ")
        r = self.send(sid)
        self.cp("A02.1", "A02", r["result"])
        d1 = self.request("A02", "RPT-A02", recipient="billing@pbm-one.example")
        d2 = self.request("A02", "RPT-A02", recipient="\tBILLING@pbm-one.EXAMPLE  ")
        same = "yes" if d1.get("send_id") == sid and d2.get("send_id") == sid else "no"
        s2 = self.send(d2.get("send_id", sid))
        self.cp("A02.2", "A02", "dup1=%s dup2=%s same_record=%s send=%s auto_calls=%d" % (d1["result"], d2["result"], same, s2["result"], self.auto()))

        self.case("A03", "E-2: a changed report version is a new send, linked to its predecessor")
        s1 = self.accepted("A03v1", report="RPT-A03")
        self.cp("A03.1", "A03v1", "ACCEPTED")
        self.register("RPT-A03", V2)
        r = self.request("A03v2", "RPT-A03", content=V2)
        self.cp("A03.2", "A03v2", r["result"])
        self.cp("A03.3", "A03v2", self.send(r["send_id"])["result"])
        d = self.request("A03v2", "RPT-A03", content=V2)
        self.cp("A03.4", "A03v2", "dup=%s auto_calls=%d" % (d["result"], self.auto()))
        self.cp("A03.5", "A03v1", "")
        v = self.rt.q("select version_no, coalesce(predecessor_sha256, '') from email.report_version where report_id = 'RPT-A03' order by version_no;")
        p = self.pair_rows("A03v2")[0]
        self.row("versions", check="A03.v1", version_no=v[0][0], predecessor_version="none" if not v[0][1] else "?",
                 predecessor_send="none" if not self.pair_rows("A03v1")[0]["predecessor_send_id"] else "?")
        self.row("versions", check="A03.v2", version_no=v[1][0], predecessor_version="v1" if v[1][1] == sha_file(V1) else "?",
                 predecessor_send="v1" if p["predecessor_send_id"] == str(s1) else "?")

        self.case("A04", "E-3: an intentional resend of the same version is disabled")
        sid = self.accepted("A04")
        self.refusal("A04", lambda: worker.op_resend(self.ctx, sid, "director-synthetic", "PBM says it never arrived"))
        self.cp("A04", "A04", "auto_calls=%d" % self.auto())

        self.case("A05", "E-16: link mode")
        self.accepted("A05", mode="LINK")
        self.cp("A05", "A05", "ACCEPTED")
        self.case("A06", "E-16: attachment mode")
        self.accepted("A06", mode="ATTACHMENT")
        self.cp("A06", "A06", "ACCEPTED")
        self.case("B01", "the second pharmacy, its own Reply-To and recipient")
        self.accepted("B01", pharmacy="PH-B", recipient="billing@pbm-three.example")
        self.cp("B01", "B01", "ACCEPTED")
        self.case("B02", "a recipient on both pharmacies' lists is allowed for each")
        self.accepted("B02", pharmacy="PH-B")
        self.cp("B02", "B02", "ACCEPTED")
        msgs = {m["ref"]: m for m in self.sim(op="ctl_messages")["messages"]}
        for label in ("A05", "A06", "B01"):
            report, sha, rcpt, _ = self.sends[label]
            m, led = msgs[key_for(report, sha, rcpt)], self.pair_rows(label)[0]
            self.row("prepared", check=label, sender=m["from"], reply_to=m["reply_to"], recipient=m["to"], subject=m["subject"], mode=m["mode"],
                     body_has_link="yes" if render.LINK_BASE + sha in m["body"] else "no",
                     body_names_report_hash="yes" if "sha256:" + sha in m["body"] else "no",
                     attachment_is_the_report="n/a" if not m["attachment_sha256"] else "yes" if m["attachment_sha256"] == sha else "NO",
                     provider_message_hash_equals_ledger="yes" if m["payload_sha256"] == led["rendered_sha256"] else "NO")

        self.case("A07", "E-17: cross-pharmacy pairings are refused before queuing")
        self.register("RPT-A07")
        req = lambda **kw: (lambda: worker.op_request(self.ctx, kw.pop("pharmacy", "PH-A"), kw.pop("report", "RPT-A07"), kw.pop("content", V1),
                                                      kw.pop("recipient", RC), "LINK", **kw))
        self.refusal("A07.1", req(reply_to="billing@bravo-pharmacy.example"))
        self.refusal("A07.2", req(pharmacy="PH-B"))
        self.refusal("A07.3", req(recipient="billing@pbm-three.example"))
        self.refusal("A07.4", req(reply_to="someone@elsewhere.example"))
        self.case("A08", "E-18: a real-looking recipient cannot be queued")
        self.refusal("A08.1", req(recipient="billing@real-pbm-claims.com"))
        self.refusal("A08.2", req(recipient="billing@example.com.evil.net"))
        self.refusal("A08.3", req(recipient="billing@notexample.com"))
        self.refusal("A08.4", lambda: self.owner.q("insert into email.pharmacy_recipient values ('PH-A', 'billing@real-pbm-claims.com');"))
        self.case("A09", "a malformed recipient cannot be queued")
        self.refusal("A09.1", req(recipient="no-at-sign"))
        self.refusal("A09.2", req(recipient="a@b@pbm-one.example"))
        self.refusal("A09.3", req(recipient="   "))
        self.case("A11", "an unregistered report version or unknown report cannot be queued")
        self.refusal("A11.1", req(content=V2))
        self.refusal("A11.2", req(report="RPT-NOPE"))
        self.refusal("A07-A11.auto", lambda: "auto_calls=%d" % self.auto())

        self.case("A10", "E-19: a non-local transport target is refused before any connection")
        made, real = [], transport.socket.socket      # every socket this process creates goes through this counter
        transport.socket.socket = lambda *a, **k: made.append(a) or real(*a, **k)
        try:
            for i, tgt in enumerate(["https://api.mail-provider.example/v1/send", "smtp.mail-provider.example:587", "10.0.0.5:8025",
                                     "127.0.0.1:8025", "unix:relative/sim.sock", ""], 1):
                def attempt(tgt=tgt):
                    n0 = len(made)              # counted here, so the suite's own simulator queries are not included
                    try:
                        transport.call(tgt, {"op": "send", "idempotency_key": "x", "payload": {}})
                        return "NOT REFUSED"
                    except transport.TransportRefused as e:
                        return "REFUSED:%s sockets_created=%d" % (str(e).split(":")[0], len(made) - n0)
                self.refusal("A10.%d" % i, attempt)
        finally:
            transport.socket.socket = real
        bad = os.path.join(self.run_dir, "bad-target")
        os.makedirs(bad)
        shutil.copy(os.path.join(self.run_dir, "clock"), bad)
        with open(os.path.join(bad, "transport.target"), "w") as fh:
            fh.write("https://api.mail-provider.example/v1/send\n")
        def whole_worker():
            p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "worker.py"), "--run-dir", bad, "--report-store", STORE, "--log",
                                self.worker_log, "run-due"], capture_output=True, text=True)
            return "%s exit=%d" % (json.loads(p.stdout)["result"], p.returncode)
        self.refusal("A10.7", whole_worker)

    # ---- R: rejections (E-10) ---------------------------------------------
    def section_rejections(self):
        self.say("\n===== R. Rejections =====")
        self.case("R01", "permanent rejection: final, reason kept, never retried")
        self.inject("reject_permanent:550 5.1.1 mailbox does not exist")
        sid = self.new("R01")
        self.cp("R01.1", "R01", self.send(sid)["result"])
        self.tick(3600)
        a, rt = self.auto(), worker.op_retry(self.ctx, sid)["result"]
        d = self.request("R01", "RPT-R01")
        self.cp("R01.2", "R01", "retry=%s dup=%s auto_calls=%d" % (rt, d["result"], a + self.auto()))
        self.case("R05", "permanent rejection: refused content")
        self.inject("reject_permanent:554 5.7.1 content refused")
        sid = self.new("R05")
        self.send(sid)
        self.tick(3600)
        self.cp("R05", "R05", "auto_calls=%d" % self.auto())

        self.case("R02", "temporary rejection: retried when due, same key, then accepted")
        self.inject("reject_temporary:429 rate limited")
        sid = self.new("R02")
        self.cp("R02.1", "R02", self.send(sid)["result"])
        self.tick(30)
        self.cp("R02.2", "R02", "after_30s auto_calls=%d" % self.auto())
        self.tick(30)
        self.cp("R02.3", "R02", "after_60s auto_calls=%d" % self.auto())

        self.case("R03", "temporary rejection every time: retries stop at the bound")
        self.inject(*["reject_temporary:503 provider busy"] * 4)
        sid = self.new("R03")
        self.send(sid)
        calls = []
        for wait in (60, 120, 180):
            self.tick(wait)
            calls.append(self.auto())
        self.tick(3600)
        self.cp("R03", "R03", "retries=%s later_auto_calls=%d retry=%s" % ("+".join(map(str, calls)), self.auto(), worker.op_retry(self.ctx, sid)["result"]))

        self.case("R04", "ambiguous provider error (message stored): unresolved, never a clean failure")
        self.inject("ambiguous_stored")
        sid = self.new("R04")
        r = self.send(sid)
        self.cp("R04.1", "R04", "%s auto_calls=%d" % (r["result"], self.auto()))
        self.cp("R04.2", "R04", "status=%s" % worker.op_reconcile(self.ctx, sid, "status")["result"])
        self.case("R06", "ambiguous provider error (nothing stored): unresolved, then confirmed not received, then sent once")
        self.inject("ambiguous_not_stored")
        sid = self.new("R06")
        r = self.send(sid)
        self.cp("R06.1", "R06", "%s auto_calls=%d" % (r["result"], self.auto()))
        s = worker.op_reconcile(self.ctx, sid, "status")["result"]
        self.tick(60)
        self.cp("R06.2", "R06", "status=%s auto_calls=%d" % (s, self.auto()))

    # ---- T: timeouts (E-6, E-7, E-13) --------------------------------------
    def timeout(self, label, fault):
        self.inject(fault)
        sid = self.new(label)
        return sid, self.send(sid)["result"]

    def section_timeouts(self):
        self.say("\n===== T. Timeouts and their resolution =====")
        rec = lambda sid, how: worker.op_reconcile(self.ctx, sid, how)["result"]
        self.case("T01", "accepted, answer lost -> same-key retry")
        sid, r = self.timeout("T01", "lost_response")
        self.tick(120)
        a, d = self.auto(), self.request("T01", "RPT-T01")
        self.cp("T01.1", "T01", "%s dup=%s auto_calls=%d" % (r, d["result"], a + self.auto()))
        self.cp("T01.2", "T01", "retry=%s" % rec(sid, "retry"))
        self.case("T02", "accepted, answer lost -> status query")
        sid, r = self.timeout("T02", "lost_response")
        self.tick(120)
        self.cp("T02.1", "T02", "%s auto_calls=%d" % (r, self.auto()))
        self.cp("T02.2", "T02", "status=%s" % rec(sid, "status"))
        self.case("T03", "never received -> same-key retry")
        sid, r = self.timeout("T03", "drop_before_receipt")
        self.tick(120)
        a, d = self.auto(), self.request("T03", "RPT-T03")
        self.cp("T03.1", "T03", "%s dup=%s auto_calls=%d" % (r, d["result"], a + self.auto()))
        self.cp("T03.2", "T03", "retry=%s" % rec(sid, "retry"))
        self.case("T04", "never received -> status query -> confirmed not received -> one send")
        sid, r = self.timeout("T04", "drop_before_receipt")
        self.tick(120)
        self.cp("T04.1", "T04", "%s auto_calls=%d" % (r, self.auto()))
        self.cp("T04.2", "T04", "status=%s" % rec(sid, "status"))
        self.tick(60)
        self.cp("T04.3", "T04", "auto_calls=%d" % self.auto())
        self.case("T05", "E-13: accepted, answer lost, then the key window passes -> same-key retry refused -> status query")
        sid, r = self.timeout("T05", "lost_response")
        self.tick(90000)
        self.cp("T05.1", "T05", "%s after_25h auto_calls=%d retry=%s" % (r, self.auto(), rec(sid, "retry")))
        self.cp("T05.2", "T05", "status=%s" % rec(sid, "status"))
        self.case("T06", "accepted, answer lost, key window passed -> recorded human decision; it cannot establish delivery")
        sid, r = self.timeout("T06", "lost_response")
        self.tick(90000)
        hum = lambda dec, who, why: worker.op_human(self.ctx, sid, dec, who, why)["result"]
        self.cp("T06.1", "T06", "%s retry=%s human_delivered=%s human_no_name=%s" % (
            r, rec(sid, "retry"), hum("DELIVERED", "director-synthetic", "x"), hum("ACCEPTED", "", "")))
        self.cp("T06.2", "T06", "human_accepted=%s" % hum("ACCEPTED", "director-synthetic", "provider dashboard shows the message (synthetic decision)"))
        self.case("T07", "accepted, answer lost; the reconciling retry times out too; still one attempt")
        sid, r = self.timeout("T07", "lost_response")
        self.inject("drop_before_receipt")
        self.cp("T07.1", "T07", "%s retry=%s" % (r, rec(sid, "retry")))
        self.cp("T07.2", "T07", "status=%s" % rec(sid, "status"))
        self.case("T08", "E-13: accepted; after the simulator has forgotten the key, a repeat request still sends nothing")
        sid = self.accepted("T08")
        self.tick(90000)
        d = self.request("T08", "RPT-T08")
        s = self.send(d.get("send_id", sid))
        self.cp("T08", "T08", "after_25h dup=%s send=%s auto_calls=%d" % (d["result"], s["result"], self.auto()))
        self.case("T09", "never received -> recorded human decision 'treat as not sent': final")
        sid, r = self.timeout("T09", "drop_before_receipt")
        h = worker.op_human(self.ctx, sid, "REJECTED", "director-synthetic", "PBM contact changed; do not send (synthetic decision)")["result"]
        self.tick(3600)
        self.cp("T09", "T09", "%s human_rejected=%s auto_calls=%d retry=%s" % (r, h, self.auto(), worker.op_retry(self.ctx, sid)["result"]))

    # ---- K: crashes (E-8) --------------------------------------------------
    def crash(self, label, point):
        self.register("RPT-" + label)
        self.sends[label] = ("RPT-" + label, sha_file(V1), RC, None)
        p = self.spawn("w-crash", "submit", "PH-A", "RPT-" + label, V1, RC, "LINK", flags=["--hold", point])
        reached = p.stdout.readline().strip()
        p.send_signal(signal.SIGKILL)
        p.wait()
        self.say("  worker reached '%s' and was killed: pid %d, exit status %d (SIGKILL is -9)" % (reached, p.pid, p.returncode))
        sid = self.pair_rows(label)[0]["send_id"]
        return sid, "%s killed=%s" % (reached.replace(" ", ":"), "yes" if p.returncode == -signal.SIGKILL else "NO")

    def section_crash(self):
        self.say("\n===== K. Worker killed mid-send =====")
        self.case("K01", "E-8: killed after the provider call, before the outcome is stored")
        sid, r = self.crash("K01", "after_provider_call")
        self.cp("K01.1", "K01", r)
        self.tick(60)
        n = worker.op_recover(self.ctx)["count"]
        self.cp("K01.2", "K01", "restart_within_lease recovered=%d auto_calls=%d" % (n, self.auto()))
        self.tick(300)
        n = worker.op_recover(self.ctx)["count"]
        a, d = self.auto(), self.request("K01", "RPT-K01")
        self.cp("K01.3", "K01", "restart_after_lease recovered=%d dup=%s auto_calls=%d" % (n, d["result"], a + self.auto()))
        self.cp("K01.4", "K01", "status=%s" % worker.op_reconcile(self.ctx, sid, "status")["result"])
        self.case("K02", "killed after the claim, before the provider call")
        sid, r = self.crash("K02", "after_claim")
        self.cp("K02.1", "K02", r)
        self.tick(301)
        n = worker.op_recover(self.ctx)["count"]
        self.cp("K02.2", "K02", "recovered=%d auto_calls=%d" % (n, self.auto()))
        self.cp("K02.3", "K02", "retry=%s" % worker.op_reconcile(self.ctx, sid, "retry")["result"])

    # ---- E: delivery reports (E-11) ----------------------------------------
    def section_events(self):
        self.say("\n===== E. Delivery reports from the provider =====")
        self.case("E01", "delivered after accepted")
        self.accepted("E01")
        self.tick(30)
        self.event("E01", "E01", self.emit("E01", "delivered"))
        self.cp("E01", "E01", "")
        self.case("E02", "bounced after accepted: recorded, never a resend")
        self.accepted("E02")
        self.event("E02", "E02", self.emit("E02", "bounced"))
        a, d = self.auto(), self.request("E02", "RPT-E02")
        self.cp("E02", "E02", "dup=%s auto_calls=%d" % (d["result"], a + self.auto()))
        self.case("E03", "complained after delivered")
        self.accepted("E03")
        self.event("E03.1", "E03", self.emit("E03", "delivered"))
        self.event("E03.2", "E03", self.emit("E03", "complained"))
        self.cp("E03", "E03", "auto_calls=%d" % self.auto())
        self.case("E04", "the same report twice")
        self.accepted("E04")
        ev = self.emit("E04", "delivered")
        self.event("E04.1", "E04", ev)
        self.event("E04.2", "E04", ev)
        n = self.rt.one("select count(*) from email.send_history h join email.send s using (send_id) where s.report_id = 'RPT-E04' and h.op like 'EVENT%';")
        self.cp("E04", "E04", "event_history_rows=%s" % n)
        self.case("E05", "out of order: the complaint arrives before the delivery report")
        self.accepted("E05")
        d = self.emit("E05", "delivered")
        self.tick(30)
        c = self.emit("E05", "complained")
        self.event("E05.1", "E05", c)
        self.event("E05.2", "E05", d)
        self.case("E06", "a bounce reported after delivery does not regress the record")
        self.accepted("E06")
        self.event("E06.1", "E06", self.emit("E06", "delivered"))
        self.event("E06.2", "E06", self.emit("E06", "bounced"))
        self.case("E07", "a report about a message we do not know")
        h0 = self.ledger_hash([("send", "send_id"), ("send_history", "history_id")])
        self.event("E07", None, self.emit(None, "delivered", mid="msg-999999"))
        self.row("events", check="E07.sends", disposition="sends_and_history_unchanged=%s" % ("yes" if self.ledger_hash([("send", "send_id"), ("send_history", "history_id")]) == h0 else "NO"),
                 state_after="", delivery_after="")
        self.case("E08", "a delivery report arrives BEFORE acceptance is known; reconciled once linked")
        sid, r = self.timeout("E08", "lost_response")
        self.event("E08.1", "E08", self.emit("E08", "delivered"))
        s = worker.op_reconcile(self.ctx, sid, "status")["result"]
        link = self.rt.one("select coalesce(string_agg(disposition, ',' order by event_seq), '') from email.provider_event e join email.send s using (send_id)"
                           " where s.report_id = 'RPT-E08';")
        after = self.pair_rows("E08")[0]
        self.row("events", check="E08.2", disposition=link, state_after=after["state"], delivery_after=after["delivery_status"])
        self.cp("E08", "E08", "%s status=%s auto_calls=%d" % (r, s, self.auto()))
        self.case("E09", "an unsupported report type")
        self.accepted("E09")
        self.event("E09", "E09", self.emit("E09", "opened"))
        self.case("E10", "a delivery report for the send accepted by human decision (no provider identifier in the ledger)")
        self.event("E10", "T06", self.emit("T06", "delivered"))
        self.case("E11", "a malformed report")
        self.refusal("E11", lambda: worker.op_event(self.ctx, {"provider_event_id": "", "provider_message_id": "msg-000001", "type": "delivered", "occurred_at": 0}))

    # ---- C: two workers at once (E-9) --------------------------------------
    def section_concurrency(self):
        self.say("\n===== C. Two workers, one pair =====")
        self.case("C01", "E-9: %d trials; two synchronized worker processes request and send the same pair" % TRIALS)
        sha, tally, wins, oddities = sha_file(V1), {"call": 0, "msg": 0, "row": 0, "clean": 0}, {}, []
        for i in range(1, TRIALS + 1):
            report = "RPT-C01-%03d" % i
            self.register(report)
            ps = [self.spawn(n, "submit", "PH-A", report, V1, RC, "LINK", flags=["--ready-wait"]) for n in ("wA", "wB")]
            for p in ps:
                p.stdout.readline()             # READY: started, guard passed, waiting
            for p in ps:
                p.stdin.write("\n")             # release both
                p.stdin.flush()
            outs = [json.loads(p.communicate()[0].strip().splitlines()[-1]) for p in ps]
            c = self.sim(op="ctl_counts", key=key_for(report, sha, RC))
            rows = int(self.rt.one("select count(*) from email.send where report_id = :'r';", r=report))
            ok = (c["send_calls_received"] + c["send_calls_dropped_before_receipt"] == 1, c["messages_held"] == 1, rows == 1,
                  all(p.returncode == 0 for p in ps))
            for k, good in zip(("call", "msg", "row", "clean"), ok):
                tally[k] += good
            winner = [n for n, o in zip(("wA", "wB"), outs) if o["result"] == "ACCEPTED"]
            wins["+".join(winner) or "none"] = wins.get("+".join(winner) or "none", 0) + 1
            if not all(ok):
                oddities.append("trial %d: sim=%s ledger_rows=%d results=%s" % (i, c, rows, [o["result"] for o in outs]))
        self.say("  provider call made by: %s" % ", ".join("%s in %d trials" % kv for kv in sorted(wins.items())))
        for o in oddities[:20]:
            self.say("  " + o)
        self.row("concurrency", check="C01", trials=TRIALS, exactly_one_provider_call=tally["call"], exactly_one_provider_message=tally["msg"],
                 exactly_one_ledger_record=tally["row"], both_workers_ended_cleanly=tally["clean"])

        self.case("C02", "the claim itself: a second session waits on the first one's row lock, then loses")
        sid, now = self.new("C02"), runtime.now(self.run_dir)
        s1, s2 = self.rt.session("pem-c02-s1"), self.rt.session("pem-c02-s2")

        def until(sess, mark):
            out = []
            for line in sess.stdout:
                if line.strip() == mark:
                    break
                out.append(line.strip())
            return " ".join(x for x in out if x)

        s1.stdin.write("BEGIN;\nselect email.claim(%d, 'c02-s1', to_timestamp(%d));\n\\echo MARK1\n" % (sid, now))
        first = until(s1, "MARK1")
        s2.stdin.write("select email.claim(%d, 'c02-s2', to_timestamp(%d));\n\\echo MARK2\n" % (sid, now))
        waited = "no"
        for _ in range(2000):               # asks the server each time; no sleep
            if self.rt.one("select coalesce(max(wait_event_type), '') from pg_stat_activity where application_name = 'pem-c02-s2' and state = 'active';") == "Lock":
                waited = "yes"
                break
        seen = self.rt.one("select state from email.send where send_id = :'s'::bigint;", s=sid)
        s1.stdin.write("COMMIT;\n\\q\n")
        second = until(s2, "MARK2")
        s2.stdin.write("\\q\n")
        for s in (s1, s2):
            s.stdin.close()
            s.wait()
        final = self.rt.q("select state, claimed_by from email.send where send_id = :'s'::bigint;", s=sid)[0]
        self.row("concurrency_lock", check="C02", first_session=first, second_session_waited_on_lock=waited,
                 state_seen_by_third_session_before_commit=seen, second_session=second, final_state=final[0], claimed_by=final[1])

    # ---- H: direct writes (E-22) -------------------------------------------
    def section_writes(self):
        self.say("\n===== H. Direct writes to the ledger =====")
        self.case("H", "E-22: insert, update, delete, truncate by the runtime role; then the triggers against the owner role")
        a01 = self.sends["A01"][3]

        def attempt(check, dbh, sql):
            h0, c0 = self.ledger_hash(), self.sim(op="ctl_counts")
            try:
                dbh.q(sql)
                res = "NOT REFUSED"
            except db.DbError as e:
                res = token(e)
            self.row("writes", check=check, result=res, ledger_unchanged="yes" if self.ledger_hash() == h0 else "NO",
                     provider_unchanged="yes" if self.sim(op="ctl_counts") == c0 else "NO")

        upd = {"send": "update email.send set state = 'PREPARED' where send_id = %s" % a01,
               "send_history": "update email.send_history set to_state = 'PREPARED'",
               "provider_event": "update email.provider_event set disposition = 'APPLIED'",
               "report_version": "update email.report_version set version_no = version_no + 100",
               "pharmacy": "update email.pharmacy set reply_to = 'billing@bravo-pharmacy.example' where pharmacy_id = 'PH-A'",
               "pharmacy_recipient": "update email.pharmacy_recipient set pharmacy_id = 'PH-A'",
               "report": "update email.report set pharmacy_id = 'PH-B'",
               "setting": "update email.setting set value = 1000000 where name = 'temp_retry_bound'"}
        for table, _ in LEDGER_TABLES:
            attempt("runtime.%s.INSERT" % table, self.rt, "insert into email.%s overriding system value select * from email.%s limit 1;" % (table, table))
            attempt("runtime.%s.UPDATE" % table, self.rt, upd[table] + ";")
            attempt("runtime.%s.DELETE" % table, self.rt, "delete from email.%s;" % table)
            attempt("runtime.%s.TRUNCATE" % table, self.rt, "truncate email.%s cascade;" % table)
        attempt("runtime.create_table", self.rt, "create table email.x (a int);")
        attempt("runtime.disable_trigger", self.rt, "alter table email.send disable trigger send_guard;")
        attempt("runtime.internal_function", self.rt, "select email._log(%s, 'FORGED', 'ACCEPTED', 'ACCEPTED', 'x', '', now());" % a01)
        attempt("runtime.replace_function", self.rt, "create or replace function email._find_send(text, text, text) returns bigint language sql as 'select null::bigint';")
        attempt("runtime.set_role_owner", self.rt, "set role cyph_pem_owner;")
        attempt("owner.send.DELETE", self.owner, "delete from email.send where send_id = %s;" % a01)
        attempt("owner.send.TRUNCATE", self.owner, "truncate email.send cascade;")
        attempt("owner.send_history.UPDATE", self.owner, "update email.send_history set to_state = 'PREPARED' where send_id = %s;" % a01)
        attempt("owner.send_history.DELETE", self.owner, "delete from email.send_history where send_id = %s;" % a01)
        attempt("owner.send_history.TRUNCATE", self.owner, "truncate email.send_history;")
        attempt("owner.provider_event.UPDATE", self.owner, "update email.provider_event set disposition = 'APPLIED';")
        attempt("owner.provider_event.DELETE", self.owner, "delete from email.provider_event;")
        attempt("owner.provider_event.TRUNCATE", self.owner, "truncate email.provider_event;")
        self.refusal("H.auto", lambda: "auto_calls=%d" % self.auto())

    # ---- X: the state matrix (E-4) -----------------------------------------
    def section_matrix(self):
        self.say("\n===== X. Transition matrix =====")
        self.case("X", "E-4: every forbidden move is tried on a send in the starting state, directly, as the table owner")
        seed = {"PREPARED": self.new("XP")}
        seed["CLAIMED"] = self.new("XC")
        self.rt.q("select email.claim(:'s'::bigint, 'x-seed', to_timestamp(:'now'::bigint));", s=seed["CLAIMED"], now=runtime.now(self.run_dir))
        seed["ACCEPTED"] = self.accepted("XA")
        self.inject("reject_permanent:550 5.1.1 mailbox does not exist")
        seed["REJECTED"] = self.accepted("XR")
        self.inject("ambiguous_stored")
        seed["UNRESOLVED"] = self.accepted("XU")
        for label, state, etype in (("XD", "DELIVERED", "delivered"), ("XB", "BOUNCED", "bounced"), ("XCO", "COMPLAINED", "complained")):
            seed[state] = self.accepted(label)
            worker.op_event(self.ctx, self.emit(label, etype))
        state_of = lambda sid: self.rt.one("select state from email.send where send_id = :'s'::bigint;", s=sid)

        def attempt(check, kind, dbh, sql, sid, **v):
            before = state_of(sid)
            try:
                r = dbh.q(sql, **v)
                res = r[0][0] if r and r[0] and r[0][0].startswith("NOT_CLAIMED") else "NOT REFUSED"
            except db.DbError as e:
                res = token(e)
            after = state_of(sid)
            self.row("transitions", check=check, kind=kind, result=res, state_after=after, state_unchanged="yes" if after == before else "NO")

        for frm in STATES:
            for to in STATES:
                if frm == to:
                    continue
                if (frm, to) in ALLOWED:
                    n = self.rt.one("select count(*) from email.send_history where from_state = :'f' and to_state = :'t';", f=frm, t=to)
                    self.row("transitions", check="%s->%s" % (frm, to), kind="allowed", result="SHOWN" if int(n) > 0 else "NOT SHOWN",
                             state_after="", state_unchanged="")
                else:
                    attempt("%s->%s" % (frm, to), "forbidden", self.owner, "update email.send set state = :'t' where send_id = :'s'::bigint;", seed[frm], t=to, s=seed[frm])
        retry = "update email.send set state = 'CLAIMED', temp_retry_count = temp_retry_count + 1, reject_kind = null, reject_reason = null, next_retry_at = null where send_id = :'s'::bigint;"
        attempt("REJECTED->CLAIMED[permanent]", "conditional", self.owner, retry, seed["REJECTED"], s=seed["REJECTED"])
        r03 = self.sends["R03"][3]
        attempt("REJECTED->CLAIMED[bound reached]", "conditional", self.owner, retry, r03, s=r03)
        attempt("REJECTED->CLAIMED[bound reached, by function]", "conditional", self.rt, "select email.claim_retry(:'s'::bigint, 'w1', to_timestamp(:'now'::bigint));", r03, s=r03, now=runtime.now(self.run_dir))
        xa, xp, xc, t06 = seed["ACCEPTED"], seed["PREPARED"], seed["CLAIMED"], self.sends["T06"][3]
        attempt("ACCEPTED[change idempotency key]", "conditional", self.owner, "update email.send set idempotency_key = 'pem-another-key' where send_id = :'s'::bigint;", xa, s=xa)
        attempt("PREPARED[change recipient]", "conditional", self.owner, "update email.send set recipient_norm = 'claims@pbm-two.example' where send_id = :'s'::bigint;", xp, s=xp)
        attempt("ACCEPTED[forge provider message id]", "conditional", self.owner, "update email.send set provider_message_id = 'msg-forged' where send_id = :'s'::bigint;", xa, s=xa)
        attempt("ACCEPTED-by-human->DELIVERED[no provider identifier]", "conditional", self.owner,
                "update email.send set state = 'DELIVERED', delivery_status = 'DELIVERED', delivery_reported_at = created_at where send_id = :'s'::bigint;", t06, s=t06)
        ts = "to_timestamp(:'now'::bigint)"
        now = runtime.now(self.run_dir)
        attempt("function:record_outcome on PREPARED", "function", self.rt, "select email.record_outcome(:'s'::bigint, 'w1', 'ACCEPTED', 'msg-x', null, %s);" % ts, xp, s=xp, now=now)
        attempt("function:record_outcome by a non-claimant", "function", self.rt, "select email.record_outcome(:'s'::bigint, 'intruder', 'ACCEPTED', 'msg-x', null, %s);" % ts, xc, s=xc, now=now)
        attempt("function:begin_provider_call on ACCEPTED", "function", self.rt, "select email.begin_provider_call(:'s'::bigint, 'w1', %s);" % ts, xa, s=xa, now=now)
        attempt("function:claim on ACCEPTED", "function", self.rt, "select email.claim(:'s'::bigint, 'w1', %s);" % ts, xa, s=xa, now=now)
        attempt("function:resolve_unresolved on ACCEPTED", "function", self.rt,
                "select email.resolve_unresolved(:'s'::bigint, 'STATUS_QUERY', 'REJECTED', 'TEMPORARY', null, 'x', 'w1', null, %s);" % ts, xa, s=xa, now=now)
        attempt("function:begin_reconcile_retry on PREPARED", "function", self.rt, "select email.begin_reconcile_retry(:'s'::bigint, 'w1', %s);" % ts, xp, s=xp, now=now)
        attempt("function:resolve by status query without provider identifier", "function", self.rt,
                "select email.resolve_unresolved(:'s'::bigint, 'STATUS_QUERY', 'ACCEPTED', null, null, null, 'w1', null, %s);" % ts, seed["UNRESOLVED"], s=seed["UNRESOLVED"], now=now)

    # ---- Z: totals ---------------------------------------------------------
    def section_totals(self):
        self.say("\n===== Z. Totals =====")
        z = lambda check, result: self.row("totals", check=check, result=result)
        tot = self.sim(op="ctl_counts")
        msgs = self.sim(op="ctl_messages")["messages"]
        self.say("  SIMULATOR COUNTS (kept separately): send calls received = %(send_calls_received)d; send calls dropped before receipt = "
                 "%(send_calls_dropped_before_receipt)d; status queries = %(status_queries)d; messages held = %(messages_held)d" % tot)
        z("Z01 simulator totals", "calls_received=%(send_calls_received)d calls_dropped=%(send_calls_dropped_before_receipt)d status_queries=%(status_queries)d messages_held=%(messages_held)d" % tot)
        led = self.rt.q("select idempotency_key, state, coalesce(provider_message_id, ''), provider_calls from email.send order by send_id;")
        keys = {r[0] for r in led}
        per_key = {}
        for m in msgs:
            per_key[m["ref"]] = per_key.get(m["ref"], 0) + 1
        z("Z02 most messages the simulator holds for any one ledger key", max([per_key.get(k, 0) for k in keys] or [0]))
        with_id = [r for r in led if r[2]]
        good = sum(1 for r in with_id if [m["ref"] for m in msgs if m["provider_message_id"] == r[2]] == [r[0]] and per_key.get(r[0]) == 1)
        z("Z03 ledger records with a provider identifier that match exactly one held message", "%d of %d" % (good, len(with_id)))
        z("Z04 held messages with no ledger record (simulator rule tests only)", "%d (%s)" % (
            sum(1 for m in msgs if m["ref"] not in keys), " ".join(sorted({m["ref"] for m in msgs if m["ref"] not in keys}))))
        no_msg = [r for r in led if per_key.get(r[0], 0) == 0]
        z("Z05 ledger records for which the simulator holds no message", "%d (%s)" % (len(no_msg), " ".join(
            "%s=%d" % (s, sum(1 for r in no_msg if r[1] == s)) for s in STATES if any(r[1] == s for r in no_msg))))
        z("Z06 ledger records by state", " ".join("%s=%d" % (s, sum(1 for r in led if r[1] == s)) for s in STATES))
        sim_for_ledger = 0
        for k in keys:
            c = self.sim(op="ctl_counts", key=k)
            sim_for_ledger += c["send_calls_received"] + c["send_calls_dropped_before_receipt"]
        z("Z07 provider calls the ledger says it started vs calls the simulator saw or dropped for ledger keys",
          "ledger=%d simulator=%d" % (sum(int(r[3]) for r in led), sim_for_ledger))
        z("Z08 accepted records carrying any delivery field", self.rt.one(
            "select count(*) from email.send where state = 'ACCEPTED' and (delivery_status is not null or delivery_reported_at is not null);"))
        for fh, _ in self.files.values():
            fh.flush()
        self.logf.flush()
        blob = ""
        for name in ("campaign.log", "worker.log", "simulator_journal.jsonl"):
            with open(os.path.join(self.ev, name), encoding="utf-8") as fh:
                blob += fh.read()
        def in_ledger(text):
            return int(self.rt.one("select (select count(*) from email.send s where s::text ilike :'p') + (select count(*) from email.send_history h where h::text ilike :'p')"
                                   " + (select count(*) from email.provider_event e where e::text ilike :'p');", p="%" + text + "%"))
        held = json.dumps(msgs)
        z("Z09 report content marker found in logs, simulator journal or ledger", blob.count(CONTENT_CANARY) + in_ledger(CONTENT_CANARY))
        z("Z10 provider-key canary (offered in the environment) found in logs, journal, ledger or held messages",
          (blob + held).count(KEY_CANARY) + in_ledger(KEY_CANARY))
        acc_ops = ("op=request", "op=claim", "op=provider_call", "op=run_due", "op=claim_retry", "op=register", "op=recover")
        with open(self.worker_log, encoding="utf-8") as fh:
            wl = fh.read().splitlines()
        z("Z11 acceptance-stage log lines that use a delivery word", sum(1 for l in wl if any(o + " " in l for o in acc_ops) and "deliver" in l.lower()))
        z("Z12 'sent successfully' anywhere in logs or ledger", blob.lower().count("sent successfully") + in_ledger("sent successfully"))
        z("Z13 history rows of an acceptance step that use a delivery word", self.rt.one(
            "select count(*) from email.send_history where (op like 'OUTCOME%' or op like 'RESOLVE%' or op in ('REQUEST', 'CLAIM', 'PROVIDER_CALL')) and (detail ilike '%deliver%' and detail not ilike '%cannot%');"))

    # ---- exports (compared between campaigns; no expected file) ------------
    def exports(self):
        trial = "s.report_id like 'RPT-C01-%'"
        ts = lambda c: "coalesce(to_char(%s at time zone 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"'), '')" % c
        self.dump("ledger_sends",
                  "select s.report_id, v.version_no, s.recipient_norm, s.recipient_as_requested, s.pharmacy_id, s.delivery_mode, s.reply_to, s.rendered_sha256,"
                  " s.idempotency_key, s.state, case when %s then 'wA-or-wB' else coalesce(s.claimed_by, '') end as claimed_by, s.provider_calls, s.temp_retry_count,"
                  " coalesce(s.acceptance_basis, '') as acceptance_basis, %s as acceptance_recorded_at, coalesce(s.provider_message_id, '') as provider_message_id,"
                  " coalesce(s.reject_kind, '') as reject_kind, coalesce(s.reject_reason, '') as reject_reason, coalesce(s.unresolved_reason, '') as unresolved_reason,"
                  " coalesce(s.delivery_status, '') as delivery_status, %s as delivery_reported_at,"
                  " coalesce((select p.report_id || ' v' || pv.version_no from email.send p join email.report_version pv using (report_id, content_sha256) where p.send_id = s.predecessor_send_id), '') as predecessor"
                  " from email.send s join email.report_version v using (report_id, content_sha256) order by s.report_id, v.version_no, s.recipient_norm, s.send_id"
                  % (trial, ts("s.acceptance_recorded_at"), ts("s.delivery_reported_at")))
        self.dump("ledger_history",
                  "select s.report_id, v.version_no, h.seq, h.op, coalesce(h.from_state, '') as from_state, h.to_state, h.actor, h.detail, %s as at_simulated"
                  " from email.send_history h join email.send s using (send_id) join email.report_version v using (report_id, content_sha256)"
                  " where not %s order by s.report_id, v.version_no, s.send_id, h.seq" % (ts("h.at"), trial))
        self.dump("provider_events",
                  "select e.provider_event_id, e.provider_message_id, e.event_type, %s as occurred_at, e.disposition, coalesce(s.report_id, '') as report_id"
                  " from email.provider_event e left join email.send s using (send_id) order by e.event_seq" % ts("e.occurred_at"))
        with open(os.path.join(self.actual, "provider_messages.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            cols = ["provider_message_id", "ref", "to", "from", "reply_to", "subject", "mode", "attachment_name", "attachment_sha256", "attachment_size",
                    "payload_sha256", "delivery"]
            w.writerow(cols)
            for m in self.sim(op="ctl_messages")["messages"]:
                w.writerow([m[c] for c in cols])

    def dump(self, name, sql):
        cols, rows = self.rt.table(sql + ";")
        with open(os.path.join(self.actual, name + ".csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(cols)
            w.writerows(rows)

    def histories(self):
        for label in sorted(self.sends):
            report, sha, rcpt, _ = self.sends[label]
            ops = self.rt.one("select coalesce(string_agg(h.op, '>' order by s.send_id, h.seq), '') from email.send_history h join email.send s using (send_id)"
                              " where s.report_id = :'r' and s.content_sha256 = :'h' and s.recipient_norm = :'c';", r=report, h=sha, c=rcpt)
            self.row("histories", check=label, ops=ops)

    # ---- Q (RW-1): a status query that gets no usable answer ----------------
    def qrow(self, check, label, result):
        report, sha, rcpt, _ = self.sends[label]
        rows = self.pair_rows(label)
        r = rows[0] if rows else {}
        detail = {"REJECTED": "%s:%s" % (r.get("reject_kind"), r.get("reject_reason")), "UNRESOLVED": r.get("unresolved_reason")}.get(
            r.get("state"), r.get("acceptance_basis") or "")
        c = self.sim(op="ctl_counts", key=key_for(report, sha, rcpt))
        self.row("status_faults", check=check, result=result, state=r.get("state", ""), detail=detail, ledger_rows=len(rows),
                 ledger_calls=sum(int(x["provider_calls"]) for x in rows), sim_calls=c["send_calls_received"],
                 sim_dropped=c["send_calls_dropped_before_receipt"], sim_messages=c["messages_held"],
                 sim_status_queries=c["status_queries"], sim_status_without_usable_answer=c["status_queries_without_usable_answer"])

    def status_fault_case(self, q, sid, prefix, never_received):
        """Two failed status queries, the automatic pass at once and after the retry delay, then a clean query."""
        rec = lambda: worker.op_reconcile(self.ctx, sid, "status")["result"]
        self.sim(op="ctl_inject_status", faults=["status_no_answer"])
        self.qrow(q + ".1", q, "%s status_no_answer=%s auto_calls=%d" % (prefix, rec(), self.auto()))
        self.sim(op="ctl_inject_status", faults=["status_unreadable"])
        self.qrow(q + ".2", q, "status_unreadable=%s auto_calls=%d" % (rec(), self.auto()))
        self.tick(60)
        a = self.auto()
        self.tick(3600)
        self.qrow(q + ".3", q, "after_60s auto_calls=%d after_3600s auto_calls=%d" % (a, self.auto()))
        self.qrow(q + ".4", q, "clean_status=%s" % rec())
        if never_received:
            self.tick(60)
            self.qrow(q + ".5", q, "after_60s auto_calls=%d" % self.auto())

    def section_status_faults(self):
        self.say("\n===== Q. RW-1: a status query that gets no usable answer =====")
        # The state-matrix section leaves one send parked in PREPARED (its seed XP). The automatic pass
        # would rightly send it. It is sent here, once and in the open, so that every "auto_calls"
        # figure below counts only what the case itself caused.
        self.case("Q00", "housekeeping: the parked PREPARED seed of the state matrix is sent by one automatic pass")
        self.row("simulator_status", check="Q00.0", result="parked_PREPARED_seed_XP auto_calls=%d then_auto_calls=%d" % (self.auto(), self.auto()))
        self.case("Q00", "the simulator can fail a status query: no answer, and an unreadable answer")
        for i, fault in enumerate(("status_no_answer", "status_unreadable"), 1):
            self.sim(op="ctl_inject_status", faults=[fault])
            kind, _ = transport.call(self.ctx.target, {"op": "status", "ref": "sim-s03"})
            self.row("simulator_status", check="Q00.%d" % i, result="%s sender_sees=%s" % (fault, kind))
        kind, reply = transport.call(self.ctx.target, {"op": "status", "ref": "sim-s03"})
        self.row("simulator_status", check="Q00.3", result="next_status_query sender_sees=%s found=%s" % (kind, (reply or {}).get("found")))
        for q, fault, later, title in (("Q01", "lost_response", 0, "accepted, answer lost; inside the key window"),
                                       ("Q02", "drop_before_receipt", 0, "never received; inside the key window"),
                                       ("Q03", "lost_response", 90000, "accepted, answer lost; after the key window"),
                                       ("Q04", "drop_before_receipt", 90000, "never received; after the key window")):
            self.case(q, title + "; the status query gets no usable answer")
            sid, r = self.timeout(q, fault)
            self.tick(later)
            self.status_fault_case(q, sid, r + (" after_25h" if later else ""), fault == "drop_before_receipt")
        for q, point, later, title in (("Q05", "after_provider_call", 0, "abandoned claim (killed after the provider call); inside the key window"),
                                       ("Q06", "after_claim", 0, "abandoned claim (killed before the provider call)"),
                                       ("Q07", "after_provider_call", 90000, "abandoned claim (killed after the provider call); after the key window")):
            self.case(q, title + "; the status query gets no usable answer")
            sid, r = self.crash(q, point)
            self.tick(301)
            r += " recovered=%d" % worker.op_recover(self.ctx)["count"]
            self.tick(later)
            self.status_fault_case(q, sid, r + (" after_25h" if later else ""), point == "after_claim")

    def histories_added(self):
        for label in sorted(l for l in self.sends if l.startswith("Q")):
            report, sha, rcpt, _ = self.sends[label]
            ops = self.rt.one("select coalesce(string_agg(h.op, '>' order by s.send_id, h.seq), '') from email.send_history h join email.send s using (send_id)"
                              " where s.report_id = :'r' and s.content_sha256 = :'h' and s.recipient_norm = :'c';", r=report, h=sha, c=rcpt)
            self.row("histories", check=label, ops=ops)

    def section_totals_added(self):
        self.say("\n===== N. Totals at the end of the run (after section Q) =====")
        n = lambda check, result: self.row("totals_rw1", check=check, result=result)
        tot = self.sim(op="ctl_counts")
        msgs = self.sim(op="ctl_messages")["messages"]
        self.say("  SIMULATOR COUNTS (kept separately): send calls received = %(send_calls_received)d; send calls dropped before receipt = "
                 "%(send_calls_dropped_before_receipt)d; status queries = %(status_queries)d, of which without a usable answer = "
                 "%(status_queries_without_usable_answer)d; messages held = %(messages_held)d" % tot)
        n("N01 simulator totals at the end of the run", "calls_received=%(send_calls_received)d calls_dropped=%(send_calls_dropped_before_receipt)d "
          "status_queries=%(status_queries)d status_queries_without_usable_answer=%(status_queries_without_usable_answer)d messages_held=%(messages_held)d" % tot)
        led = self.rt.q("select idempotency_key, state, coalesce(provider_message_id, ''), provider_calls from email.send order by send_id;")
        keys, per_key = {r[0] for r in led}, {}
        for m in msgs:
            per_key[m["ref"]] = per_key.get(m["ref"], 0) + 1
        n("N02 most messages the simulator holds for any one ledger key", max([per_key.get(k, 0) for k in keys] or [0]))
        with_id = [r for r in led if r[2]]
        good = sum(1 for r in with_id if [m["ref"] for m in msgs if m["provider_message_id"] == r[2]] == [r[0]] and per_key.get(r[0]) == 1)
        n("N03 ledger records with a provider identifier that match exactly one held message", "%d of %d" % (good, len(with_id)))
        n("N04 ledger records by state", " ".join("%s=%d" % (s, sum(1 for r in led if r[1] == s)) for s in STATES))
        sim_for_ledger = 0
        for k in keys:
            c = self.sim(op="ctl_counts", key=k)
            sim_for_ledger += c["send_calls_received"] + c["send_calls_dropped_before_receipt"]
        n("N05 provider calls the ledger says it started vs calls the simulator saw or dropped for ledger keys",
          "ledger=%d simulator=%d" % (sum(int(r[3]) for r in led), sim_for_ledger))
        n("N06 history rows recording a status query with no usable answer", self.rt.one(
            "select count(*) from email.send_history where op = 'STILL_UNRESOLVED' and detail = 'status query gave no usable answer';"))

    def close(self, status):
        try:
            self.sim(op="ctl_shutdown")
            self.sim_proc.wait(timeout=10)
        except Exception:
            self.sim_proc.kill()
        for fh, _ in self.files.values():
            fh.close()
        v = self.rt.versions()
        with open(os.path.join(self.ev, "environment.txt"), "w") as fh:
            fh.write("started_utc=%s\nfinished_utc=%s\n" % (self.started.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                                           datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
            fh.write("identity=%s\nserver_version=%s\nserver_version_num=%s\nclient=%s\nendpoint_kind=%s\n" % (
                self.identity, v["server_version"], v["server_version_num"], v["client"], v["endpoint_kind"]))
            fh.write("python=%s\nconcurrency_trials=%d\nsimulated_clock_start=%d\nsimulated_clock_end=%d\nstatus=%s\n" % (
                sys.version.split()[0], TRIALS, runtime.T0, runtime.now(self.run_dir), status))
        shutil.rmtree(self.run_dir, ignore_errors=True)
        self.logf.close()


def run(ev_dir, extra_sql=None, expected=None):
    if os.path.exists(ev_dir):
        raise SystemExit("REFUSED: %s already exists" % ev_dir)
    os.makedirs(ev_dir)
    c = Campaign(os.path.abspath(ev_dir), extra_sql)
    errors = 0
    try:
        for section in (c.section_simulator, c.section_identity, c.section_rejections, c.section_timeouts, c.section_crash, c.section_events,
                        c.section_concurrency, c.section_writes, c.section_matrix, c.histories, c.section_totals,
                        c.section_status_faults, c.histories_added, c.section_totals_added, c.exports):
            try:
                section()
            except Exception:
                errors += 1
                c.say("SECTION ERROR in %s:\n%s" % (section.__name__, traceback.format_exc()))
    finally:
        c.close("sections_with_errors=%d" % errors)
    print()
    rc = check_expectations.check(expected or os.path.join(FIX, "expected"), os.path.join(ev_dir, "actual"),
                                  out=open(os.path.join(ev_dir, "expectations.log"), "w"))
    with open(os.path.join(ev_dir, "expectations.log")) as fh:
        sys.stdout.write(fh.read())
    if errors:
        print("CAMPAIGN: %d section(s) raised an error (see campaign.log)" % errors)
    return 1 if (rc or errors) else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1]))

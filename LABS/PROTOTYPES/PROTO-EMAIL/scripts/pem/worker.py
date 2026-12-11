"""The sender. Each operation is one small step against the ledger, and at
most one call to the provider. The ledger decides; this code obeys it.

Wording rule (E-11): a message the provider took is "accepted". Nothing in
this file calls it anything else. Delivery is known only from provider events.
"""
import hashlib
import json
import os
import signal
import sys

from . import render, runtime, transport
from .classify import classify
from .db import DbError, connect

TS = "to_timestamp(:'now'::bigint)"
COLS = ["send_id", "pharmacy_id", "report_id", "content_sha256", "recipient_norm", "delivery_mode", "from_address", "reply_to",
        "subject", "rendered_sha256", "idempotency_key", "state"]


class Ctx:
    def __init__(self, run_dir, report_store, log_path, worker="w1", db=None):
        self.run_dir, self.report_store, self.log_path, self.worker = run_dir, report_store, log_path, worker
        self.target = runtime.target(run_dir)
        transport.validate_target(self.target)          # a non-local target is refused before the database or any socket is touched
        self.db = db or connect("runtime", appname="pem-worker-" + worker)

    def now(self):
        return runtime.now(self.run_dir)

    def log(self, op, **kv):
        """One line per step. Never the report content, never the message body."""
        line = "sim_time=%d worker=%s op=%s %s\n" % (self.now(), self.worker, op, " ".join("%s=%s" % (k, json.dumps(v) if isinstance(v, (list, dict)) or " " in str(v) else v) for k, v in kv.items()))
        fd = os.open(self.log_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(fd, line.encode("utf-8"))
        finally:
            os.close(fd)


def find_content(store, sha):
    for name in sorted(os.listdir(store)):
        with open(os.path.join(store, name), "rb") as fh:
            data = fh.read()
        if hashlib.sha256(data).hexdigest() == sha:
            return data
    raise RuntimeError("no stored report content with that hash")


def _load(ctx, send_id):
    rows = ctx.db.q("select %s from email.send where send_id = :'s'::bigint;" % ", ".join(COLS), s=send_id)
    return dict(zip(COLS, rows[0])) if rows else None


def _payload(ctx, s):
    content = find_content(ctx.report_store, s["content_sha256"]) if s["delivery_mode"] == "ATTACHMENT" else None
    payload = render.render(s["from_address"], s["reply_to"], s["recipient_norm"], s["subject"], s["report_id"],
                            s["content_sha256"], s["delivery_mode"], content)
    if render.canonical_sha256(payload) != s["rendered_sha256"]:
        raise RuntimeError("rendered message does not match the hash in the ledger; not calling the provider")
    return payload


def _hold(point):
    """TEST HOOK for the crash cases: announce the point reached, then stop until killed."""
    print("HOLD " + point, flush=True)
    while True:
        signal.pause()


def op_register(ctx, report, content_path):
    with open(content_path, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    try:
        no = ctx.db.one("select email.register_report_version(:'r', :'h', %s);" % TS, r=report, h=sha, now=ctx.now())
    except DbError as e:
        return {"result": "REFUSED:" + e.token}
    ctx.log("register", report=report, report_ref="sha256:" + sha, version_no=no)
    return {"result": "REGISTERED", "version_no": int(no), "content_sha256": sha}


def op_request(ctx, pharmacy, report, content_path, recipient, mode, reply_to=None, from_address=None):
    with open(content_path, "rb") as fh:
        content = fh.read()
    sha = hashlib.sha256(content).hexdigest()
    ph = ctx.db.q("select name, from_address, reply_to from email.pharmacy where pharmacy_id = :'p';", p=pharmacy)
    name, own_from, own_reply = ph[0] if ph else ("", "", "")
    from_address, reply_to = from_address or own_from, reply_to or own_reply
    subject = render.subject_for(report, name)
    try:
        payload = render.render(from_address, reply_to, recipient.strip(" \t\r\n").lower(), subject, report, sha, mode, content)
        row = ctx.db.q("select o_send_id, o_outcome, o_state, o_key from email.request_send(:'ph', :'rep', :'sha', :'rcpt', :'frm', :'rto',"
                       " :'mode', :'subj', :'rsha', :'actor', %s);" % TS, ph=pharmacy, rep=report, sha=sha, rcpt=recipient, frm=from_address,
                       rto=reply_to, mode=mode, subj=subject, rsha=render.canonical_sha256(payload), actor=ctx.worker, now=ctx.now())[0]
    except ValueError:
        res = {"result": "REFUSED:BAD_MODE"}
    except DbError as e:
        res = {"result": "REFUSED:" + e.token}
    else:
        res = {"result": row[1], "send_id": int(row[0]), "state": row[2], "idempotency_key": row[3]}
    ctx.log("request", pharmacy=pharmacy, report=report, report_ref="sha256:" + sha, mode=mode, **res)
    return res


def _deliver(ctx, send_id, hold=None):
    s = _load(ctx, send_id)
    payload = _payload(ctx, s)
    if hold == "after_claim":
        _hold(hold)
    ctx.db.q("select email.begin_provider_call(:'s'::bigint, :'w', %s);" % TS, s=send_id, w=ctx.worker, now=ctx.now())
    kind, reply = transport.call(ctx.target, {"op": "send", "idempotency_key": s["idempotency_key"], "payload": payload})
    if hold == "after_provider_call":
        _hold(hold)
    outcome, mid, reason = classify(kind, reply)
    state = ctx.db.one("select email.record_outcome(:'s'::bigint, :'w', :'o', nullif(:'m', ''), nullif(:'r', ''), %s);" % TS,
                       s=send_id, w=ctx.worker, o=outcome, m=mid or "", r=reason or "", now=ctx.now())
    res = {"result": outcome, "send_id": int(send_id), "state": state}
    ctx.log("provider_call", send_id=send_id, key=s["idempotency_key"], outcome=outcome, provider_message_id=mid or "-", reason=reason or "-")
    return res


def op_send(ctx, send_id, hold=None):
    r = ctx.db.one("select email.claim(:'s'::bigint, :'w', %s);" % TS, s=send_id, w=ctx.worker, now=ctx.now())
    if r != "CLAIMED":
        ctx.log("claim", send_id=send_id, result=r)
        return {"result": r, "send_id": int(send_id)}
    return _deliver(ctx, send_id, hold)


def op_run_due(ctx):
    """The ordinary automatic pass: new sends, and due retries of confirmed temporary rejections. Nothing else."""
    done = []
    for (sid,) in ctx.db.q("select send_id from email.send where state = 'PREPARED' order by send_id;"):
        done.append(op_send(ctx, sid))
    due = ctx.db.q("select send_id from email.send where state = 'REJECTED' and reject_kind = 'TEMPORARY' and next_retry_at <= %s"
                   " and temp_retry_count < (select value from email.setting where name = 'temp_retry_bound') order by send_id;" % TS, now=ctx.now())
    for (sid,) in due:
        r = ctx.db.one("select email.claim_retry(:'s'::bigint, :'w', %s);" % TS, s=sid, w=ctx.worker, now=ctx.now())
        done.append(_deliver(ctx, sid) if r == "CLAIMED" else {"result": r, "send_id": int(sid)})
    calls = sum(1 for d in done if not d["result"].startswith("NOT_CLAIMED"))
    ctx.log("run_due", provider_calls_started=calls)
    return {"result": "RAN", "provider_calls_started": calls, "actions": done}


def op_retry(ctx, send_id):
    """One retry of a confirmed temporary rejection, if the ledger allows it now."""
    r = ctx.db.one("select email.claim_retry(:'s'::bigint, :'w', %s);" % TS, s=send_id, w=ctx.worker, now=ctx.now())
    if r != "CLAIMED":
        ctx.log("claim_retry", send_id=send_id, result=r)
        return {"result": r, "send_id": int(send_id)}
    return _deliver(ctx, send_id)


def _resolve(ctx, send_id, method, result, kind="", mid="", reason="", actor=None, why=""):
    actor = ctx.worker if actor is None else actor
    return ctx.db.one("select email.resolve_unresolved(:'s'::bigint, :'m', :'res', nullif(:'k', ''), nullif(:'mid', ''), nullif(:'r', ''),"
                      " :'a', nullif(:'why', ''), %s);" % TS, s=send_id, m=method, res=result, k=kind, mid=mid, r=reason,
                      a=actor, why=why, now=ctx.now())


def op_reconcile(ctx, send_id, method):
    """Resolve an UNRESOLVED send from provider evidence: a same-key retry, or a status query."""
    s = _load(ctx, send_id)
    try:
        if s is None or s["state"] != "UNRESOLVED":
            res = {"result": "REFUSED:NOT_UNRESOLVED"}
        elif method == "retry":
            payload = _payload(ctx, s)
            ctx.db.q("select email.begin_reconcile_retry(:'s'::bigint, :'w', %s);" % TS, s=send_id, w=ctx.worker, now=ctx.now())
            outcome, mid, reason = classify(*transport.call(ctx.target, {"op": "send", "idempotency_key": s["idempotency_key"], "payload": payload}))
            if outcome == "ACCEPTED":
                res = {"result": "RESOLVED", "state": _resolve(ctx, send_id, "SAME_KEY_RETRY", "ACCEPTED", mid=mid)}
            elif outcome == "REJECTED_PERMANENT":
                res = {"result": "RESOLVED", "state": _resolve(ctx, send_id, "SAME_KEY_RETRY", "REJECTED", kind="PERMANENT", reason=reason)}
            else:
                detail = "same-key retry settled nothing: %s %s" % (outcome, reason)
                res = {"result": "STILL_UNRESOLVED", "state": ctx.db.one("select email.note_still_unresolved(:'s'::bigint, :'w', :'d', %s);" % TS,
                                                                         s=send_id, w=ctx.worker, d=detail, now=ctx.now())}
        elif method == "status":
            kind, reply = transport.call(ctx.target, {"op": "status", "ref": s["idempotency_key"]})
            if kind == "reply" and reply.get("found") is True and reply.get("provider_message_id"):
                res = {"result": "RESOLVED", "state": _resolve(ctx, send_id, "STATUS_QUERY", "ACCEPTED", mid=reply["provider_message_id"])}
            elif kind == "reply" and reply.get("found") is False:
                res = {"result": "RESOLVED", "state": _resolve(ctx, send_id, "STATUS_QUERY", "REJECTED", kind="TEMPORARY",
                                                               reason="NOT_RECEIVED: the provider holds no message for this reference")}
            else:
                res = {"result": "STILL_UNRESOLVED", "state": ctx.db.one("select email.note_still_unresolved(:'s'::bigint, :'w', :'d', %s);" % TS,
                                                                         s=send_id, w=ctx.worker, d="status query gave no usable answer", now=ctx.now())}
        else:
            res = {"result": "REFUSED:BAD_METHOD"}
    except DbError as e:
        res = {"result": "REFUSED:" + e.token}
    ctx.log("reconcile", send_id=send_id, method=method, **res)
    return res


def op_human(ctx, send_id, decision, who, why):
    try:
        res = {"result": "RESOLVED", "state": _resolve(ctx, send_id, "HUMAN_DECISION", decision, actor=who, why=why)}
    except DbError as e:
        res = {"result": "REFUSED:" + e.token}
    ctx.log("human_decision", send_id=send_id, decision=decision, who=who, **res)
    return res


def op_recover(ctx):
    n = int(ctx.db.one("select email.recover_abandoned(:'w', %s);" % TS, w=ctx.worker, now=ctx.now()))
    ctx.log("recover", abandoned_claims_marked_unresolved=n)
    return {"result": "RECOVERED", "count": n}


def op_event(ctx, event):
    """A delivery report from the provider (in the product: a webhook)."""
    try:
        d = ctx.db.one("select email.ingest_event(:'e', :'m', :'t', to_timestamp(:'occ'::bigint), %s);" % TS, e=event.get("provider_event_id", ""),
                       m=event.get("provider_message_id", ""), t=event.get("type", ""), occ=event.get("occurred_at", 0), now=ctx.now())
        res = {"result": d}
    except DbError as e:
        res = {"result": "REFUSED:" + e.token}
    ctx.log("provider_event", event_id=event.get("provider_event_id", ""), provider_message_id=event.get("provider_message_id", ""),
            type=event.get("type", ""), **res)
    return res


def op_resend(ctx, send_id, who, why):
    try:
        res = {"result": ctx.db.one("select email.resend_same_version(:'s'::bigint, :'a', :'why', %s);" % TS, s=send_id, a=who, why=why, now=ctx.now())}
    except DbError as e:
        res = {"result": "REFUSED:" + e.token}
    ctx.log("resend_request", send_id=send_id, who=who, **res)
    return res


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="PROTO-EMAIL worker. Every invocation runs the database guard first.")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--report-store", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--worker", default="w1")
    ap.add_argument("--ready-wait", action="store_true", help="print READY, then wait for one line on stdin before working")
    ap.add_argument("--hold", choices=["after_claim", "after_provider_call"], help="TEST HOOK: stop at this point until killed")
    sub = ap.add_subparsers(dest="op", required=True)
    p = sub.add_parser("register"); p.add_argument("report"); p.add_argument("content_path")
    for name in ("request", "submit"):
        p = sub.add_parser(name)
        for a in ("pharmacy", "report", "content_path", "recipient", "mode"):
            p.add_argument(a)
    for name in ("send", "retry"):
        p = sub.add_parser(name); p.add_argument("send_id")
    sub.add_parser("run-due"); sub.add_parser("recover")
    p = sub.add_parser("reconcile"); p.add_argument("send_id"); p.add_argument("method", choices=["retry", "status"])
    p = sub.add_parser("human"); p.add_argument("send_id"); p.add_argument("decision"); p.add_argument("who"); p.add_argument("why")
    p = sub.add_parser("event"); p.add_argument("event_json")
    p = sub.add_parser("resend"); p.add_argument("send_id"); p.add_argument("who"); p.add_argument("why")
    a = ap.parse_args(argv)
    try:
        ctx = Ctx(a.run_dir, a.report_store, a.log, a.worker)
    except transport.TransportRefused as e:
        print(json.dumps({"result": "REFUSED:" + str(e).split(":")[0]}))
        return 4
    if a.ready_wait:
        print("READY", flush=True)
        sys.stdin.readline()
    if a.op == "register":
        res = op_register(ctx, a.report, a.content_path)
    elif a.op == "request":
        res = op_request(ctx, a.pharmacy, a.report, a.content_path, a.recipient, a.mode)
    elif a.op == "submit":      # request, then send: what one worker does for one pair
        res = op_request(ctx, a.pharmacy, a.report, a.content_path, a.recipient, a.mode)
        if "send_id" in res:
            res = dict(op_send(ctx, res["send_id"], a.hold), request=res["result"])
    elif a.op == "send":
        res = op_send(ctx, a.send_id, a.hold)
    elif a.op == "retry":
        res = op_retry(ctx, a.send_id)
    elif a.op == "run-due":
        res = op_run_due(ctx)
    elif a.op == "recover":
        res = op_recover(ctx)
    elif a.op == "reconcile":
        res = op_reconcile(ctx, a.send_id, a.method)
    elif a.op == "human":
        res = op_human(ctx, a.send_id, a.decision, a.who, a.why)
    elif a.op == "event":
        res = op_event(ctx, json.loads(a.event_json))
    else:
        res = op_resend(ctx, a.send_id, a.who, a.why)
    print(json.dumps(res, sort_keys=True))
    return 0

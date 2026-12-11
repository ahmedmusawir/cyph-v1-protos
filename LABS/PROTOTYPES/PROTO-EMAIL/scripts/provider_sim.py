#!/usr/bin/env python3
"""The simulated mail provider. A separate local process; it has no database
access and knows nothing about the ledger. It listens on a Unix socket only.

Usage: provider_sim.py RUN_DIR JOURNAL_FILE

Its rules are ASSUMPTIONS about a real provider, not facts (see
SIMULATOR_ASSUMPTIONS.md, E-12):
  A-1  a repeated key with the same message, inside the retention window,
       returns the first answer and creates no second message
  A-2  a repeated key with a different message, inside the window, is a conflict
  A-3  after RETENTION_SECONDS the key is forgotten: the same key creates a
       NEW message
  A-4  a key is remembered only for a call that created a message
  A-5  a held message can be looked up by the sender's own reference

It counts separately: send calls it received, send calls dropped before it
received them, status queries, and messages it holds. "accepted" is the only
word it uses for a message it took; delivery is reported later, by events.

Faults are scripted by the suite, first in first out, one per send call:
  lost_response          the message is stored, no answer is returned
  drop_before_receipt    the call never reaches the provider
  reject_permanent:<r>   refused for good, with the reason
  reject_temporary:<r>   refused for now, with the reason
  ambiguous_stored       the message is stored, the answer is unreadable
  ambiguous_not_stored   nothing is stored, the answer is unreadable
A status query can be failed too (RW-1), from its own first-in-first-out list:
  status_no_answer       the query gets no answer
  status_unreadable      the query gets an unreadable answer
Time is the simulated clock in RUN_DIR/clock.
"""
import base64
import hashlib
import json
import os
import socket
import sys

RETENTION_SECONDS = 86400


def canonical_sha256(payload):
    p = dict(payload)
    if p.get("attachment"):
        raw = base64.b64decode(p["attachment"]["content_b64"])
        p["attachment"] = {"name": p["attachment"]["name"], "sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw)}
    return hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


class Sim:
    def __init__(self, run_dir, journal):
        self.run_dir, self.journal = run_dir, journal
        self.keys = {}        # idempotency key -> {first_seen, payload_sha256, reply}
        self.messages = []    # what the provider holds
        self.faults = []
        self.status_faults = []
        self.per_ref = {}     # reference -> {queries, failed}
        self.per_key = {}     # idempotency key -> {calls, dropped}
        self.totals = {"send_calls_received": 0, "send_calls_dropped_before_receipt": 0, "status_queries": 0,
                       "status_queries_without_usable_answer": 0, "events_emitted": 0}

    def now(self):
        with open(os.path.join(self.run_dir, "clock")) as fh:
            return int(fh.read().strip())

    def log(self, **rec):
        with open(self.journal, "a") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")

    def counts(self, key=None):
        if key is None:
            return dict(self.totals, messages_held=len(self.messages))
        k = self.per_key.get(key, {})
        r = self.per_ref.get(key, {})
        return {"send_calls_received": k.get("calls", 0), "send_calls_dropped_before_receipt": k.get("dropped", 0),
                "messages_held": sum(1 for m in self.messages if m["ref"] == key),
                "status_queries": r.get("queries", 0), "status_queries_without_usable_answer": r.get("failed", 0)}

    def send(self, req):
        """Returns the reply, or None for "no answer", or a str for an unreadable answer."""
        key, payload, now = req["idempotency_key"], req["payload"], self.now()
        fault = self.faults.pop(0) if self.faults else ""
        pk = self.per_key.setdefault(key, {"calls": 0, "dropped": 0})
        if fault == "drop_before_receipt":
            self.totals["send_calls_dropped_before_receipt"] += 1
            pk["dropped"] += 1
            self.log(op="send", key=key, at=now, fault=fault, result="never received")
            return None
        self.totals["send_calls_received"] += 1
        pk["calls"] += 1
        sha = canonical_sha256(payload)
        held = self.keys.get(key)
        if held and now < held["first_seen"] + RETENTION_SECONDS:
            if held["payload_sha256"] == sha:                                  # A-1
                result, reply = "same key, same message: first answer repeated", held["reply"]
            else:                                                              # A-2
                result, reply = "same key, different message: conflict", {"status": "conflict", "reason": "idempotency key reused with a different message"}
                self.log(op="send", key=key, at=now, fault=fault, result=result, payload_sha256=sha)
                return reply
        elif fault.startswith("reject_permanent:") or fault.startswith("reject_temporary:"):
            kind, reason = fault.split(":", 1)
            reply = {"status": "rejected", "kind": kind[len("reject_"):], "reason": reason}
            self.log(op="send", key=key, at=now, fault=fault, result="rejected", payload_sha256=sha)
            return reply
        elif fault == "ambiguous_not_stored":
            self.log(op="send", key=key, at=now, fault=fault, result="not stored; unreadable answer", payload_sha256=sha)
            return "<html><body>502 Bad Gateway</body></html>"
        else:                                                                  # a new key, or a forgotten one (A-3)
            mid = "msg-%06d" % (len(self.messages) + 1)
            att = payload.get("attachment")
            raw = base64.b64decode(att["content_b64"]) if att else None
            self.messages.append({"provider_message_id": mid, "ref": key, "received_at": now, "payload_sha256": sha,
                                  "from": payload["from"], "reply_to": payload["reply_to"], "to": payload["to"],
                                  "subject": payload["subject"], "body": payload["body"], "mode": payload["mode"],
                                  "attachment_name": att["name"] if att else "", "attachment_sha256": hashlib.sha256(raw).hexdigest() if att else "",
                                  "attachment_size": len(raw) if att else 0, "delivery": ""})
            reply = {"status": "accepted", "provider_message_id": mid}
            self.keys[key] = {"first_seen": now, "payload_sha256": sha, "reply": reply}
            result = "accepted as " + mid + (" (key had been forgotten)" if held else "")
        self.log(op="send", key=key, at=now, fault=fault, result=result, payload_sha256=sha)
        if fault == "lost_response":
            return None
        if fault == "ambiguous_stored":
            return "<html><body>502 Bad Gateway</body></html>"
        return reply

    def handle(self, req):
        op = req.get("op")
        if op == "send":
            return self.send(req)
        if op == "status":                                                     # A-5
            self.totals["status_queries"] += 1
            pr = self.per_ref.setdefault(req["ref"], {"queries": 0, "failed": 0})
            pr["queries"] += 1
            fault = self.status_faults.pop(0) if self.status_faults else ""
            if fault in ("status_no_answer", "status_unreadable"):
                self.totals["status_queries_without_usable_answer"] += 1
                pr["failed"] += 1
                self.log(op="status", ref=req["ref"], at=self.now(), fault=fault, result="no usable answer")
                return None if fault == "status_no_answer" else "<html><body>504 Gateway Timeout</body></html>"
            found = [m for m in self.messages if m["ref"] == req["ref"]]
            self.log(op="status", ref=req["ref"], at=self.now(), found=len(found))
            return {"found": bool(found), "count": len(found), "provider_message_id": found[0]["provider_message_id"] if found else None}
        # --- suite controls: not part of what a provider offers a sender ---
        if op == "ctl_inject":
            self.faults += list(req["faults"])
            return {"ok": True}
        if op == "ctl_clear_faults":
            n, self.faults = len(self.faults), []
            ns, self.status_faults = len(self.status_faults), []
            return {"cleared": n, "cleared_status": ns}
        if op == "ctl_inject_status":
            self.status_faults += list(req["faults"])
            return {"ok": True}
        if op == "ctl_counts":
            return self.counts(req.get("key"))
        if op == "ctl_messages":
            return {"messages": self.messages}
        if op == "ctl_emit":
            self.totals["events_emitted"] += 1
            mid = req.get("provider_message_id")
            for m in self.messages:
                if m["provider_message_id"] == mid:
                    m["delivery"] = req["type"]
            ev = {"provider_event_id": req.get("event_id") or "evt-%06d" % self.totals["events_emitted"],
                  "provider_message_id": mid, "type": req["type"], "occurred_at": self.now()}
            self.log(op="emit", at=self.now(), **{k: ev[k] for k in ("provider_event_id", "provider_message_id", "type")})
            return ev
        if op == "ctl_shutdown":
            return {"ok": True, "shutdown": True}
        return {"error": "unknown op"}


def main():
    run_dir, journal = sys.argv[1], sys.argv[2]
    path = os.path.join(run_dir, "sim.sock")
    sim = Sim(run_dir, journal)
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old = os.umask(0o077)
    srv.bind(path)
    os.umask(old)
    srv.listen(64)
    print("LISTENING unix:" + path, flush=True)
    while True:
        conn, _ = srv.accept()
        with conn:
            data = b""
            while not data.endswith(b"\n"):
                chunk = conn.recv(65536)
                if not chunk:
                    break
                data += chunk
            try:
                reply = sim.handle(json.loads(data.decode("utf-8")))
            except (ValueError, KeyError, TypeError) as e:
                reply = {"error": "bad request: %s" % type(e).__name__}
            if reply is not None:
                out = reply if isinstance(reply, str) else json.dumps(reply, sort_keys=True)
                try:
                    conn.sendall(out.encode("utf-8") + b"\n")
                except OSError:
                    pass
        if isinstance(reply, dict) and reply.get("shutdown"):
            break
    srv.close()
    os.remove(path)


if __name__ == "__main__":
    main()

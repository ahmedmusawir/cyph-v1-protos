"""Prepares the email (E-16): From, per-pharmacy Reply-To, recipient, subject,
body, and a reference to the report by hash. Attachment and link are both
represented behind one switch (delivery mode); neither is chosen.

The rendered message is deterministic: the same ledger record always renders
to the same bytes, so a retry carries the same body under the same key.
"""
import base64
import hashlib
import json

LINK_BASE = "https://reports.cyph-proto.test/r/"   # placeholder; nothing ever fetches it


def subject_for(report_id, pharmacy_name):
    return "Report %s from %s" % (report_id, pharmacy_name)


def render(from_address, reply_to, recipient, subject, report_id, content_sha256, mode, content=None):
    """Returns the provider payload. `content` (bytes) is needed only in ATTACHMENT mode."""
    lines = ["Report %s is %s." % (report_id, "attached" if mode == "ATTACHMENT" else "available at the link below"),
             "Report reference: sha256:%s" % content_sha256]
    attachment = None
    if mode == "LINK":
        lines.append(LINK_BASE + content_sha256)
    elif mode == "ATTACHMENT":
        if content is None or hashlib.sha256(content).hexdigest() != content_sha256:
            raise ValueError("attachment content does not match the report version hash")
        attachment = {"name": "report_%s.txt" % report_id, "content_b64": base64.b64encode(content).decode("ascii")}
    else:
        raise ValueError("unknown delivery mode")
    lines.append("Reply to this message to reach the pharmacy.")
    return {"from": from_address, "reply_to": reply_to, "to": recipient, "subject": subject,
            "body": "\n".join(lines) + "\n", "mode": mode, "report_ref": "sha256:" + content_sha256, "attachment": attachment}


def canonical_sha256(payload):
    """Hash of the rendered message. Attachment bytes enter as their own SHA-256 and size."""
    p = dict(payload)
    if p.get("attachment"):
        raw = base64.b64decode(p["attachment"]["content_b64"])
        p["attachment"] = {"name": p["attachment"]["name"], "sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw)}
    return hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()

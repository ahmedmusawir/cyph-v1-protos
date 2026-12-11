"""PLANTED DEFECT (control 3). Not part of the product path.

Identical to scripts/pem/classify.py except for the first rule: a timeout is
treated as a clean, temporary failure. The ordinary retry path then sends it
again. scripts/control_planted_defects.py copies the module to a temporary
directory, puts this file in place of pem/classify.py there, and runs the suite.
"""


def classify(kind, reply):
    if kind == "no_reply":
        return "REJECTED_TEMPORARY", None, "timeout treated as a failure (PLANTED DEFECT)"
    if kind == "reply":
        status = reply.get("status")
        if status == "accepted" and reply.get("provider_message_id"):
            return "ACCEPTED", reply["provider_message_id"], ""
        if status == "rejected" and reply.get("kind") == "permanent" and reply.get("reason"):
            return "REJECTED_PERMANENT", None, reply["reason"]
        if status == "rejected" and reply.get("kind") == "temporary" and reply.get("reason"):
            return "REJECTED_TEMPORARY", None, reply["reason"]
        if status == "conflict":
            return "UNRESOLVED", None, "AMBIGUOUS_ERROR: provider reports the key was used with a different message"
    return "UNRESOLVED", None, "AMBIGUOUS_ERROR"

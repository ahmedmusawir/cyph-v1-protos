"""What the sender concludes from one provider call.

Returns (outcome, provider_message_id, reason), outcome being one of
ACCEPTED, REJECTED_PERMANENT, REJECTED_TEMPORARY, UNRESOLVED.

The rule that matters: when the sender cannot know whether the provider has
the message, the outcome is UNRESOLVED. It is never a clean failure.
(Control 3 replaces this file with one that gets exactly that wrong.)
"""


def classify(kind, reply):
    if kind == "no_reply":
        return "UNRESOLVED", None, "TIMEOUT"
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

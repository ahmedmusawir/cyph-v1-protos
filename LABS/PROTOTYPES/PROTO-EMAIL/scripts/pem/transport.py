"""The ONLY transport in this package: the local simulator on a Unix socket.

validate_target() runs before any socket exists. A target that is not
"unix:" followed by an absolute path is refused there: a host name, an IP
address (loopback included), a URL. There is no TCP code path, no TLS, no
credential field and no provider key anywhere in this module (E-19).

A "timeout" is simulated: the peer closes without answering (E-21). The
sender then cannot tell whether the provider has the message.
"""
import json
import re
import socket


class TransportRefused(Exception):
    pass


def validate_target(target):
    m = re.fullmatch(r"unix:(/[^\x00]+)", target or "")
    if not m:
        raise TransportRefused("NON_LOCAL_TARGET: the only transport is the local simulator socket (unix:/absolute/path); refused: %r" % (target,))
    return m.group(1)


def call(target, request):
    """One request, one answer. Returns ("reply", dict), ("no_reply", None) or ("garbage", text)."""
    path = validate_target(target)                    # before any socket is created
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.settimeout(30)                              # safety net only; no test waits on it
        try:
            s.connect(path)
            s.sendall((json.dumps(request, sort_keys=True) + "\n").encode("utf-8"))
            s.shutdown(socket.SHUT_WR)
            data = b""
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                data += chunk
        except OSError:
            return "no_reply", None
    finally:
        s.close()
    if not data.strip():
        return "no_reply", None
    try:
        reply = json.loads(data.decode("utf-8"))
        if isinstance(reply, dict):
            return "reply", reply
    except ValueError:
        pass
    return "garbage", data.decode("utf-8", "replace")[:200]

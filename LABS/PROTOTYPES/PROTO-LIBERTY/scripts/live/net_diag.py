#!/usr/bin/env python3
"""Can this machine reach the one Liberty host at all? Name lookup, TCP connect and
TLS handshake only: NO HTTP request is sent and no credential leaves the machine.
Prints yes/no and error class names. Never the host, an address or a certificate field."""
import ipaddress
import os
import socket
import ssl
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import livelib  # noqa: E402


def main():
    u = urllib.parse.urlsplit(livelib.load_credentials()["LIBERTY_BASE_URL"])
    host, port = u.hostname, u.port or 443
    print("port is the standard https port: %s" % ("yes" if port == 443 else "no"))
    print("host is written as a name, not a number: %s" % ("yes" if not host.replace(".", "").isdigit() else "no"))
    print("host name has a dot and no space: %s" % ("yes" if "." in host and " " not in host else "no"))
    print("proxy variables set in this environment: %s" % (", ".join(sorted(k for k in os.environ if k.lower().endswith("_proxy"))) or "none"))
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except Exception as e:
        print("name lookup: FAILED (%s, code %s)" % (type(e).__name__, getattr(e, "errno", "?")))
        return 1
    addrs = sorted({i[4][0] for i in infos})
    kinds = sorted({"IPv6" if ":" in a else "IPv4" for a in addrs})
    print("name lookup: ok, %d address(es), %s, private or loopback: %s" % (
        len(addrs), "+".join(kinds), "yes" if any(ipaddress.ip_address(a).is_private or ipaddress.ip_address(a).is_loopback for a in addrs) else "no"))
    ok = False
    for fam, typ, proto, _, sa in infos:
        s = socket.socket(fam, typ, proto)
        s.settimeout(10)
        try:
            s.connect(sa)
            print("TCP connect (%s): ok" % ("IPv6" if fam == socket.AF_INET6 else "IPv4"))
            try:
                with ssl.create_default_context().wrap_socket(s, server_hostname=host) as t:
                    print("TLS handshake with certificate check: ok (%s)" % t.version())
                    ok = True
            except Exception as e:
                print("TLS handshake with certificate check: FAILED (%s)" % type(e).__name__)
            break
        except Exception as e:
            print("TCP connect (%s): FAILED (%s)" % ("IPv6" if fam == socket.AF_INET6 else "IPv4", type(e).__name__))
        finally:
            try:
                s.close()
            except Exception:
                pass
    return 0 if ok else 1


if __name__ == "__main__":
    livelib.safe_main(main)

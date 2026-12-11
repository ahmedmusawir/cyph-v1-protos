"""The importer's side of the simulated feed. GET only, and only to the literal
address 127.0.0.1 over plain HTTP on the local machine (Part A has no network).
The check is made on the text of the address, before any name lookup or socket."""
import base64
import http.client
import re
import urllib.parse


class FeedRefused(Exception):
    """The address is not the local simulated feed. Raised before any connection."""


class FeedError(Exception):
    """The feed answered with an error, or the page did not arrive whole."""


def validate_address(url):
    """Returns (port, base path). Refuses anything but http://127.0.0.1:PORT[/path]."""
    m = re.fullmatch(r"http://127\.0\.0\.1:([0-9]{1,5})(/[A-Za-z0-9_/-]*)?", url or "")
    if not m or not 1 <= int(m.group(1)) <= 65535:
        raise FeedRefused("feed address refused: only http://127.0.0.1:PORT on this machine is allowed")
    return int(m.group(1)), (m.group(2) or "").rstrip("/")


def get_page(url, account, pair, start, end, page_size, page):
    """One page as raw bytes. Sign-in as in Frank's client: Basic, plus Customer = base64('NPI:key')."""
    port, base = validate_address(url)
    query = urllib.parse.urlencode({"StartDate": start + "T00:00:00.000Z", "EndDate": end + "T23:59:59.999Z",
                                    "PageSize": page_size, "Page": page})
    headers = {"Authorization": "Basic " + base64.b64encode(("%s:%s" % (account["username"], account["password"])).encode()).decode(),
               "Customer": base64.b64encode(("%s:%s" % (pair["npi"], pair["customer_key"])).encode()).decode(),
               "Accept": "application/json"}
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    try:
        conn.request("GET", base + "/claims?" + query, headers=headers)
        resp = conn.getresponse()
        if resp.status != 200:
            raise FeedError("the feed returned an error")
        try:
            return resp.read()
        except http.client.IncompleteRead:
            raise FeedError("a page arrived cut short")
    except (ConnectionError, OSError, http.client.HTTPException):
        raise FeedError("the feed returned an error")
    finally:
        conn.close()

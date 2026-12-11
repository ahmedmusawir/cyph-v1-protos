"""Part B and C shared code: where real data may live, the credentials file, the
request guard and the one HTTP client allowed to reach the live service.

Rules enforced here (Addendum 02, sections 4 and 5; REQUEST_PLAN.md section 3):
  - GET only, HTTPS only, one host (from the credentials file), one path, four
    parameter names; redirects are not followed; certificate checking is the
    Python default and is never switched off
  - at most 40 requests across all runs, at least 2 seconds apart
  - 401, 403 or 429 writes a stop marker; while it exists no request is made
  - raw responses are written to the live folder only; nothing real is printed
  - no credential value is printed, logged or put on a command line
A dry run (LIBERTY_DRYRUN_DIR set) uses invented pages and never opens a socket
or the credentials file.
"""
import base64
import csv
import datetime
import json
import os
import ssl
import stat
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CRED_PATH = os.path.join(os.path.expanduser("~"), ".config", "cyph-liberty", "liberty.env")
CRED_KEYS = ("LIBERTY_BASE_URL", "LIBERTY_USERNAME", "LIBERTY_PASSWORD", "LIBERTY_CUSTOMER_KEY", "LIBERTY_NPI")
PLAN_METHOD = "GET"
PLAN_PATH = "/claims"
PLAN_PARAMS = ("StartDate", "EndDate", "PageSize", "Page")
MAX_PAGE_SIZE = 100
MAX_REQUESTS = 40
MIN_SPACING_SECONDS = 2.0
STOP_STATUSES = (401, 403, 429)
LEDGER_HEADER = ["seq", "time_utc", "step", "method", "path_template", "status", "bytes", "rows", "duration_ms"]


class Refused(Exception):
    """The guard said no. The message never contains a credential or a host."""


def dry_run_dir():
    return os.environ.get("LIBERTY_DRYRUN_DIR") or None


def live_dir():
    d = dry_run_dir() or os.path.join(os.path.expanduser("~"), ".cache", "cyph-protos", "liberty-live")
    repo = repository_root()
    real = os.path.realpath(d) + os.sep
    if real.startswith(os.path.realpath(MODULE_ROOT) + os.sep) or (repo and real.startswith(repo + os.sep)):
        raise Refused("the live folder must be outside the module and the repository")
    for sub in ("", "raw", "outbox", "log"):
        os.makedirs(os.path.join(d, sub), mode=0o700, exist_ok=True)
    os.chmod(d, 0o700)
    return d


def repository_root():
    p = os.path.realpath(MODULE_ROOT)
    while p != os.path.dirname(p):
        if os.path.exists(os.path.join(p, ".git")):
            return p
        p = os.path.dirname(p)
    return None


def load_credentials():
    """Returns the five values. Refuses a file in the repository or readable by others."""
    if dry_run_dir():
        return {"LIBERTY_BASE_URL": "https://liberty-dry-run.invalid/api", "LIBERTY_USERNAME": "dry-user",
                "LIBERTY_PASSWORD": "dry-password-not-real", "LIBERTY_CUSTOMER_KEY": "DRY-KEY-0000", "LIBERTY_NPI": "0000000000"}
    real = os.path.realpath(CRED_PATH)
    repo = repository_root()
    if repo and (real + os.sep).startswith(repo + os.sep):
        raise Refused("the credentials file is inside the repository")
    try:
        st = os.stat(real)
    except OSError:
        raise Refused("the credentials file is missing")
    if st.st_uid != os.getuid():
        raise Refused("the credentials file is not owned by this user")
    if stat.S_IMODE(st.st_mode) & 0o077:
        raise Refused("the credentials file is readable by someone other than its owner")
    values = {}
    with open(real, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            key, _, value = line.partition("=")
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            values[key.strip()] = value
    # Director's instruction, 2026-12-09: the file names the raw location key LIBERTY_CUSTOMER;
    # accept that name for the key. It is combined with the NPI, never sent as written.
    if not values.get("LIBERTY_CUSTOMER_KEY") and values.get("LIBERTY_CUSTOMER"):
        values["LIBERTY_CUSTOMER_KEY"] = values["LIBERTY_CUSTOMER"]
    missing = [k for k in CRED_KEYS if not values.get(k)]
    if missing:
        raise Refused("the credentials file lacks: " + ", ".join(missing))   # names only
    return {k: values[k] for k in CRED_KEYS}


def guard(method, url, base_url, params):
    """Pure check, made before any connection. Raises Refused."""
    if method != PLAN_METHOD:
        raise Refused("method refused: only GET is allowed")
    target, base = urllib.parse.urlsplit(url), urllib.parse.urlsplit(base_url)
    if target.scheme != "https" or base.scheme != "https":
        raise Refused("scheme refused: only https is allowed")
    if not base.hostname or target.hostname != base.hostname or target.port != base.port:
        raise Refused("host refused: only the host in the credentials file is allowed")
    if target.username or target.password or target.fragment:
        raise Refused("url refused: no user information or fragment is allowed")
    if target.path != base.path.rstrip("/") + PLAN_PATH:
        raise Refused("path refused: only the planned claims path is allowed")
    if target.query:
        raise Refused("url refused: parameters are passed separately")
    if sorted(params) != sorted(PLAN_PARAMS):
        raise Refused("parameters refused: exactly StartDate, EndDate, PageSize, Page")
    if not (1 <= int(params["PageSize"]) <= MAX_PAGE_SIZE and int(params["Page"]) >= 1):
        raise Refused("parameters refused: page size or page number outside the plan")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None        # a 3xx comes back as an error status; it is never followed


def _http_get(url, params, creds):
    """The only place a socket to the live service is opened."""
    customer = base64.b64encode(("%s:%s" % (creds["LIBERTY_NPI"], creds["LIBERTY_CUSTOMER_KEY"])).encode()).decode("ascii")
    basic = base64.b64encode(("%s:%s" % (creds["LIBERTY_USERNAME"], creds["LIBERTY_PASSWORD"])).encode()).decode("ascii")
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), method="GET",
                                 headers={"Authorization": "Basic " + basic, "Customer": customer, "Accept": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect(),
                                         urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    try:
        with opener.open(req, timeout=60) as resp:
            return resp.status, list(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, list(e.headers.items()), e.read()


class Client:
    def __init__(self, fake=None):
        self.dir = live_dir()
        self.creds = load_credentials()
        self.fake = fake
        if dry_run_dir() and fake is None:
            raise Refused("a dry run needs the invented transport")
        if not dry_run_dir() and fake is not None:
            raise Refused("the invented transport is for dry runs only")
        self.ledger = os.path.join(self.dir, "ledger.csv")
        self.stop_marker = os.path.join(self.dir, "STOP")

    def count(self):
        if not os.path.exists(self.ledger):
            return 0
        with open(self.ledger, newline="") as fh:
            return max(0, sum(1 for _ in fh) - 1)

    def get(self, step, params):
        """One planned request. Returns (seq, status, parsed body or None)."""
        if os.path.exists(self.stop_marker):
            raise Refused("stop marker present: no further request until the Director removes it")
        seq = self.count() + 1
        if seq > MAX_REQUESTS:
            raise Refused("request budget of %d is used up" % MAX_REQUESTS)
        url = self.creds["LIBERTY_BASE_URL"].rstrip("/") + PLAN_PATH
        params = {k: str(v) for k, v in params.items()}
        guard(PLAN_METHOD, url, self.creds["LIBERTY_BASE_URL"], params)
        last = os.path.join(self.dir, "last_request_time")
        if os.path.exists(last):
            wait = MIN_SPACING_SECONDS - (time.time() - os.path.getmtime(last))
            if wait > 0 and not dry_run_dir():
                time.sleep(wait)
        with open(last, "w"):
            pass
        started = time.time()
        when = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        status, headers, body, failure = 0, [], b"", ""
        try:
            status, headers, body = self.fake(params) if self.fake else _http_get(url, params, self.creds)
        except Exception as e:                       # network failure: class name only, never the text
            failure = type(e).__name__
            with open(os.path.join(self.dir, "log", "request_errors.log"), "a") as fh:
                fh.write("seq %d\n%s\n" % (seq, traceback.format_exc()))
        duration = int((time.time() - started) * 1000)
        with open(os.open(os.path.join(self.dir, "raw", "%03d.body" % seq), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as fh:
            fh.write(body)
        parsed = None
        try:
            parsed = json.loads(body.decode("utf-8"), parse_float=str, parse_int=str) if body else None
        except ValueError:
            parsed = None
        rows = rows_of(parsed)
        meta = {"seq": seq, "step": step, "params": params, "status": status, "headers": headers, "failure": failure,
                "time_utc": when, "duration_ms": duration, "rows": -1 if rows is None else len(rows)}
        with open(os.open(os.path.join(self.dir, "raw", "%03d.meta.json" % seq), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as fh:
            json.dump(meta, fh)
        new = not os.path.exists(self.ledger)
        with open(self.ledger, "a", newline="") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(LEDGER_HEADER)
            w.writerow([seq, when, step, "GET", "<liberty-host>" + PLAN_PATH, status or failure, len(body), meta["rows"], duration])
        os.chmod(self.ledger, 0o600)
        print("request %2d  step %-3s status %-4s bytes %s  rows %s  %s ms" % (
            seq, step, status or failure, group(len(body)), meta["rows"], group(duration)))
        if status in STOP_STATUSES:
            with open(self.stop_marker, "w") as fh:
                fh.write("status %d at request %d\n" % (status, seq))
            raise Refused("status %d: stopped, stop marker written, no retry" % status)
        return seq, status, parsed


def rows_of(parsed):
    """The list of rows in a response, or None if there is none. Frank's code reads the 'Claims' key."""
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict):
        if isinstance(parsed.get("Claims"), list):
            return parsed["Claims"]
        lists = [v for v in parsed.values() if isinstance(v, list)]
        if len(lists) == 1:
            return lists[0]
    return None


def group(n):
    """1532 -> '1,532'. Counts are printed grouped so they cannot be mistaken for a raw number."""
    return "{:,}".format(int(n))


def read_raw():
    """Every saved response as (meta, parsed body or None), in request order."""
    d = os.path.join(live_dir(), "raw")
    out = []
    for name in sorted(os.listdir(d)):
        if name.endswith(".meta.json"):
            with open(os.path.join(d, name)) as fh:
                meta = json.load(fh)
            with open(os.path.join(d, name[:3] + ".body"), "rb") as fh:
                body = fh.read()
            try:
                parsed = json.loads(body.decode("utf-8"), parse_float=str, parse_int=str) if body else None
            except ValueError:
                parsed = None
            out.append((meta, parsed, body))
    return out


def safe_main(fn):
    """Runs fn. A failure prints its class and line only; the full text stays in the live folder."""
    try:
        code = fn() or 0
    except Refused as e:
        print("REFUSED: %s" % e)
        code = 3
    except Exception as e:
        tb = traceback.extract_tb(sys.exc_info()[2])[-1]
        print("FAILED: %s at %s line %d (details kept in the live folder, not shown)" % (
            type(e).__name__, os.path.basename(tb.filename), tb.lineno))
        try:
            with open(os.path.join(live_dir(), "log", "script_errors.log"), "a") as fh:
                fh.write(traceback.format_exc() + "\n")
        except Exception:
            pass
        code = 1
    sys.exit(code)

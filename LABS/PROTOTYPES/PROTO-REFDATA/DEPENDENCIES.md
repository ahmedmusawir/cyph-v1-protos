# Dependencies — required runtime

Two runtimes have run this package. The engineer's ran the candidate and this issue. **The QA Lead's ran the candidate only** (verdict of 2026-12-07): PostgreSQL 16.15, `psql` 16.15, Python 3.13.18, socket mode, no `ss` installed.

| Need | Version used by the engineer | Notes |
|---|---|---|
| PostgreSQL server | **17.12** (Ubuntu 17.12-1.pgdg24.04+1). QA Lead: **16.15** (candidate) | 17.12 is the only server version the engineer tested, and the only one the RW-1 sealing has run on. RW-1 uses `pg_current_xact_id()` and the `xid8` to `xid` cast, which need PostgreSQL 13 or newer. No server major version is pinned anywhere; the guard records the version and does not compare it. Needs PL/pgSQL (standard) and nothing else: no extension |
| `psql` client | **19.0** (Ubuntu 19.0-2.pgdg24.04+1). QA Lead: **16.15** (candidate) | Uses `\gset`, `\if`, `\copy`, `--csv` (psql 12 or newer) |
| Python | 3.12.3. QA Lead: 3.13.18 (candidate) | Standard library only: `csv`, `hashlib`, `decimal`, `json`, `re`, `subprocess`, `io`, `os`, `sys`. Nothing installed with pip. Scripts run with `python3 -I`. No Python code opens a database connection |
| bash | 5.2.21 | |
| coreutils, `sed`, `grep`, `awk`, `diff`, `tar`, `mktemp` | Ubuntu 24.04 defaults | |
| `ss` (iproute2) | Ubuntu 24.04 default. QA Lead: not installed | Used by the guard only when the endpoint is a loopback TCP address. **Not needed in socket mode:** the QA Lead's run had no `ss` and used a local socket |
| `zip`, `unzip` | Ubuntu 24.04 defaults | Only to build or unpack the package |
| `initdb`, `pg_ctl` | from the PostgreSQL 17 server package | Only for the optional private server made by `scripts/local_cluster.sh` |
| `sudo` | not used by the engineer | Only if `setup_admin.sh --sudo-postgres` is chosen for a system cluster. **That path was not run** |
| Network | none | No script opens a network connection other than to the local database. HTTP 403 is simulated from a fixture |

Not used: any hosted database, DEV, QA or production, the math database, Supabase, Node, the product app, gcloud, any `.env` file, any account login.

Credentials: two generated passwords for two local non-superuser roles, written by `setup_admin.sh` to a `0600` pgpass file outside the package. They are never printed and never enter the package. The identity control checks its own log for them.

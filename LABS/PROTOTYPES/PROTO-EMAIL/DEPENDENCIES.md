# Dependencies — required runtime

Two runtimes have run this package. The engineer's ran the candidate and this issue. **The QA Lead's ran the candidate only** (verdict of 2026-12-08): PostgreSQL 16.15, `psql` 16.15, Python 3.13.18, socket mode, a newly initialised throwaway server; `RUN_ALL: ALL OK`, 279 of 279 in both campaigns, all 16 outcome files byte-identical to the engineer's. **The RW-1 additions of this issue have run on the engineer's runtime only.**

| Need | Version used by the engineer | Notes |
|---|---|---|
| PostgreSQL server | **17.12** (Ubuntu 17.12-1.pgdg24.04+1). QA Lead: **16.15** (candidate) |  No server major version is pinned; the guard records the version and does not compare it. Needs PL/pgSQL (standard) and no extension. Uses `sha256()`, `make_interval()`, `to_jsonb()`, identity columns, `INSERT … ON CONFLICT`, statement-level `TRUNCATE` triggers: PostgreSQL 11 or newer by the documentation; **not tested below 16** |
| `psql` client | **19.0** (Ubuntu 19.0-2.pgdg24.04+1). QA Lead: **16.15** (candidate) | Uses `--csv`, `-v VERBOSITY=verbose`, `\gexec`, `\echo`, inline `COPY … FROM STDIN` (psql 12 or newer) |
| Python | **3.12.3**. QA Lead: **3.13.18** (candidate) | Standard library only (`csv`, `hashlib`, `json`, `socket` for the local Unix socket, `subprocess`, `signal`, `tempfile`, `argparse`, `re`, `shutil`, `difflib`, `contextlib`). Nothing installed with pip. Scripts run with `python3 -I`. Python reaches the database only by launching `psql` from `scripts/pem/db.py` |
| bash | 5.2.21 | `run_all.sh`, `verify_offline.sh`, `build_handoff.sh`, `local_cluster.sh`, `setup_admin.sh` |
| coreutils, `grep`, `sed`, `tar`, `mktemp`, `find` | Ubuntu 24.04 defaults | |
| Linux `/proc/net/tcp`, `/proc/net/tcp6` | kernel 7.0 | Read by the guard only when the endpoint is a loopback TCP address. **`ss` is not used.** Not needed in socket mode |
| A directory for a Unix socket | `$XDG_RUNTIME_DIR` if set, else the system temporary directory | The simulator's socket path must be under about 100 characters |
| `zip` 3.0, `unzip` 6.00 | Ubuntu 24.04 defaults | Only to build or unpack the package |
| `initdb`, `pg_ctl` | from the PostgreSQL 17 server package | Only for the optional private server made by `scripts/local_cluster.sh` |
| `sudo` | not used | Only if `setup_admin.sh --sudo-postgres` is chosen for a system cluster. **That path was not run** |
| Network | none | The only sockets are the local database connection and the simulator's Unix socket |

Not used: any hosted database, DEV, QA or production, the #1 math database, the #4 reference-data database, Supabase, Node, the product app, gcloud, any `.env` file, any account login, any mail provider, any provider key.

Credentials: two generated passwords for two local non-superuser roles, written by `setup_admin.sh` to a `0600` pgpass file outside the package. They are never printed and never enter the package. The identity control checks its own log for them.

Time per run on the engineer's VM: about 2 minutes 25 seconds per campaign; about 12 minutes for `run_all.sh` (five runs of the suite).

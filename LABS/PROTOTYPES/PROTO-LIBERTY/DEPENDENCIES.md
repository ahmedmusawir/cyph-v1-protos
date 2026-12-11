# DEPENDENCIES — PROTO-LIBERTY (#7)

Nothing was installed for this prototype. Everything below was already on the VM.

| Needed | Used for | Version on the build VM |
|---|---|---|
| Python 3, standard library only | importer, simulated feed, suite, live scripts | 3.12.3 |
| PostgreSQL server with `initdb` and `pg_ctl` | the private throwaway server | 17.12 |
| `psql` | every database call (there is no Python database driver on the VM) | see `evidence/…/campaign_1/versions.txt` |
| POSIX shell, `awk`, `sort`, `grep`, `sha256sum` | the expected results and the scripts | mawk 1.3.4, GNU coreutils |
| `zip`, `unzip` | the handoff only | Info-ZIP |

No third-party Python package. No Node. No network for Part A.

Part B alone opens one HTTPS connection to the Liberty host, with Python's own `urllib` and `ssl` and the system's certificate store.

Versions are recorded, never compared: the suite does not depend on a particular PostgreSQL major version. It needs `trim_scale` and `sha256` (PostgreSQL 13 or later).

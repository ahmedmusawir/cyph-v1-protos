# PROTO-MATH-VECTORS

Proof of the settled OwedBook reimbursement arithmetic in local PostgreSQL NUMERIC, under `CONTRACT.md` v1.0 and the Director's isolation waiver of 2026-12-01. Engineering results are in `ENGINEERING_REPORT.md`; findings in `FINDINGS.md`. Friday issues the QA verdict; nothing here is a certification.

## Environment (as executed)

| Item | Value |
|---|---|
| Machine | `moose-VMware-Ubuntu-1`, Ubuntu 24.04.5 LTS, x86_64 (VMware guest) |
| Repository | `/home/moose/NEXTJS/CYBER_PHARMA/cyph-v1-protos`, origin `ahmedmusawir/cyph-v1-protos` |
| Module | `LABS/PROTOTYPES/PROTO-MATH-VECTORS/` |
| PostgreSQL server | **17.12** (pinned tested major: **17**), native package, cluster `17/main`, `127.0.0.1:5432` |
| Client | `psql` 19.0 |
| Database / role | `cyph_proto_math_vectors` / `cyph_pmv_runtime` (non-superuser) |
| DEV PostgreSQL | **DEV version not confirmed** |

## Reuse the installation; service commands

PostgreSQL is installed once on the VM and is reusable by other projects. This module never installs, upgrades, stops or reconfigures it.

```bash
pg_lsclusters                          # cluster, version, port, status
systemctl status postgresql@17-main    # service status
sudo systemctl start postgresql        # start (Director; needs sudo)
pg_isready -h 127.0.0.1 -p 5432        # accepting connections?
```

If the server were ever absent: `sudo apt-get install -y postgresql-17` (the PGDG repository is already configured).

## One-time setup (Director; needs sudo; already done on 2026-12-01)

```bash
./scripts/setup_admin.sh
```

Creates the role and database through the local Unix socket and writes the generated password to `~/.config/cyph-protos/pmv.pgpass` (mode 0600, outside the repository; format in `config/pgpass.example`). This is the module's only use of the `postgres` maintenance database.

## Connection guard

Every other script sources `scripts/guard.sh`. Host, port, database and role are read-only constants; there is no override. Inherited `PG*`, `DATABASE_URL`, `POSTGRES*`, `SUPABASE*` and `APBM*` variables are discarded. No `.env` file is read. Before connecting it checks the listener is loopback-only; after connecting it checks database, role, non-superuser, server address, port and major version, and refuses (exit 3) on any mismatch. No gcloud command exists in this module.

```bash
./scripts/guard_selftest.sh            # demonstrates the guard; read-only
```

## Verify connection, reset, run

```bash
./scripts/reset.sh                     # drop + rebuild schema pmv ONLY, reload fixtures
./scripts/run.sh                       # normal graded run -> evidence/<run-id>/
./scripts/run.sh --control fixtures/control/HARNESS-FAIL-CONTROL-01.csv   # failure control -> evidence/control/<run-id>/
./scripts/compare_runs.sh evidence/<run-A> evidence/<run-B>               # reproducibility
./scripts/verify_sources.sh            # ledger, originals and bundle checksums
./scripts/guard_selftest.sh            # guard behaviour, 4 cases, read-only
./scripts/guard_identity_control.sh    # control: successful wrong-database login -> identity refusal (exit 3 inside)
./scripts/mutation_control.sh          # control: plants clamp-to-zero on owed in both priced paths, grades, restores
```

**Whole proof in one command:**

```bash
./scripts/campaign.sh
```

Guard self-test, guard identity control, reset, run 1, wrong-expectation control, clamp mutation control (plants, grades, restores, verifies), fixture-hash re-check, reset, run 2, comparison. Log in `evidence/CAMPAIGN_<time>.log`. Controls write to `evidence/control/` and never enter the normal counts.

Expected normal result with the current fixtures: 69 of 69 settled assertions on each NUMERIC path, 378 of 378 path-agreement comparisons, 10 helper controls, 13 integrity checks.

The two controls are not runtime entry points. `guard_identity_control.sh` has a fixed wrong database (`postgres`), forces read-only sessions and takes no arguments; its temporary passfile lives outside the repo, is mode 0600, is never printed and is removed on every exit path. `mutation_control.sh` never edits `sql/`; it installs generated copies in schema `pmv` and reinstalls the canonical code on every exit path.

Runner exit status: `0` completed and every settled assertion passed (open observations may exist) · `1` a settled assertion, helper control or integrity check failed · `2` execution error · `3` guard refusal.

`reset.sh` drops only schema `pmv` in `cyph_proto_math_vectors`. It cannot reach another database or the service.

## Layout

| Path | Content |
|---|---|
| `CONTRACT.md` | v1.0 with Appendix E (environment, waiver, origin record). Unmodified copy in `sources/` |
| `sources/` | Handoff tree, ledger, originals, both checksum manifests, original handoff archive, ruling and review copies |
| `fixtures/` | Cases, expectations, source mapping, checksums (`fixtures/README.md`) |
| `sql/00_schema.sql` | Tables and result type |
| `sql/10_half_even.sql` | Explicit NUMERIC half-to-even primitive |
| `sql/20_calc_row.sql` | Graded path (a): per-row function |
| `sql/30_calc_set.sql` | Graded path (b): set-based view; does not call the per-row function |
| `sql/40_float8.sql` | float8 diagnostic, legacy order; never graded |
| `sql/50_load.sql`, `sql/60_grade.sql` | Loader; grading, agreement, integrity checks, exports |
| `scripts/` | Guard, bootstrap, reset, run, report, compare, campaign, guard self-test, guard identity control, mutation control |
| `evidence/` | Run directories (`evidence/README.md`) |

## Limitations

- Synthetic vectors only. This does not replace Heather's and Frank's real-data validation.
- Six business topics are open and only observed (see `FINDINGS.md`).
- The float8 path is PostgreSQL float8, not Python; the preserved Python script's output is captured separately in each run.
- DEV's PostgreSQL version is not confirmed.
- V-19 and V-20 are not arithmetic and are not tested beyond what `FINDINGS.md` states.

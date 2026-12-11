# RESTORE_WITHOUT_REPOSITORY — verify this package from the ZIP alone

No repository checkout, original VM, hosted database, live credential or `.env` file is needed. The only credentials are two passwords generated on your machine for two local roles.

**This ZIP is private.** It contains FUL slice data. Do not unpack it into a public repository.

## 1. Required runtime

See `DEPENDENCIES.md`. In short: a local PostgreSQL server you may create a database on, `psql`, Python 3 (standard library), bash, coreutils, `ss`, `unzip`. No network.

| Tested by | Issue | Runtime |
|---|---|---|
| Engineer | candidate and this issue | PostgreSQL 17.12, `psql` 19.0, Python 3.12.3, bash 5.2, Ubuntu 24.04; loopback TCP and local socket |
| QA Lead | candidate only | PostgreSQL 16.15, `psql` 16.15, Python 3.13.18, socket mode, no `ss` installed |

`ss` is needed only for a loopback TCP endpoint; socket mode works without it. The RW-1 sealing has run on 17.12 only and needs PostgreSQL 13 or newer.

## 2. Unpack and check without a database

```
sha256sum -c PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0.zip.sha256
unzip -q PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0.zip -d /some/empty/dir
cd /some/empty/dir/PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0
sha256sum -c SHA256SUMS.txt
bash scripts/verify_offline.sh
```

Expected last line: `VERIFY_OFFLINE: ALL OK`. It checks integrity, fixture hashes, validator verdicts, both shipped campaigns against the expected results and each other, the wrong-expectation control, and (step 5b) that the candidate's outcome files are unchanged in this issue's run. If you hold the three parent extracts of the #3 handoff, `bash scripts/verify_offline.sh /path/to/parents` also rebuilds the slice and compares it byte for byte.

## 3. A fresh local database

The pipeline uses fixed names: database `cyph_proto_refdata`, roles `cyph_prd_owner` and `cyph_prd_runtime`, neither a superuser. The endpoint is yours to choose, as long as it is local.

The guard reads two files from a config directory outside the package: `refdata.endpoint` and `refdata.pgpass`. The default directory is `~/.config/cyph-protos`. To use another, set `REFDATA_CONFIG_DIR` to an absolute path outside the package, for every command below.

**Option A — a private throwaway server, no sudo (what the engineer used).** Needs `initdb` and `pg_ctl` from a PostgreSQL server package.

```
bash scripts/local_cluster.sh init  /abs/short/dir 54330 socket     # or: tcp
bash scripts/local_cluster.sh start /abs/short/dir
bash scripts/setup_admin.sh /abs/short/dir/sock 54330 socket        # or: tcp
```

`socket` makes the pipeline connect through the server's local socket directory; `tcp` through `127.0.0.1`. Keep the directory path short: a socket path has a length limit of about 100 characters.

**Option B — an existing local server, with sudo. Written, not run by the engineer.**

```
bash scripts/setup_admin.sh /var/run/postgresql 5432 tcp --sudo-postgres
```

It connects once, as the `postgres` OS user over the local socket, to create the two roles and the database. If a database named `cyph_proto_refdata` already exists on that server it is reused, so use a server where it does not.

Either way the bootstrap prints where it wrote the endpoint and the passwords. It never prints a password.

## 4. Run the proof

```
bash scripts/run_all.sh /some/new/evidence/dir      # the directory must not exist yet
```

About one minute. It runs, in order: the guard identity control; campaign 1 from an empty database; the wrong-expectation control; the planted-fallback control; campaign 2 from an empty database; the comparison.

Expected:

| Line | Expected |
|---|---|
| each campaign | `EXPECTATIONS: 218 passed, 0 failed` |
| control 1 | `CONTROL-WRONG-EXPECTATION: CAUGHT (exit 1, exactly one failure, case F02); …` |
| control 2 | `CONTROL-PLANTED-FALLBACK: CAUGHT (suite failed on exactly F14 F16 F18 S06); …` |
| comparison | `CAMPAIGNS COMPARE: IDENTICAL (9 outcome files)` |
| last line | `RUN_ALL: ALL OK`, exit code 0 |

The outcome files of your run should be byte-identical to the shipped ones: compare `…/campaign_1/actual/` with `evidence/run_2026-12-07_rw1/campaign_1/actual/`, or run `bash scripts/compare_campaigns.sh evidence/run_2026-12-07_rw1/campaign_1 /some/new/evidence/dir/campaign_1`. The RW-1 refusals are in `…/campaign_1/permission_refusals.log` (lines P7, P8, O4, O5 and the three `probe-state` lines). Process ids, timestamps and the endpoint appear only in logs outside `actual/`.

The FAIL lines printed during the two controls are the controls doing their job.

Single commands, if you want to drive it by hand (each runs the guard first):

```
bash scripts/reset_schema.sh
bash scripts/pipeline.sh load FUL 2026-04 fixtures/ful_slice/ful_slice_2026_04.csv
bash scripts/pipeline.sh check-updates FUL 200 fixtures/listing/ful_listing_through_2026_04.json
bash scripts/pipeline.sh publish FUL 2026-04
bash scripts/pipeline.sh lookup FUL 00002-3227-30 2026-06-01 0
bash scripts/pipeline.sh status
```

## 5. What the engineer's run of this procedure showed

Recorded in `PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0.HANDOFF_VERIFICATION.txt` beside the ZIP (it cannot be inside the ZIP it verifies). It was run on the VM that built the package, from a new directory outside the repository, against a newly initialised private server on a local socket, with an emptied environment. **No second machine was used.**

## 6. Clean up

```
bash scripts/local_cluster.sh stop /abs/short/dir     # option A
rm -r /abs/short/dir                                   # option A: the whole throwaway server
rm ~/.config/cyph-protos/refdata.endpoint ~/.config/cyph-protos/refdata.pgpass
```

For option B, drop the database and the two roles as the server's administrator. The pipeline has no command for that on purpose.

## 7. What cannot be reproduced from this ZIP alone

| Item | Why | How |
|---|---|---|
| Rebuilding the FUL slice | the parent extracts are not in this package | take them from the private #3 handoff; hashes in `SLICE_RULE.md` |
| The exact process ids and times in the shipped logs | they belong to the engineer's run | not needed; `actual/` is what is compared |
| Behaviour on other PostgreSQL versions | not tested | run section 4 on that version |

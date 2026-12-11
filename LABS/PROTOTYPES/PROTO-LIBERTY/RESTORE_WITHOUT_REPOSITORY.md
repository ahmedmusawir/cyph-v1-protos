# RESTORE_WITHOUT_REPOSITORY — running Part A from the ZIP alone

Parts B and C cannot be rerun by a reviewer: they need the Director's credentials file and reach, or come from, the real service.

## 1. Without a database (a minute)

```
unzip PROTO_LIBERTY_HANDOFF_FINAL_v1_0.zip
cd PROTO_LIBERTY_HANDOFF_FINAL_v1_0
bash scripts/verify_offline.sh
```

This checks every file's hash, the six contract and QA record files, that the expected results are still the ones frozen before the importer ran, rebuilds the expected results from the fixtures and compares them, grades the shipped outcome files of both campaigns, reruns the wrong-expectation control, and runs both guard self-tests. It ends with `VERIFY_OFFLINE: ALL OK`.

## 2. With a newly initialised private server (about twenty minutes)

No sudo. The server belongs to your own user, listens on 127.0.0.1 only, and is separate from any system PostgreSQL. Choose a free port and a short absolute folder outside the package.

```
scripts/local_cluster.sh init  "$HOME/.cache/cyph-protos/liberty/c1" 54350 tcp
scripts/local_cluster.sh start "$HOME/.cache/cyph-protos/liberty/c1"
scripts/setup_admin.sh "$HOME/.cache/cyph-protos/liberty/c1/sock" 54350
bash scripts/run_all.sh /some/new/evidence/folder
```

`setup_admin.sh` creates four roles and two databases and writes `liberty.endpoint` and `liberty.pgpass` under `~/.config/cyph-protos/`. Set `LIBERTY_CONFIG_DIR` to put them elsewhere (outside the package). `setup_admin.sh` refuses a server that already holds another prototype's database.

**If your server was set up for the candidate, run `scripts/setup_admin.sh` again before `run_all.sh`.** The bootstrap now also makes the owner role a member of the importer role (see `ENGINEERING_REPORT.md`, section 2a). Without it every `open_run` is refused with `PLB08`. Running it again is safe: it keeps the roles and databases and writes new passwords.

`run_all.sh` ends with `RUN_ALL: ALL OK`. Its outcome files should be identical to the shipped ones: `diff -r <new>/campaign_1/actual evidence/run_*/campaign_1/actual`.

To stop and remove the server: `scripts/local_cluster.sh stop <folder>`, then delete the folder.

## 3. What each role is

| Role | Can do | Used by |
|---|---|---|
| the OS user who initialised the server | everything (server superuser) | `setup_admin.sh` only, over the local socket |
| `cyph_plb_owner` | owns the tables; not subject to the read barrier; a member of the importer role, so that the functions can see when an importer session started | `reset_schema.py` only (setup) |
| `cyph_plb_importer` | call the four import functions; no table access | the importer |
| `cyph_plb_reader_a`, `cyph_plb_reader_b` | read their own store's rows | reading back and grading |

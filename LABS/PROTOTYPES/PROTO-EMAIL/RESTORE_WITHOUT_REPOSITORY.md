# RESTORE_WITHOUT_REPOSITORY — verify this package from the ZIP alone

No repository checkout, original VM, hosted database, live credential, mail provider or `.env` file is needed. The only credentials are two passwords generated on your machine for two local roles. Everything in the package is synthetic.

## 1. Required runtime

See `DEPENDENCIES.md`. In short: a local PostgreSQL server you may create a database on, `psql`, Python 3 (standard library), bash, coreutils, `unzip`. No network. `ss` is not needed.

| Tested by | Runtime |
|---|---|
| Engineer (candidate and this issue) | PostgreSQL 17.12, `psql` 19.0, Python 3.12.3, bash 5.2, Ubuntu 24.04; loopback TCP (main run) and local socket (clean extraction) |
| QA Lead (candidate only) | PostgreSQL 16.15, `psql` 16.15, Python 3.13.18, local socket, newly initialised throwaway server |

The RW-1 additions of this issue (section Q of the suite, control 4) have run on the engineer's runtime only.

## 2. Unpack and check without a database

```
sha256sum -c PROTO_EMAIL_HANDOFF_FINAL_v1_0.zip.sha256
unzip -q PROTO_EMAIL_HANDOFF_FINAL_v1_0.zip -d /some/empty/dir
cd /some/empty/dir/PROTO_EMAIL_HANDOFF_FINAL_v1_0
sha256sum -c SHA256SUMS.txt
bash scripts/verify_offline.sh
```

Expected last line: `VERIFY_OFFLINE: ALL OK`. It checks integrity, fixture hashes, the QA Lead's review against its SHA-256, both shipped campaigns against the expected results and each other, that the candidate's expected files and outcome files are unchanged by the rework (step 4b), control 1 again on the shipped evidence, the verdict lines of the shipped control and guard logs, and the transport's refusal of non-local targets.

## 3. A fresh local database

Fixed names: database `cyph_proto_email`, roles `cyph_pem_owner` and `cyph_pem_runtime`, neither a superuser. The endpoint is yours to choose, as long as it is local.

The guard reads two files from a config directory outside the package: `email.endpoint` and `email.pgpass`. The default directory is `~/.config/cyph-protos`. To use another, set `EMAIL_CONFIG_DIR` to an absolute path outside the package, for every command below. Files of the #1 and #4 prototypes in the same directory (`pmv.pgpass`, `refdata.*`) are not read or changed.

**Option A — a private throwaway server, no sudo (what the engineer used).** Needs `initdb` and `pg_ctl` from a PostgreSQL server package.

```
bash scripts/local_cluster.sh init  /abs/short/dir 54341 socket     # or: tcp
bash scripts/local_cluster.sh start /abs/short/dir
bash scripts/setup_admin.sh /abs/short/dir/sock 54341 socket        # or: tcp
```

`socket` makes the prototype connect through the server's local socket directory; `tcp` through `127.0.0.1`. Keep the directory path short: a socket path has a length limit of about 100 characters.

**Option B — an existing local server, with sudo. Written, not run by the engineer.**

```
bash scripts/setup_admin.sh /var/run/postgresql 5432 tcp --sudo-postgres
```

It connects once, as the `postgres` OS user over the local socket, to create the two roles and the database. If a database named `cyph_proto_email` already exists on that server it is reused, so use a server where it does not. The bootstrap refuses to run inside the #1 or #4 database.

Either way the bootstrap prints where it wrote the endpoint and the passwords. It never prints a password.

## 4. Run the proof

```
bash scripts/run_all.sh /some/new/evidence/dir      # the directory must not exist yet
```

About twelve minutes: the suite runs five times (campaign 1, three planted-defect controls, campaign 2), about two minutes twenty-five seconds each, most of it the 200 concurrency trials.

Expected:

| Line | Expected |
|---|---|
| guard self-test | every case `-> PASS` |
| guard identity control | `GUARD-IDENTITY-CONTROL: PASS - successful login, then identity refusal with exit 3` |
| each campaign | `EXPECTATIONS: 327 passed, 0 failed` (the candidate's 279, unchanged, plus 48 added for RW-1) |
| control 1 | `CONTROL-WRONG-EXPECTATION: CAUGHT (exit 1, exactly one failure, check T01.2 on the simulator's message count); …` |
| control 2 | `CONTROL-PLANTED-NO-DUPLICATE-CHECK: CAUGHT on every named case, by the provider-side count` |
| control 3 | `CONTROL-PLANTED-TIMEOUT-AS-FAILURE: CAUGHT on every named case, by the provider-side count` |
| control 4 (RW-1) | `CONTROL-PLANTED-STATUS-NO-ANSWER-AS-NOT-RECEIVED: CAUGHT on every named case, by the provider-side count` |
| after the controls | `REAL IMPLEMENTATION RESTORED: yes …` |
| comparison | `CAMPAIGNS COMPARE: IDENTICAL (19 outcome files)` |
| last line | `RUN_ALL: ALL OK`, exit code 0 |

The outcome files of your run should be byte-identical to the shipped ones: `python3 -I scripts/compare_campaigns.py evidence/run_2026-12-08_rw1/campaign_1 /some/new/evidence/dir/campaign_1`. Wall-clock times, process ids, the endpoint and which of the two workers won each trial appear only in logs outside `actual/`.

The FAIL lines printed during the controls are the controls doing their job.

Where to look in a campaign directory:

| File | What it holds |
|---|---|
| `campaign.log` | every check as it ran, in order, with the simulator's counts |
| `actual/scenarios.csv` | checkpoints: ledger state beside the simulator's calls, drops and messages for that key |
| `actual/concurrency.csv`, `actual/concurrency_lock.csv` | the trial count and the lock demonstration |
| `actual/transitions.csv` | the state matrix: every forbidden move, refused, state unchanged |
| `actual/writes.csv` | direct writes refused, ledger hash and simulator counts unchanged |
| `actual/events.csv` | delivery reports: duplicated, out of order, unknown, before acceptance |
| `actual/simulator.csv` | the simulator's own rules |
| `actual/status_faults.csv`, `simulator_status.csv`, `totals_rw1.csv` | RW-1: status queries with no usable answer, and the totals at the end of the run |
| `actual/totals.csv` | the simulator's counters and the cross-checks against the ledger |
| `actual/ledger_sends.csv`, `ledger_history.csv`, `provider_events.csv`, `provider_messages.csv` | the whole ledger and everything the simulator holds |
| `worker.log`, `simulator_journal.jsonl` | the sender's and the simulator's own logs |

Single commands, if you want to drive it by hand. Each entry point runs the guard first. The worker needs a run directory holding the simulated clock and the transport target, and a running simulator:

```
python3 -I scripts/reset_schema.py
D=$(mktemp -d /tmp/pem-XXXXXX); echo 1767603600 > $D/clock; echo "unix:$D/sim.sock" > $D/transport.target
python3 -I scripts/provider_sim.py $D $D/journal.jsonl &
W="python3 -I scripts/worker.py --run-dir $D --report-store fixtures/reports --log $D/worker.log"
$W register RPT-A01 fixtures/reports/placeholder_report_v1.txt
$W request PH-A RPT-A01 fixtures/reports/placeholder_report_v1.txt 'Billing@PBM-One.Example ' LINK
$W run-due
$W request PH-A RPT-A01 fixtures/reports/placeholder_report_v1.txt billing@pbm-one.example LINK     # EXISTING
```

## 5. What the engineer's run of this procedure showed

Recorded in `PROTO_EMAIL_HANDOFF_FINAL_v1_0.HANDOFF_VERIFICATION.txt` beside the ZIP (it cannot be inside the ZIP it verifies). It was run on the VM that built the package, from a new directory outside the repository, against a newly initialised private server on a local socket, with an emptied environment. **No second machine was used.**

## 6. Clean up

```
bash scripts/local_cluster.sh stop /abs/short/dir     # option A
rm -r /abs/short/dir                                   # option A: the whole throwaway server
rm ~/.config/cyph-protos/email.endpoint ~/.config/cyph-protos/email.pgpass
```

For option B, drop the database and the two roles as the server's administrator. The package has no command for that on purpose.

## 7. What cannot be reproduced from this ZIP alone

| Item | Why | How |
|---|---|---|
| The exact process ids, times and trial winners in the shipped logs | they belong to the engineer's run | not needed; `actual/` is what is compared |
| Behaviour on other PostgreSQL, `psql` or Python versions | not tested | run section 4 on that version |
| Anything about a real mail provider | none was used | outside this prototype (see `FINDINGS.md` section 4) |

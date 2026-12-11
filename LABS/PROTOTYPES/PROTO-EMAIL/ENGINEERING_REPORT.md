# Engineering report — PROTO-EMAIL (#6), final issue v1.0 after rework RW-1 and RW-2

Engineer: Claudy. Date: 2026-12-08. Built under the Director's order against contract v1.0 (`CONTRACT.md`), decision D-E1, and the QA Lead's review of 2026-12-08 (`QA_RECORDS/`, unchanged, SHA-256 `cfdf944b…f9770`).

**This is an engineering record. It is not a QA verdict.** The QA Lead's verdict on the candidate (SHA-256 `ef704a21…0d8b`) is **ACCEPTED WITH REWORK. NOT CLOSED.** (`QA_RECORDS/QA_LEAD_VERDICT_PROTO_EMAIL_2026-12-08.md`, SHA-256 `43dde495…f7a0`). This issue carries that rework. **The rework has not been verified by the QA Lead. Closure is hers and is not claimed.**

Sections 1 to 9 are the candidate's report. They describe the candidate's run (`evidence/run_2026-12-08/`) and are left as they were, except where a line says otherwise. **Sections 10 and 11 are new** and describe this issue's run (`evidence/run_2026-12-08_rw1/`).

## 1. What was built

| Part | File | What it is |
|---|---|---|
| Database guard | `scripts/pem/db.py` | The only code that launches `psql`. Fixed database and role names; refuses the #1 and #4 databases by name; local endpoint only; identity check after connecting |
| Send ledger | `sql/10_schema.sql`, `sql/20_functions.sql` | Tables, the state-matrix trigger, append-only triggers, and 12 functions that are the only way the runtime role writes |
| Simulated provider | `scripts/provider_sim.py` | A separate local process on a Unix socket. No database access. Scripted faults, simulated clock, separate counters |
| Transport | `scripts/pem/transport.py` | The only transport. Accepts `unix:/absolute/path` and nothing else |
| Sender | `scripts/pem/worker.py`, `scripts/pem/classify.py`, `scripts/pem/render.py`, `scripts/worker.py` | Request, claim, call, record; retry; reconcile; human decision; recovery; delivery reports |
| Replay suite | `scripts/campaign.py`, `fixtures/expected/` | 279 checks from an empty database |
| Controls | `scripts/control_wrong_expectation.py`, `scripts/control_planted_defects.py`, `sql/control/`, `control/` | One wrong expectation, two planted defects |
| Guard checks | `scripts/guard_selftest.py`, `scripts/guard_identity_control.py` | |
| Run, verify, package | `scripts/run_all.sh`, `scripts/verify_offline.sh`, `scripts/build_handoff.sh`, `scripts/compare_campaigns.py`, `scripts/check_expectations.py` | |
| Database bootstrap | `scripts/local_cluster.sh`, `scripts/setup_admin.sh`, `sql/00_admin_setup.sql`, `scripts/reset_schema.py` | |

## 2. Result

| Check | Result |
|---|---|
| Guard self-test | 25 verdicts PASS, 0 FAIL |
| Guard identity control | successful login to another local database, then refusal with exit 3 |
| Campaign 1 from an empty database | 279 of 279 expected results |
| Campaign 2 from an empty database (after the controls) | 279 of 279 expected results |
| Campaigns compared | 16 outcome files identical |
| Control 1: deliberately wrong expectation | caught: exactly one failure, check T01.2, on the simulator's message count |
| Control 2: duplicate checking removed | suite failed (253 passed, 26 failed); all 9 named cases caught on a provider-side count |
| Control 3: timeout treated as a failure and resent | suite failed (238 passed, 41 failed); all 6 named cases caught on a provider-side count |
| Real implementation after the controls | schema reinstalled clean; 3 of 3 uniqueness constraints present; real files unchanged; campaign 2 passes |
| Clean extraction of the ZIP on a newly initialised server (socket mode) | see the `.HANDOFF_VERIFICATION.txt` beside the ZIP |

Evidence for this table: `evidence/run_2026-12-08/` (`SUMMARY.txt` first). The same checks in this issue's run: section 10.

## 3. Database identity and D-E1 conditions

| Item | Value |
|---|---|
| Database | `cyph_proto_email`, created for this prototype only |
| Roles | `cyph_pem_owner` (owns schema `email`), `cyph_pem_runtime` (the sender and the suite). Neither is a superuser; neither can create databases or roles |
| Server (main run) | PostgreSQL 17.12, a private throwaway server owned by the engineer's OS user at `~/.cache/cyph-protos/email/c1`, port 54340, loopback TCP 127.0.0.1 |
| Server (clean extraction) | a second, newly initialised private server, local socket only |
| Identity read from the server | `cyph_proto_email|cyph_pem_runtime|cyph_pem_runtime|f|127.0.0.1|54340` (database, current user, session user, superuser flag, server address, port) |
| Client | `psql` 19.0 |
| Config outside the module | `~/.config/cyph-protos/email.endpoint`, `email.pgpass` (0600) |

| Condition (waiver of 2026-12-01, extended by D-E1) | How it is met | Evidence |
|---|---|---|
| 1. Dedicated local database, non-superuser runtime role | as above | identity string; `sql/00_admin_setup.sql` |
| 2. Every database script rejects non-local destinations and any other database | every entry point that touches the database obtains its connection from `pem.db.connect()`; there is no other path to `psql` | guard self-test cases 1–6b and 8 |
| 3. No `.env` file loaded or opened | none is referenced anywhere; `psql` gets an environment built from nothing | self-test cases 1, 7, 10. The engineer did not open any env file |
| 4. No gcloud | none | self-test case 7 |
| 5. Director checks no env file is staged before a commit | the Director's step. The engineer ran no mutating git command | — |
| 6. Isolation reassessed before hosted services or real data | neither is used: the provider is a local simulator; all data is synthetic | self-test case 9; `fixtures/README.md` |
| D-E1: guard on every executable entry point | see the table below | self-test case 8 |
| D-E1: refuse the #1 and #4 databases by name | `FORBIDDEN_DBS` in `scripts/pem/db.py`, checked on the target before connecting and on the identity read from the server; also in `sql/00_admin_setup.sql` | self-test cases 3 and 4 |
| D-E1: no product or hosted database, real credentials, external network, commit or push | none | self-test case 9; this report section 9 |

Entry points:

| Entry point | Touches the database | Guard |
|---|---|---|
| `scripts/worker.py` | yes, runtime role | `connect("runtime")` in `Ctx`, after the transport target is validated |
| `scripts/campaign.py` | yes, runtime and owner | `connect()` for each role |
| `scripts/reset_schema.py` | yes, owner | `connect("owner")` |
| `scripts/control_planted_defects.py` | yes, through the two above | same |
| `scripts/guard_selftest.py`, `scripts/guard_identity_control.py` | yes, read-only | they exercise the guard itself |
| `scripts/setup_admin.sh` | yes: one-time bootstrap as the server's superuser, local Unix socket only | **documented exception.** It cannot use the runtime guard because the roles do not exist yet. The SQL refuses a TCP connection and the #1 and #4 databases |
| `scripts/provider_sim.py`, `check_expectations.py`, `compare_campaigns.py`, `control_wrong_expectation.py`, `verify_offline.sh`, `build_handoff.sh`, `local_cluster.sh`, `run_all.sh` | no | none needed |

## 4. Requirement-to-evidence map (E-1 to E-22)

Check names are rows in `evidence/run_2026-12-08/campaign_1/actual/<file>.csv`, expected in `fixtures/expected/<file>.csv`. Where no file is named the file is `scenarios.csv`. "sim" columns come from the simulator.

| Req | Requirement, short | How | Evidence |
|---|---|---|---|
| E-1 | The pair is an exact key; case and spaces do not make a second pair | Unique constraint on (report, content hash, normalized recipient); `lower(btrim())` in the database | A02.1, A02.2: three spellings, one record, sim calls 1, sim messages 1 |
| E-2 | A changed report is a new send, linked | New content hash gives a new record with `predecessor_send_id` | A03.1–A03.5; `versions.csv` A03.v1, A03.v2 |
| E-3 | Deliberate resend is a separate recorded act; no automatic path | Disabled by contract v1.0: `email.resend_same_version` always refuses; `attempt_no` is fixed at 1 | `refusals.csv` A04; A04. Who may authorise: OE-3 |
| E-4 | States and allowed moves, refused by the database | Trigger `send_guard` | `transitions.csv`: 45 forbidden moves refused with state unchanged; 11 allowed moves shown; 7 conditional and 7 function-level refusals |
| E-5 | Count at the provider | Every checkpoint reads the simulator's per-key counters | `sim_calls`, `sim_dropped`, `sim_messages` in `scenarios.csv`; `totals.csv` Z01–Z07 |
| E-6 | Two kinds of timeout, indistinguishable to the sender | Simulator faults `lost_response`, `drop_before_receipt` | `simulator.csv` S05.1, S05.2; T01.1, T03.1 (both UNRESOLVED, no new send) |
| E-7 | Three ways to resolve; one message after each | Same-key retry; status query; recorded human decision | Retry: T01.2 (accepted, answer lost), T03.2 (never received). Status: T02.2, T04.2–T04.3. Human: T06.2, T09 |
| E-8 | Crash between sending and recording | Real SIGKILL of the worker process at a held point | K01.1–K01.4: sim messages 1 throughout; not resent. Also K02.1–K02.3 (killed before the call) |
| E-9 | Two senders at once | 200 trials, two processes released together; plus a lock demonstration | `concurrency.csv` C01: 200 / 200 / 200 / 200; `concurrency_lock.csv` C02 |
| E-10 | Rejections are not all alike | Permanent: final. Temporary: at most 3 retries, same key. Unreadable answer: UNRESOLVED | R01.1–R01.2, R05; R02.1–R02.3, R03 (4 calls on one key, then stop); R04.1–R04.2, R06.1–R06.2 |
| E-11 | Acceptance is not delivery | Separate columns; delivery only from provider reports; reports handled when repeated, disordered, unknown | `events.csv` E01–E10; E01–E04, E08; `totals.csv` Z08, Z11, Z12, Z13 |
| E-12 | Simulator rules written down as assumptions, with sources | `SIMULATOR_ASSUMPTIONS.md` | `simulator.csv` S01–S06. **Sources were recalled, not opened** |
| E-13 | Our own ledger is the first guard | The ledger refuses a second record and a second claim regardless of the provider | T08 (repeat request 25 simulated hours later: sim calls 1, messages 1); T05.1 (same-key retry refused after the window); `simulator.csv` S03.2 shows the simulator had forgotten the key |
| E-14 | What is not proven | Listed | `FINDINGS.md` section 4; `PHASE_6_TRANSFER.md` section 3 |
| E-15 | Two planted defects and the wrong expectation | Controls 1, 2, 3 | `evidence/run_2026-12-08/control_wrong_expectation/`, `control_planted_defects/`; section 6 below |
| E-16 | What is prepared and logged | `scripts/pem/render.py`; the ledger keeps `rendered_sha256` and the history | `prepared.csv` A05, A06, B01; `ledger_history.csv`; `totals.csv` Z09 (content marker found 0 times) |
| E-17 | Pharmacy boundary | Checked in `email.request_send` before anything is queued | `refusals.csv` A07.1–A07.4: ledger unchanged, sim deltas 0. B01, B02 show the legitimate cases |
| E-18 | Synthetic recipients only | Reserved-domain rule as a CHECK on the ledger and the recipient list, and in `request_send` | `refusals.csv` A08.1–A08.3 (request), A08.4 (the list itself refuses a real-looking address) |
| E-19 | The transport cannot reach a real provider | Only a Unix-socket transport exists; target validated before a socket is created; no key is read | `refusals.csv` A10.1–A10.6 (`sockets_created=0`), A10.7 (the whole worker exits 4); `totals.csv` Z10; self-test cases 9 and 10 |
| E-20 | Same isolation and packaging standard as #4 | Section 3; two campaigns; offline verification; checksums; versions; transcript | `campaign_comparison.txt`; `scripts/verify_offline.sh`; `DEPENDENCIES.md`; the transcript beside the ZIP |
| E-21 | Deterministic time | One clock file read by the sender and the simulator; every database function takes the time as an argument | Self-test case 11 (no sleep, no wall-clock read in the product path); T05, T06, T08 pass 25 simulated hours instantly |
| E-22 | Test every write, and its effect | Insert, update, delete, truncate by the runtime role on all 8 tables; ledger hash and simulator counts after each | `writes.csv`: 32 + 5 runtime refusals, 8 owner refusals by trigger; `refusals.csv` H.auto |

Exit evidence in the review, section 6:

| # | Asked | Checks |
|---|---|---|
| 1 | Provider count exactly one for: accepted; both timeout kinds after resolution; crash; two senders; retry after key expiry | A01; T01.2, T02.2, T03.2, T04.3; K01.4; C01; T08 and T05.2 |
| 2 | Provider count zero for: permanent rejection; cross-pharmacy send; real-looking recipient | R01.1–R01.2, R05; A07.1–A07.4; A08.1–A08.3 |
| 3 | Every forbidden move refused, state unchanged | `transitions.csv`, kind `forbidden` (45 rows) |
| 4 | Delivery reports duplicated, out of order, unknown | E04.2; E05.2, E06.2; E07, E10 |
| 5 | Both planted defects and the wrong expectation caught | section 6 |
| 6 | Two identical campaigns, offline replay, the QA Lead's own run | first two: `campaign_comparison.txt`, `verify_offline.sh`. **The third is the QA Lead's and has not happened** |

## 5. The figures the order asked for

**Simulator counts, kept separately** (`totals.csv` Z01; both campaigns):

| Counter | Value |
|---|---|
| Send calls received | 255 |
| Send calls dropped before receipt | 5 |
| Status queries | 10 |
| Messages held | 241 |

Of the 255 calls, 245 were for ledger keys and 10 were the simulator rule tests. The ledger recorded 249 call starts: the 245 received plus 4 dropped (Z07).

**Concurrency.** 200 trials per campaign. In each trial two worker processes started, passed the guard, reported ready, and were released together. Each then requested and sent the same pair. All 200 trials: one provider call, one provider message, one ledger record, both processes exit 0. Which worker made the call: worker A in 110 trials and worker B in 90 in campaign 1; 106 and 94 in campaign 2 (from `campaign.log`; not an outcome value). C02 shows the mechanism once, deterministically: session 1 claims and holds its transaction open; session 2's claim waits on the row lock (seen in `pg_stat_activity`); a third session still sees PREPARED; after session 1 commits, session 2 gets `NOT_CLAIMED:CLAIMED`.

**Timeout resolutions.**

| Case | Timeout kind | Resolved by | Final state | Sim calls / dropped / messages |
|---|---|---|---|---|
| T01 | accepted, answer lost | same-key retry | ACCEPTED (SAME_KEY_RETRY) | 2 / 0 / 1 |
| T02 | accepted, answer lost | status query | ACCEPTED (STATUS_QUERY) | 1 / 0 / 1 |
| T03 | never received | same-key retry | ACCEPTED (SAME_KEY_RETRY) | 1 / 1 / 1 |
| T04 | never received | status query: not found, then the bounded retry | REJECTED (TEMPORARY: NOT_RECEIVED), then ACCEPTED | 1 / 1 / 1 |
| T07 | accepted, answer lost; the reconciling retry is dropped | status query | ACCEPTED (STATUS_QUERY) | 1 / 1 / 1 |
| T06 | accepted, answer lost, key window passed | recorded human decision "treat as accepted" | ACCEPTED (HUMAN_DECISION), no provider identifier | 1 / 0 / 1 |
| T09 | never received | recorded human decision "treat as not sent" | REJECTED (PERMANENT), final | 0 / 1 / 0 |

Before resolution, in every case: the automatic pass made 0 calls and a repeated request returned the existing record.

**Crash recovery.** K01: the worker printed `HOLD after_provider_call` and was killed with SIGKILL (exit status -9, in `campaign.log`). Ledger: CLAIMED, 1 call started. Simulator: 1 call, 1 message. Restart inside the lease: nothing recovered, nothing sent. After the lease: 1 record marked UNRESOLVED (ABANDONED_CLAIM); automatic pass 0 calls; repeated request returns the existing record. Status query resolves it to ACCEPTED. Simulator at the end: 1 call, 1 message. K02 (killed after the claim, before the call): 0 calls and 0 messages until a same-key retry resolves it with 1 call and 1 message.

**Expired key.** S03.2: the simulator, called directly with the same key 86,400 s after first use, creates a second message. T08: the same situation through the ledger, 90,000 s after acceptance: the repeated request returns the existing record, the send is `NOT_CLAIMED:ACCEPTED`, the automatic pass makes 0 calls; simulator 1 call, 1 message. T05: an unresolved send 90,000 s later: the same-key retry is refused by the database (`KEY_EXPIRED`), no call is made, and the status query resolves it; 1 message.

**Scenarios without their own checkpoint row.** E05, E06, E09, C02 and the eight state-matrix seeds (XP to XCO) have no row in `scenarios.csv`. Their provider-held counts are covered by the totals, which run over every ledger key: Z02 (no ledger key has more than one held message), Z03 (233 of 233 records with a provider identifier match exactly one held message) and Z05 (the 8 records with no held message, by state). Every held message is listed in `provider_messages.csv`.

**Forbidden transitions.** 45 of 45 refused with `FORBIDDEN_TRANSITION`, state unchanged, attempted as the table owner by direct UPDATE on a record in each starting state. Conditional refusals: retry of a permanent rejection (`PERMANENT_REJECTION_FINAL`); retry past the bound (`RETRY_BOUND_REACHED`, by UPDATE and by function); change of the idempotency key and of the recipient (`IMMUTABLE_FIELD`); a forged provider identifier on an accepted record (`FORBIDDEN_UPDATE`); marking the human-accepted record DELIVERED (CHECK constraint, SQLSTATE 23514).

**Direct writes.** Runtime role: INSERT, UPDATE, DELETE, TRUNCATE on each of `send`, `send_history`, `provider_event`, `report_version`, `pharmacy`, `pharmacy_recipient`, `report`, `setting`: 32 of 32 refused with SQLSTATE 42501. Also refused (42501): CREATE TABLE in the schema, disabling the trigger, calling an internal function, replacing a function, SET ROLE to the owner. Owner role: DELETE and TRUNCATE on `send`, and UPDATE, DELETE, TRUNCATE on `send_history` and `provider_event`: 8 of 8 refused by trigger (`LEDGER_APPEND_ONLY`). After every one of the 45 attempts: ledger hash unchanged, simulator counters unchanged. Afterwards the automatic pass made 0 calls (`refusals.csv` H.auto).

## 6. Controls

| Control | What was planted | Result |
|---|---|---|
| 1 | In a temporary copy of the expected files, T01.2 expects 2 simulator messages instead of 1 | Checker exit 1, exactly one failure: `scenarios.csv T01.2: sim_messages: got '1' want '2'`. Untouched expectations: 279 passed. Real file hash unchanged |
| 2 | `sql/control/planted_no_duplicate_check.sql` on a fresh schema: the three uniqueness constraints dropped and the duplicate lookup made to answer "none" | Suite exit 1, 26 failures. Named cases, all caught on a provider-side count: A02.2 (calls 3, expected 1), A03.4 (calls 2/1), R01.2 (messages 1/0), T01.1 (calls 2/1), T03.1 (messages 1/0), **T08 (messages 2/1)**, K01.3 (calls 2/1), E02 (calls 2/1), C01 (trials with exactly one call: 0 of 200) |
| 3 | `control/classify_planted_timeout_as_failure.py` in place of `scripts/pem/classify.py`, in a temporary copy of the module: a timeout becomes a temporary rejection, which the ordinary retry path sends again | Suite exit 1, 41 failures. Named cases, all caught on a provider-side count: T01.1 (calls 2/1), T02.1 (calls 2/1), T03.1 (messages 1/0), T04.1 (messages 1/0), **T05.1 (messages 2/1)**, T09 (messages 1/0) |

The other failing checks of controls 2 and 3 are listed in `control_planted_defects.log`. They are knock-on effects (histories, later checkpoints of the same cases, totals) and are not part of the pass condition.

After the controls the schema was reinstalled clean and checked, the real files' hashes were compared with those taken before, and campaign 2 passed 279 of 279.

## 7. Failed checks, corrections and reruns

The expected files were written from the contract and the design **before the first run** and have not been changed since. Their hashes before the first run and now are equal (the engineer compared them after each correction; the working copy used for that comparison is not in the package).

| # | Run | What failed | Cause | Correction | Rerun |
|---|---|---|---|---|---|
| 1 | Campaign, first run: 268 passed, 11 failed | A10.1–A10.6 reported `sockets_created=1`, expected 0 | **Suite defect, not transport defect.** The suite counted its own counter query to the simulator, made between taking the baseline and calling the transport | The baseline is now taken inside the attempt, immediately before the transport call | Second run: `sockets_created=0` on all six |
| 2 | Same run | Z09–Z13 missing; section error `field larger than field limit` | **Suite defect.** The suite pulled the whole ledger into one CSV field to search it | The search is now done in the database with `ILIKE` | Second run: 279 passed, 0 failed |
| 3 | Controls 2 and 3, first run: control 3 `NOT SATISFIED` | Named case T06.1 was not caught on `sim_messages` | **Wrong prediction by the engineer** in the control's named list. Scenario T06 has no automatic pass before that checkpoint, so the planted defect sends nothing there; T06.1 fails on state only | T06.1 removed from the named list for control 3, with a comment in the script. The suite and the expected files were not changed to fit the prediction | Official run: 6 of 6 named cases caught |
| 4 | Guard self-test, after `campaign.py` was added | Case 9: `scripts/campaign.py` imported `socket` | The suite imported `socket` only to count socket creation in A10 | The suite now replaces `transport.socket.socket` and imports no socket module | Self-test: all PASS |
| 5 | `verify_offline.sh`, first run before packaging: `VERIFY_OFFLINE: FAILED` | Step 2: 17 fixture files "could not be read" | **Packaging defect.** `fixtures/FIXTURES_SHA256.txt` listed paths relative to `fixtures/`, and the script checks from the package root | The list was regenerated with paths from the package root. A ZIP built seconds earlier in the same command, before anyone had it, was deleted and rebuilt | `VERIFY_OFFLINE: ALL OK` |

Logs of the failed runs are in `evidence/development_runs/` (item 5 has no separate log; its output is quoted here). Before the first campaign run there were no failures to record: the guard self-test and identity control passed on their first run.

Items 1, 2 and 4 are defects in test code. Item 3 is a wrong prediction. Item 5 is a packaging defect. No defect was found in the ledger, the sender or the simulator by these runs. That is a statement about what these runs found, not a claim that there is none.

## 8. Design decisions the QA Lead may want to rule on

| # | Decision taken | Alternative |
|---|---|---|
| D-1 | "Status query found nothing" resolves UNRESOLVED to REJECTED (TEMPORARY, `NOT_RECEIVED`), which the contract's "confirmed temporary rejection" retry then sends once | Leave it UNRESOLVED and require a person. See OE-11 |
| D-2 | The ledger's same-key window is 82,800 s, one hour inside the simulator's 86,400 s | Use the full window |
| D-3 | A human decision "treat as accepted" gives ACCEPTED with no provider identifier; such a record can never become DELIVERED | Require a provider identifier; then a human decision could not resolve anything alone |
| D-4 | A human decision "treat as not sent" gives REJECTED (PERMANENT), final | Allow a new send; that is a resend (OE-3) |
| D-5 | A killed worker's claim becomes UNRESOLVED after a 300 s lease, by an explicit recovery step | Recover at once by worker identity |
| D-6 | Report versions are registered by a separate step; an unregistered version cannot be queued | Register on request |
| D-7 | Recipients are checked against the pharmacy's own list; one address may be on both lists | One pharmacy per address |
| D-8 | The simulator speaks a small JSON protocol over a Unix socket, not HTTP | An HTTP simulator on loopback; it would need TCP |
| D-9 | A provider call that cannot even connect is UNRESOLVED | Treat as not sent (OE-18) |

## 9. What was not done, and gaps

- **Not run by the engineer on the QA Lead's runtime** (PostgreSQL 16.15, `psql` 16.15, Python 3.13.18). Only 17.12 / 19.0 / 3.12.3 were available to the engineer. *Since the candidate:* the QA Lead ran the candidate on her runtime, all green. The RW-1 additions have run on the engineer's runtime only.
- **The `sudo` bootstrap path for a system cluster was written and not run.**
- **Clean extraction ran on the same VM.** No second machine.
- **Documentation references were recalled, not opened** (no network).
- **No real provider, domain, mail client, PDF or patient data** (by scope).
- **Contract text.** `CONTRACT.md` was typed from the Director's pasted contract, not copied from a file. If a contract file exists, compare it.
- **Git.** No mutating git command was run. Nothing is committed. That is the Director's.
- **Other modules.** PROTO-MATH-VECTORS, PROTO-FUL-API and PROTO-REFDATA were not modified; their databases were not connected to.

## 10. Rework RW-1 — a status query that gets no usable answer

**The gap, as the QA Lead found it.** She changed one line in `scripts/pem/worker.py`, `op_reconcile`, status branch, so that a status query that timed out or returned rubbish was read as "the provider never received it". The send became a temporary rejection and the automatic pass sent it again. The candidate's suite passed with that defect in place. Cause: the candidate's simulator could fail send calls only; a status query always answered cleanly. Her own probe (QA-8) showed the real sender is correct. The gap was in the suite.

**What changed.**

| File | Change |
|---|---|
| `scripts/provider_sim.py` | A second scripted list, for status queries: `status_no_answer` and `status_unreadable`. Per-reference and total counters for status queries and for those without a usable answer. The send-fault list and every existing rule are untouched |
| `scripts/campaign.py` | Section Q (cases Q00 to Q07), 7 appended history rows, and end-of-run totals (N01 to N06). All of it runs **after** the candidate's totals section, so every candidate outcome is produced exactly as before |
| `scripts/control_planted_defects.py` | Control 4 |
| `scripts/run_all.sh`, `scripts/verify_offline.sh`, `scripts/build_handoff.sh` | Control 4 in the labels and checks; step 4b (additions only); the verdict's hash; the new ZIP name |
| `fixtures/reports.csv` | 7 report identities added (`RPT-Q01` to `RPT-Q07`) |
| `fixtures/expected/` | 48 expectations added (below). `fixtures/EXPECTED_CANDIDATE_SHA256.txt` records the candidate's 12 files |

**Not changed: the sender and the ledger.** SHA-256 of `scripts/pem/worker.py`, `scripts/pem/classify.py`, `sql/10_schema.sql`, `sql/20_functions.sql` before and after the rework are equal (compared by the engineer; control 4's log prints the hashes of the real files). `scripts/pem/db.py`, `transport.py`, `render.py`, `runtime.py` are also unchanged.

**The new cases.** In each, after the send is UNRESOLVED: a status query with no answer, then the automatic pass; a status query with an unreadable answer, then the automatic pass; 60 simulated seconds later (the retry delay) the automatic pass; 3,600 s later the automatic pass again; then a clean status query.

| Case | Situation | Before the clean query (checkpoints .1, .2, .3): state; automatic-pass calls; simulator calls / dropped / messages for the pair | After the clean query |
|---|---|---|---|
| Q01 | accepted, answer lost; inside the key window | UNRESOLVED; 0, 0, 0+0; 1 / 0 / 1 throughout | ACCEPTED (STATUS_QUERY); 1 / 0 / 1 |
| Q02 | never received; inside the key window | UNRESOLVED; 0, 0, 0+0; 0 / 1 / 0 throughout | REJECTED (TEMPORARY: NOT_RECEIVED), then one bounded retry: ACCEPTED; 1 / 1 / 1 |
| Q03 | accepted, answer lost; 25 h later, after the key window | UNRESOLVED; 0, 0, 0+0; 1 / 0 / 1 throughout | ACCEPTED (STATUS_QUERY); 1 / 0 / 1 |
| Q04 | never received; after the key window | UNRESOLVED; 0, 0, 0+0; 0 / 1 / 0 throughout | REJECTED, then one retry: ACCEPTED; 1 / 1 / 1 |
| Q05 | abandoned claim: worker killed after the provider call | UNRESOLVED (ABANDONED_CLAIM); 0, 0, 0+0; 1 / 0 / 1 throughout | ACCEPTED (STATUS_QUERY); 1 / 0 / 1 |
| Q06 | abandoned claim: worker killed before the provider call | UNRESOLVED (ABANDONED_CLAIM); 0, 0, 0+0; 0 / 0 / 0 throughout | REJECTED, then one retry: ACCEPTED; 1 / 0 / 1 |
| Q07 | abandoned claim, killed after the call; after the key window | UNRESOLVED (ABANDONED_CLAIM); 0, 0, 0+0; 1 / 0 / 1 throughout | ACCEPTED (STATUS_QUERY); 1 / 0 / 1 |

Each case made 3 status queries, 2 without a usable answer. In every case the simulator ends with exactly one message for the pair. Q00.1 and Q00.2 show the two failures as the sender's transport sees them (`no_reply`, `garbage`); Q00.3 shows the next query answers again.

**Counts.**

| | Candidate | This issue |
|---|---|---|
| Expectations per campaign | 279 | 327 = 279 unchanged + 48 added |
| Added: `status_faults.csv` | | 31 |
| Added: `simulator_status.csv` | | 4 |
| Added: rows appended to `histories.csv` | | 7 |
| Added: `totals_rw1.csv` | | 6 |
| Outcome files compared between campaigns | 16 | 19 |
| Simulator at the end of the run: send calls received / dropped / status queries / messages held | 255 / 5 / 10 / 241 | 263 / 7 / 34 (16 without a usable answer) / 249 |
| Controls | 3 | 4 |

**Additions only.** The 11 candidate expected files other than `histories.csv` are byte-identical to the candidate's; `histories.csv` has the candidate's 43 rows as an unchanged prefix. In this issue's run, the 12 checked outcome files of the candidate's run are unchanged (`histories.csv` as a prefix). The candidate's 279 expectations still pass against the candidate's evidence. `scripts/verify_offline.sh` step 4b checks all three. The four export files (`ledger_sends.csv`, `ledger_history.csv`, `provider_events.csv`, `provider_messages.csv`) have no expected file and do differ from the candidate's: they now include the seven new sends, and three earlier records end in a different state (next paragraph).

**Side effects of running section Q after the state matrix, stated plainly.** (1) The matrix section leaves one send parked in PREPARED (seed XP). The automatic pass rightly sends such a send. Section Q sends it openly as its first step (Q00.0: 1 call, then 0) so that every later "automatic-pass calls" figure counts only what the case caused. (2) Q05's recovery step also marks the two long-parked claims of C02 and of matrix seed XC as abandoned, so Q05.1 reports `recovered=3`, and at the end of the run no record is PREPARED or CLAIMED (N04). Neither affects any candidate expectation, because the candidate's checks and totals are taken before section Q.

**Control 4.** `scripts/control_planted_defects.py` copies the module to a temporary directory, replaces the one line there exactly as the QA Lead did, runs the whole suite from the copy, and judges named checks by a provider-side column. The named checks and columns were written down before its first run.

| Named check | Column | Simulator shows / expected | What happened |
|---|---|---|---|
| Q01.3 | `sim_calls` | 2 / 1 | a second send call for a message the provider already held (absorbed by the key, inside the window) |
| Q02.3 | `sim_messages` | 1 / 0 | sent on no evidence |
| Q03.3 | `sim_messages` | 2 / 1 | **a duplicate**: the key had been forgotten |
| Q04.3 | `sim_messages` | 1 / 0 | sent on no evidence |
| Q05.3 | `sim_calls` | 2 / 1 | a second send call after a crash |
| Q06.3 | `sim_messages` | 1 / 0 | sent on no evidence |
| Q07.3 | `sim_messages` | 2 / 1 | **a duplicate** after a crash and the key window |

Result: suite exit 1, 284 passed, 43 failed; all 7 named checks caught on the provider-side column. The other 36 failing checks are listed in `control_planted_defects.log`; they are the other checkpoints, histories and end-of-run totals of the same seven cases. None of the candidate's 279 checks fails under this defect, which is the gap the QA Lead found. The real `worker.py` is never modified; its hash is printed before and compared after.

**This issue's run** (`evidence/run_2026-12-08_rw1/`):

| Check | Result |
|---|---|
| Guard self-test; guard identity control | 25 verdicts PASS, 0 FAIL; identity control PASS |
| Campaign 1; campaign 2 | 327 of 327 each |
| Campaigns compared | 19 outcome files identical |
| Control 1 | caught: exactly one failure, T01.2 |
| Control 2 | suite failed (296 passed, 31 failed); all 9 named cases caught on a provider-side count |
| Control 3 | suite failed (258 passed, 69 failed); all 6 named cases caught on a provider-side count |
| Control 4 | suite failed (284 passed, 43 failed); all 7 named cases caught on a provider-side count |
| Real implementation after the controls | restored; campaign 2 passes |
| Concurrency: which worker made the call | worker A 106, worker B 94 in campaign 1; 101 and 99 in campaign 2 (from `campaign.log`) |

**Failed checks during the rework** (continuing the numbering of section 7):

| # | Run | What failed | Cause | Correction | Rerun |
|---|---|---|---|---|---|
| 6 | Before any run of the new cases | — (found by reading, not by a run) | **Wrong prediction by the engineer.** Two new expectations assumed Q05's recovery would mark 1 record; it also marks the two parked claims of C02 and XC | Q05.1 expects `recovered=3`; N04 expects CLAIMED=0, UNRESOLVED=3. Changed before the first run | — |
| 7 | `bash -n scripts/verify_offline.sh` | Syntax error in the new step 4b (a quote) | **Packaging-script defect.** Caught by the syntax check; nothing had run | Quote fixed | Syntax check passes |
| 8 | Extended campaign, first run: 321 passed, 5 failed | Q01.1 `auto_calls=1`, expected 0; N01, N03, N04, N05 each off by one send | **Suite sequencing defect, and four wrong predictions with the same cause.** The first automatic pass of section Q sent the parked PREPARED seed XP. The sender did what it should | The seed is now sent openly as step Q00.0, with its own expectation. Q01.1's expectation was **not** changed. N01, N03, N04, N05 were corrected by the one send (they had been predicted as if XP stayed parked). The 31 `status_faults.csv` rows and the 7 history rows are as written before the first run | Second run: 327 passed, 0 failed |

The log of the first run is `evidence/development_runs/run_6_rw1_first_run_expectations.log`. None of the candidate's 279 expectations was touched. Among the 48 new ones, six values were corrected as described (two before any run, four after the first run), each because the engineer's prediction of the suite's own bookkeeping was wrong, not to make a failing behaviour pass.

## 11. Rework RW-2 — records

| Asked | Done |
|---|---|
| QA Lead's runtime in `DEPENDENCIES.md` and `RESTORE_WITHOUT_REPOSITORY.md` | Added: PostgreSQL 16.15, `psql` 16.15, Python 3.13.18, socket mode; marked "candidate only" |
| Verdict in `QA_RECORDS/` unchanged, with its SHA-256 | `QA_LEAD_VERDICT_PROTO_EMAIL_2026-12-08.md`, `43dde49570b3475d3a45f6f4449d85b11efeaca0ec82611d79a3cdcc57c8f7a0`; checked by `verify_offline.sh` step 3 |
| QF-E1 to QF-E5 in `FINDINGS.md` and `PHASE_6_TRANSFER.md` | `FINDINGS.md` section 6.3; `PHASE_6_TRANSFER.md` section 5. Recorded as the QA Lead's; not reproduced by the engineer; not fixed, as ordered |
| The QA Lead's independent checks, attributed to her | `FINDINGS.md` sections 6.1 and 6.2 |
| The three product questions in `OPEN_DECISIONS.md` | OE-19, OE-20, OE-21 |
| Re-issue as `PROTO_EMAIL_HANDOFF_FINAL_v1_0.zip` with rebuilt checksums, inventory, sidecar and a fresh clean-extraction transcript on a newly initialised server; both campaigns and all controls run again | Done; the transcript is beside the ZIP |
| Do not claim closure | Not claimed anywhere |

**What was not done.**

- QF-E1 to QF-E4 are not fixed and not tested by the engineer. The verdict asked for them to be recorded and for the sender's behaviour to stay as it is.
- The RW-1 additions have not run on PostgreSQL 16 or Python 3.13.
- The QA Lead's own probes (QA-1 to QA-8, her twelve planted defects) are not in this package; only her summary of them is.
- Of her twelve planted defects, this package's controls plant three (duplicate check removed, timeout as failure, and now the status-query line). The other nine are caught by the suite according to her verdict, but are not shipped as controls.

# ENGINEERING_REPORT — PROTO-LIBERTY (#7)

**Final v1.0, 2026-12-10.** The replacement for the candidate of the same day, reworked on the QA Lead's verdict (`QA_RECORDS/QA_LEAD_VERDICT_PROTO_LIBERTY_2026-12-10.md`, items RW-1 to RW-3). Built by the Engineer under `CONTRACT.md` v1.0, Addendum 01 and Addendum 02. Closure is not claimed; it is the QA Lead's.

## 1. What was built

| Part | State |
|---|---|
| **A.** Local rehearsal on invented data | Complete, with the rework. Official run: `evidence/run_2026-12-10_rework/`, ending `RUN_ALL: ALL OK`. The candidate's run is kept in `evidence/development_runs/run3_candidate_superseded/` (summary and control log only). |
| **B.** Live read-only discovery | **BLOCKED.** One request was made; it never reached the service (connection time-out). No sign-in was attempted. Scripts, plan, ledger and leak check are in the package. |
| **C.** Real pages through the importer | **Did not run:** there are no pages. The script was exercised on invented pages only. |

Because Part B did not run, the simulated feed is shaped on Frank's code and on assumptions. Every feed rule is marked "assumed" (`FEED_ASSUMPTIONS.md`).

## 2. How isolation is enforced, and which roles exist

| Role | What it can do | Who uses it |
|---|---|---|
| The OS user who initialised the private server | Server superuser. Bypasses everything. | `setup_admin.sh` only, once, over the local socket |
| `cyph_plb_owner` | Owns the tables. Not subject to the read barrier. | `reset_schema.py` only: installs the schema and the two stores |
| `cyph_plb_importer` | May call four functions. No privilege on any table. | The importer |
| `cyph_plb_reader_a`, `cyph_plb_reader_b` | May read their own store's rows in four tables. No write privilege. | Reading back, grading, isolation checks |

- **Reading** is blocked by row-level security on `claim`, `claim_history`, `import_run` and `rejected_row`. The policy compares the row's store with the store of the connected role (`session_user`, so `SET ROLE` cannot change it).
- **Writing by the importer** goes through `open_run`, `store_page`, `record_progress` and `close_run`. They run with the owner's rights; that is the only way a role with no table access can write.
- **The store is never passed.** `open_run` takes a key-and-NPI pair and looks the store up. Every later call names the run. The run's store cannot be changed by any function, and a direct update is refused.
- **A run can be written to only by the database session that opened it** (rework RW-1; the mechanism is described in section 2a). `store_page`, `record_progress` and `close_run` refuse every other session with `PLB02`.
- **The suite never runs as the owner or the superuser after setup.** Each campaign writes every connection to `roles_used.tsv`; two checks grade it.
- **The owner role is a member of the importer role.** This is new, and is set once by the bootstrap. It lets the functions see when an importer session started (section 2a). The importer role has no table privilege, so the owner gains nothing else by it.
- **The guard** (`scripts/plb/db.py`) is the only place `psql` is started. It allows `cyph_proto_liberty`, and `cyph_proto_liberty_live` only when asked for as live. It refuses `cyph_proto_math_vectors`, `cyph_proto_refdata` and `cyph_proto_email` by name, any address but the literal `127.0.0.1`, and a server whose reported identity differs. 28 self-test cases.

## 2a. Run ownership and blocking after the rework (RW-1)

**What was wrong.** A run's ownership rested on an advisory lock, and work for a store was put in order by another advisory lock. Any role can take an advisory lock by hand. So a session that took a dead run's lock could write to it, and a session holding the right lock could stall another store.

**What it is now.** No advisory lock is used anywhere.

- **Ownership is a row, not a lock.** When `open_run` has matched the key-and-NPI pair, it writes one row into `plb.run_session`: the run, the session's process number, and the moment the session started. Both values are read from the server (`pg_backend_pid()` and the session list), never taken from the caller.
- **A write is allowed only if that row names the calling session.** `plb.run_is_mine` compares the row with the caller's own process number and start time. A later session that happens to get the same process number has a different start time.
- **No caller can touch the row.** No role but the owner has any privilege on `plb.run_session`: it cannot be read, written or locked. The two functions that read it cannot be called by the importer or a reader.
- **The row is removed when the run ends:** on `close_run`, on a page refused for location, and when the run is found dead.
- **Dead runs.** When a run for a store is opened, every run of that store still marked "running" whose recorded session is no longer in the server's session list is marked incomplete. A lock held by someone else can no longer make a dead run look alive.
- **Order within a store.** `open_run` and `store_page` lock the store's own row in `plb.store`. No role but the owner has any privilege on that table, so nobody can take that lock by hand.
- **Nothing is shared between stores.** The simulated clock was one row for the whole database; a session that kept a page uncommitted for store A would have held it against store B. There is now one clock row per store.

**What a caller can still do by hand, and why it gives nothing.** It can take any advisory lock: nothing looks at them. A reader can take the weakest table lock on the claim table and keep a transaction open: that stops no insert or update. The suite does all of this during store B's import (attack c).

**Limits.**

- A run whose session is alive but idle stays "running" until that session ends. The product needs a time limit as well.
- Session identity does not survive a connection pooler (`PHASE_5_TRANSFER.md`).
- An importer that holds both pairs can still open runs for both stores. That is its job (Addendum 01).

## 2b. Rows that cannot be stored (RW-2)

- **A page arrives as `json`, not `jsonb`.** A NUL character cannot be made into `jsonb`, so the old function failed before it ran. Each row is now converted alone; a row that will not convert is rejected alone.
- **Each row is applied inside its own guarded block.** A length limit, a format check or any data error raised by the database rejects that row only; what the row did is undone; the page goes on.
- **Limits** are in `FEED_ASSUMPTIONS.md`: claim identifier 64 characters, drug code 32, quantity 20, paid amount 16, raw text 64. The tables enforce them too.
- **The importer never ends in a traceback.** On a database error it reports the error class only (the message text could quote a row value), closes the run as incomplete if it can, and exits with code 12.

## 3. The rule for old and new

A row is applied only if its last-changed marker is newer than the stored one. Same marker and same content: unchanged. Same marker, different content: rejected. Older: not applied, counted as unchanged and as stale. Details and limits are in `FEED_ASSUMPTIONS.md`.

## 4. How each failure is produced

| Failure (L-10, L-11) | How |
|---|---|
| (a) The feed fails on a middle page | The simulated feed is told to answer page 2 with status 500, once. |
| (b) Killed after a page is stored, before progress | The importer sends itself `SIGKILL` after the page's transaction commits and before `record_progress`. Exit code -9. |
| (c) Killed partway through a page | The importer sends itself `SIGKILL` after `store_page` has run inside an open transaction and before `COMMIT`. The database rolls the page back. |
| (d) A page arrives cut short | The feed announces the full length and sends half the body. |
| The feed changes while read | After page 1 is served, the feed switches to a dataset with one more claim that sorts first. |
| Two at once | Three importer processes are started together: two for store A, one for store B. Five trials. |

In (b) and (c) the importer is really killed as a process. The run stays "running" and is marked incomplete when the next run for that store opens.

Added in the rework:

| Case | How |
|---|---|
| A database error during a run | A test hook makes the importer send page 2 with a page number the database refuses (`PLB04`). No row can cause a database error any more, so a hook is needed. |
| A claim dropped before a restart | The importer is killed during page 3; the next stage serves a dataset without the first claim and restarts. |
| A run left open by a crash, then attacked | The importer is killed after page 1 is stored. Sessions opened by the suite then take locks by hand and call the import functions. |
| An attacker holding locks while another store imports | A suite session opens a run for store A, takes locks by hand, stores a page and does not commit; store B's importer is then run as a separate process with a 60-second limit. A hang would be recorded as `HUNG`, not left to stall the suite. |

**Part B guard and leak check, on invented data.** The live client's guard has 16 self-test cases (other methods, hosts, ports, paths and parameters are refused before a connection). The pull, the profile and the Part C import were run against invented pages in a scratch folder. A planted leak (a line naming an invented person and an invented prescription number) was caught by the leak check, which printed line numbers and field names only.

## 5. How the expected results were made independently

- **Method:** `expected/make_expected.sh` and `expected/make_isolation_expected.sh`: shell, `awk` and `sort`. No Python and no SQL. They share no code with the importer (Python and PL/pgSQL), the simulated feed (Python) or the checker (Python).
- **What they produce:** for each of 48 stages and each store, the full expected set of claims with field values, the history, every run record with its counts and status, and the rejected list; the end state after the trials; and 183 expected isolation results.
- **Written first:** 414 fixture and expected files were hashed into `expected/FROZEN_BEFORE_IMPORTER_SHA256.txt` at 2026-12-09T11:21:22Z. At that moment the importer had never run against the simulated feed.
- **How the order can be checked:** only partly. The hash list shows the files have not changed since it was written, and `run_all.sh` and `verify_offline.sh` check that and rebuild every expected file from the fixtures. That the list was written before the importer first ran rests on its timestamp and my word; the repository has no commit to anchor it. What I can show: the first importer run failed nine checks, none in an expected file's favour, and no expected file was changed to make it pass (section 7).
- **The rework's expected results** were made the same way by a second script, `expected/make_expected_rw.sh` (shell, `awk`, `sort`), from a second stage plan, `fixtures/stages_rw.tsv`. It reads and writes nothing of the first part. 138 fixture and expected files were hashed into `expected/FROZEN_REWORK_BEFORE_IMPORTER_SHA256.txt` at 2026-12-10T05:57:15Z. At that moment the reworked functions and importer did not exist. As before, that order rests on the timestamp and my word. The first reworked campaign passed all 1,092 checks, and no expected file was changed afterwards.
- **Before the freeze,** the database functions were smoke-tested once with two hand-made rows. That is how I saw the schema installed. It used no fixture and no expected file.
- **Graded against stored data:** outcome files are written by reading the tables back as each store's reader role, exactly as `psql` prints them, and compared with the expected files.

## 6. Assertion counts

**Totals after the rework**

| Count | Value |
|---|---|
| Named checks per campaign | **1,092**: the candidate's 804, unchanged, and 288 new |
| Single values compared | 66,345: 57,197 as before, and 9,148 new |
| Campaigns | 2, both 1,092 of 1,092; outcome files identical |
| Controls | 10: the candidate's 5, and 5 new |

**The 288 new checks.** Every one has a name starting with `rw/`.

| Count | Value |
|---|---|
| File comparisons (16 read-back points of the 17 rework stages; 2 stores; 4 files) | 128 |
| Attack checks on run ownership and blocking (RW-1), and "no result without an expectation" | 38 |
| How each import ended as a process: exit code, no traceback (RW-2) | 17 |
| Count-identity checks, one per rework run | 17 |
| "Last updated and fingerprint unchanged unless a run changed the claim" | 32 |
| Forbidden-value searches (the forged claim, the over-long values, a dropped field value) | 56 |

**The candidate's 804 checks, unchanged**

| Count | Value |
|---|---|
| Named checks per campaign | 804 |
| of which file comparisons (48 stages, the end state, the state after the isolation attempts; 2 stores; 4 files) | 401 |
| of which isolation and privilege checks | 184 |
| of which count-identity checks (one per run, one per trial and store) | 58 |
| of which "last updated and fingerprint unchanged unless a run changed the claim" | 96 |
| of which forbidden-value searches | 51 |
| of which address refusals | 9 |
| of which role checks | 5 |
| Single values compared | 57,197 |
| Trials of two imports at once | 5 |

**Controls** (`evidence/run_2026-12-10_rework/controls/controls.log`). Each ran on a temporary copy; the real files were hashed before and after and are unchanged.

| Control | Result | Named checks that failed, from stored data |
|---|---|---|
| 0. A wrong expectation | 1 check fails | `stage_07/A.claims`: expected 11 cents, stored 10 |
| 1. The key loses the store | 250 fail | `stage_02/A.claims`, `stage_02/B.claims`: store B's import overwrote store A's claims |
| 2. Progress recorded before the page is stored | 189 fail | `stage_23/A.claims`, `stage_31/B.claims`: page 2's claims are missing after the restart; `stage_23/A.runs` |
| 3. Replay inserts duplicates | 407 fail | `stage_03/A.claims`, `stage_04/B.claims`: claims stored twice |
| 4. The read barrier is removed | 534 fail | six `isolation/read.*` checks: a reader sees the other store's rows (47, 62, 28 …); `stage_02/A.claims` |

| **0R. A wrong expectation in the rework part** (new) | 1 check fails | `rw/stage_72/A.claims`: expected 1601 cents, stored 1600 |
| **5. The ownership check is removed** (new; required by RW-1) | 41 fail | the three `rw/attack/a.importer.*` checks: "NOT REFUSED"; `rw/stage_77/B.claims`: the forged claim is stored; `rw/stage_77/B.runs`; two of the candidate's own checks |
| **6. Ownership is checked for the session, not for the run** (new) | 11 fail | two `rw/attack/b.*` checks: "NOT REFUSED"; `rw/stage_77/B.claims`, `rw/stage_77/B.runs` |
| **7. A lock any caller can take is put back into the import path** (new) | 6 fail | both `rw/attack/c.*.store_B_import` checks: "exit HUNG"; `rw/importer_exit/stage_79`; `rw/stage_79/B.runs` |
| **8. The length limit on the paid amount is removed** (new) | 63 fail | `rw/stage_64/A.rejected`, `rw/stage_64/A.claims`, `rw/stage_66/B.rejected` |

The failure counts of controls 1 to 4 are higher than in the candidate (which had 249, 121, 360 and 441), because rework checks fail under those defects too.

Controls 5 to 8 must also run to their end: a control that stops the campaign with a crash counts as not caught. All four ran to their end. In control 7 store B's import waits on the attacker's lock; the suite stops it after 60 seconds and records `HUNG`. In control 8 the 20-digit amount reaches the database's own limit; the guarded block rejects that row alone ("row could not be stored") and the campaign goes on.

Controls 6, 7 and 8 were not asked for. I added them because control 5 alone does not show that the checks for attack b, for blocking, and for the length limits can fail.

Control 2 needed three changes in the copy, because the real database refuses that order twice: the importer's step order, the function's check, and a table constraint.

## 7. My mistakes and corrections

1. **Nine checks failed on the first campaign, through a fault in my suite.** My "insert" attempt copied rows into tables with a generated identity column. PostgreSQL refused it with a different error (428C9) before it checked privilege, so the result was not the expected 42501. I changed the attempt to `insert … default values`. No expected file changed. The failing output is kept in `evidence/development_runs/run1_nine_suite_faults/`.
2. **The first live request was made with a file that did not match the order.** The credentials file named the key line `LIBERTY_CUSTOMER`. The script refused before any request. I asked the Director twice; he decided the script should accept that name.
3. **A step that got no answer was recorded as done.** After the failed first request, the pull script would have skipped step S1 on a rerun. Corrected: a step with no status is run again. The request still counts against the budget.
4. **I read one file in the live folder that I should have left to a script.** After releasing the connection check through the leak check, I ran a stray `cp` of that same output file to `/dev/null`. Nothing was shown and the file holds no real value, but the rule is that I do not touch the live folder directly.
5. **An earlier draft of `FINDINGS.md` gave two wrong counts** (ten kinds of bad row, five refused identifiers). Corrected to eleven and six after counting the fixtures.
6. **Two documents told the reader to run `verify_offline.sh` with `sh`.** It is a bash script and fails under `sh`. I found this when I ran the command as documented. Corrected to `bash`.
7. **The forbidden-value search looked for the server log at a fixed path.** It was the path of my own server. On a reviewer's server it would have searched the wrong log or none, silently. I found this while preparing the clean-extraction run. Now the setup script records the server's folder, the search reads the log of the server it is connected to, and a log that cannot be found fails the check. The first official run and the first ZIP were made before this correction; I discarded both, undelivered, and reran everything. The superseded run's summary and control log are kept in `evidence/development_runs/run2_first_official_superseded/`.
8. **The candidate rested run ownership on a lock that any role can take (QF-L1).** I treated holding an advisory lock as proof of who opened the run, and never tested taking it by hand. The QA Lead did. The same mistake let a reader stall another store. Corrected in the rework (section 2a).
9. **In the candidate, one row could stop a store's import for good (QF-L2).** I checked the shape of a number but not its size, and passed the page in a type that cannot hold a NUL character. The importer had no handler for a database error. Corrected (section 2b).
10. **The candidate did not test or state the claim dropped on a restart (QF-L3).** Its findings mentioned a dropped row inside one run only. Now tested and stated.
11. **While reworking, my first version of the importer's error handling was needlessly indirect** (two wrapper functions that did nothing). I replaced it before any run.
12. **In the PROTO-PDF handoff the same day, I told the Director files were in Downloads without looking.** Not part of this module, but it is why every statement about a file here was checked by command before it was written.

## 8. What I could not do

- **Reach Liberty.** Parts B and C are blocked (OD-1).
- **Mark any feed rule "observed live".**
- **Show the "written first" order by anything stronger than a timestamp.**
- **Test a feed that drops a row between page requests,** or a service that shortens a page itself.
- **Prove the two store-A runs overlapped** other than by their simulated start and end times.
- **Run on a second PostgreSQL version or a second machine.** The clean-extraction run used the same VM with a newly initialised server.
- **Test the hosted product's isolation** (L-24).

## 9. Layout

```
CONTRACT.md, QA_RECORDS/         the contract, the review, both addenda, my questions (unchanged)
REQUEST_PLAN.md                  Part B plan and the check against the Director's conditions
sql/                             bootstrap, schema, functions
scripts/plb/                     guard (db.py), feed client, importer
scripts/                         simulated feed, campaign, checker, controls, run_all, verify_offline, build, cleanup
scripts/live/                    Part B and C: client and guard, pull, profile, leak check, gate, Part C import
fixtures/                        invented stores, feed datasets, stage plan, and the script that wrote them
expected/                        expected results, the two scripts that write them, the frozen hash list
expected/rw/, fixtures/*_rw.*    the rework's expected results, stage plan and fixture script; its own frozen hash list
evidence/run_2026-12-10_rework/  the official run: two campaigns, controls, logs
evidence/development_runs/       earlier runs: the first run's nine failures, the superseded runs, the first rework campaign
CHANGES_SINCE_CANDIDATE.md       every file changed or added since the candidate
live_results/                    what left the live folder: ledger, connection check, Part C result, leak check
```

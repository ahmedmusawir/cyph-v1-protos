# ENGINEERING_REPORT — PROTO-REFDATA

Engineer: Claudy (Claude Code). Date: 2026-12-07. Authority: the Director's order for #4 of 2026-12-07; `CONTRACT.md` v1.0; decision D-R1.
**Status: final issue after the QA Lead's verdict ACCEPTED WITH REWORK, NOT CLOSED (2026-12-07). Rework RW-1 and RW-2 are applied and described in sections 10 and 11. The rework is not yet verified by the QA Lead. No closure is claimed.**

Sections 1 to 9 describe the work as first delivered, with figures brought up to the re-run of 2026-12-07 after the rework. Evidence paths below are relative to `evidence/run_2026-12-07_rw1/`. The candidate's evidence is kept unchanged in `evidence/run_2026-12-07/`. "A-nn" are assertion ids in `campaign_N/actual/assertions.csv`, with detail in `campaign_N/assertions_detail.txt`. "F/X/S/W-nn" are lookup cases in `fixtures/expected/lookups.csv`.

## 1. Before any write: guard, database and role

Checked before the first write, as ordered:

| Item | Value | Evidence |
|---|---|---|
| Dedicated database | `cyph_proto_refdata` | `campaign_1/environment.txt` |
| Runtime role | `cyph_prd_runtime`, not a superuser. SELECT everywhere; INSERT and UPDATE on staging; INSERT on audit and update-check rows; **no write privilege on the published tables `release` and `price`** (changed by RW-1; the candidate granted INSERT) | `environment.txt`; `sql/10_schema.sql` |
| Owner role | `cyph_prd_owner`, not a superuser. Owns the schema. Used only to install the schema, to empty the database before a campaign, and by the planted-defect control | `environment.txt`; `scripts/reset_schema.sh` |
| Server | A **private throwaway PostgreSQL server** owned by the engineer's OS user, data under `~/.cache/cyph-protos/refdata/` outside the repository. Campaigns: `127.0.0.1:54329`. Clean-extraction check of this issue: a newly initialised server on a local socket, port 54332 (the candidate's was port 54331) | `environment.txt`; the handoff verification file |
| Connection guard | `scripts/guard.sh`, sourced by every script that touches the database | `campaign_1/guard_selftest.log` (8 cases, all PASS) |
| Identity control | Runtime role logged in successfully to database `postgres` on the same server; the unmodified guard then refused with exit 3 "unexpected server identity" | `control_guard_identity/guard_identity_control.log` |

Why a private server and not the system cluster: it needs no `sudo`, so the work did not have to stop for the Director, and it is a different server process from the one that holds `cyph_proto_math_vectors`. The math database was never named in a connection, never connected to, and is refused by name in the guard. The system-cluster path (`setup_admin.sh … --sudo-postgres`) is written and **was not run**.

## 2. What ran

| Step | What | Result |
|---|---|---|
| Slice | `build_ful_slice.py` on the three parents | 33 NDCs; 29 rows per month; reproduced byte for byte on a second run |
| Guard identity control | `guard_identity_control.sh` | PASS |
| Campaign 1 | `campaign.sh` from an empty database, 2026-12-07 11:28:26Z–11:28:50Z | 218 of 218 expected results; exit 0 |
| Control 1 | `control_wrong_expectation.sh` | caught: exit 1, exactly one failure, case F02 |
| Control 2 | `control_planted_fallback.sh` | caught: exactly F14, F16, F18, S06 fail; real function reinstalled with the same definition hash; 61 of 61 lookups pass again |
| Campaign 2 | `campaign.sh` from an empty database, 11:29:06Z–11:29:30Z, after the controls were removed | 218 of 218; exit 0 |
| Comparison | `compare_campaigns.sh` | 9 outcome files identical |
| Candidate outcomes unchanged | `compare_with_candidate.sh`, both campaigns | 7 outcome files byte-identical to the candidate's; the candidate's assertion rows unchanged with 7 appended; 1 file added |
| Offline check | `verify_offline.sh` with the parents | ALL OK |
| Clean extraction | ZIP unpacked outside the repository; fresh server; `run_all.sh` | in the handoff verification file beside the ZIP |

The 218 expected results per campaign are: 61 lookups, 41 audit events, 41 assertions, 19 load outcomes, 19 staging records, 11 rejection reasons, 9 releases, 9 release invariants, 8 update checks. The candidate had 202: the same without the 9 release invariants and without assertions A32 to A38. The candidate run (09:26:56Z–09:28:01Z) is in `evidence/run_2026-12-07/`.

PostgreSQL versions actually tested by the engineer: **server 17.12, client `psql` 19.0.** No other server version is installed on the VM, so none was tested. Nothing in the module names a server major version. The QA Lead ran the candidate on server 16.15 with `psql` 16.15 (section 11); the RW-1 change has not run on 16.

## 3. D-R1 conditions

| Condition | How it is met | Evidence |
|---|---|---|
| 1. Dedicated local database, non-superuser runtime role | `cyph_proto_refdata`; `cyph_prd_runtime` | `environment.txt` (`runtime_is_superuser=f`) |
| 2. Every database script rejects non-local destinations and any other database | Guard validates the endpoint before connecting and the server identity after; self-test case 8 scans that every script running `psql` sources the guard | `guard_selftest.log` cases 1, 4, 5, 6, 8 |
| 3. No env file loaded or inspected | No script reads one. The endpoint file holds two lines, lives outside the module and is parsed, not sourced. The engineer opened no env file | `guard_selftest.log` case 7 |
| 4. No gcloud | None | `guard_selftest.log` case 7 |
| 5. Director checks no env file is staged before any commit | The Director's. The engineer ran no git command that changes anything | — |
| 6. Reassess isolation before hosted services or real pharmacy data | Not triggered: no hosted service, no pharmacy data | — |
| Addition: refuse `cyph_proto_math_vectors` by name | Before connecting (target name) and after (server identity) | `guard_selftest.log` case 3 (refused with zero `psql` calls) and case 4 |
| Math guard pattern with the identity control | Ported | `control_guard_identity/` |
| Endpoint configurable | Two-line file outside the module; loopback address or local socket directory only | Campaigns on loopback TCP; clean extraction on a socket |
| Versions recorded, none hard-coded | `prd_versions` | `environment.txt` |

## 4. Contract clauses mapped to evidence

| # | Contract requirement | Evidence |
|---|---|---|
| C-01 | FUL extracts for 2026-04/05/06 from #3; parent hashes, fixture hashes, deterministic rule | `SLICE_RULE.md`; `fixtures/ful_slice/SLICE_MANIFEST.csv`; `fixtures/FIXTURES_SHA256.txt`; `verify_offline.sh` step 6 |
| C-02 | Slice includes the named NDC, leading zeros, disappearance, later appearance, changed rate, equal rate with different string, three or more midpoints, every unit type | `fixtures/ful_slice/SLICE_SELECTION.csv`; lookups F01–F36 |
| C-03 | Multi-date synthetic AAC and WAC, marked SYNTHETIC in every lookup result | A26; lookups S02–S09, W01–W05 (marker column), including the no-reference results S06 and W04 |
| C-04 | Calc period, publication date, derived effective date and retrieval hash stored separately | A28; `actual/releases.csv` |
| C-05 | Publication dates from the local listing fixture | `fixtures/listing/`; audit events `PUBLICATION_DATE_VERIFIED` in `actual/audit_events.csv` |
| C-06 | Simulated HTTP 403; release stays staged and reports "could not check for updates" | A07, A08, A09, A11; `actual/update_checks.csv` C01, C04 |
| C-07 | Successful check with no new release is a distinct outcome | A19; `update_checks.csv` C06 |
| C-08 | Raw and normalized NDC stored separately; exactly 11 ASCII digits; leading zeros kept; ten-digit and malformed rejected | A27; load L08 with reasons R09–R11; lookups X05–X09 |
| C-09 | Raw rate string, exact decimal and unit stored; both rate forms verified for every loaded row | A23; `campaign_N/rate_verification.log` (9 releases, 114 rows); `CHECK (rate_dec = rate_raw::numeric)` in `sql/10_schema.sql` |
| C-10 | Whole-release accept or reject; the seven named cases; row-level and file-level reasons; nothing published | A04; `actual/load_outcomes.csv` L01–L08; `actual/reject_reasons.csv` |
| C-11 | Lag 0–30 whole days as input; outside rejected; release first, then NDC | X01–X04; A29; `refdata.lookup` in `sql/20_functions.sql` |
| C-12 | `00002-3227-30` on 2026-06-01: lag 0 gives 0.495924 from May; lag 30 gives 0.636731 from April; day before and day of a change | F01, F02; F04, F05, F06; S03, S04; W02 |
| C-13 | Match returns raw string, decimal, unit, release identity; absent NDC names the release, no zero, no fallback; date before coverage | F01…; F14, F16, F18, F20, F22, F36; F09, F11, S01; control 2 |
| C-14 | Replay creates no duplicates | A20; `load_outcomes.csv` L12 |
| C-15 | Equal row counts with different content stay distinguishable | A24 |
| C-16 | Identical content under a new identity is a separate release, recorded as content-identical | A25; W03; `releases.csv` row WAC:2026-07 |
| C-17 | Different bytes under an existing identity held for review; both hashes in the audit; lookup still returns the published version | A21, A22; `load_outcomes.csv` L13 |
| C-18 | Publication forced to fail midway; second session sees only the prior release before, during and after; evidence identifying the separate session | A13-before, A13-during, A13-after, A14, A15, A16, A17; `campaign_N/second_session/` |
| C-19 | Runtime UPDATE and DELETE on published prices and releases refused, four attempts; no truncate-and-reload path | A30, A31; `campaign_N/permission_refusals.log`. INSERT was left open in the candidate (RW-1); now A32–A38 |
| C-20 | Two campaigns from an empty database; outcomes compared | A02 in both; `campaign_comparison.txt` |
| C-21 | Two separate controls, both caught; normal suite passes with the controls removed | `control_wrong_expectation/`, `control_planted_fallback/`; campaign 2 |
| C-22 | Private standalone ZIP with the listed contents; slice only in the private ZIP; parents by hash, omitted | `INVENTORY.csv`; `scripts/build_handoff.sh` (refuses a parent extract in the stage); `.gitignore` files |
| C-23 | Runtime documented so verification needs no original VM, repository, hosted database or live credentials | `RESTORE_WITHOUT_REPOSITORY.md`; `DEPENDENCIES.md` |

## 5. The 17 corrections (R-1 to R-17): what I can and cannot show

The order asks for each of the 17 corrections to be mapped to its evidence. **I could not do that by R-number.** The file that defines them, `QA_LEAD_REVIEW_PROTO_REFDATA_CONTRACT_DRAFT_2026-12-07.md`, was not on the VM. I searched Downloads, its archive and the home folder, and asked the Director for it twice during the work. The contract says it incorporates R-1 to R-17, so I implemented the contract in full and mapped every contract clause in section 4. I have not guessed which clause is which R-number. When the review file is supplied I will add the R-column to the section 4 table and re-issue the package under a new name.

## 6. Failures, slips and fixes

All of these happened while building, before the recorded run. The recorded run (campaign 1, controls, campaign 2) had no failure.

| # | What went wrong | How it was found | Fix |
|---|---|---|---|
| 1 | `local_cluster.sh init` exited with status 1 and no message | first use | The helper that finds the server binaries ended on a false test under `pipefail`. Rewritten with an explicit `if`. Affects only the optional helper |
| 2 | Replaying an already published file ended with a `psql` syntax error after the transaction had committed | first smoke test of `pipeline.sh load` | The function returns no stage id for a replay and `psql` leaves a NULL variable unset. The id is now returned as text. The audit row had been written correctly; only the report line failed |
| 3 | "No new release" could never be reported | same smoke test | "New" was first defined as "listed and not published". The listing includes March 2026, which this prototype never loads, so every check said "new". Redefined as "listed and later than the newest published calc period". This was a logic error of mine, not a test adjustment: no expectation existed yet |
| 4 | Two figures in assertion A27 were written as placeholders (96 and 97) | re-reading the script before the first campaign | Worked out by hand from the fixtures (103 rows where raw differs from normalized, 92 with a leading zero) before any run |
| 5 | The first full campaign passed 202 of 202 on its first run | — | Not a failure, but the reason the two controls matter: they show the suite can fail |

No expected result was changed after a run to make a check pass.

## 7. Untested or weak points

- **Server versions:** 17.12 only by the engineer. Client: `psql` 19.0 only. The QA Lead's 16.15 run was of the candidate, before RW-1.
- **System cluster with `sudo`:** `setup_admin.sh --sudo-postgres` not run.
- **Second machine:** none. Everything ran on the build VM, including the clean extraction.
- **Empty database between campaigns** is achieved by dropping the schema as the owner role (`reset_schema.sh`). That is a test-harness step, not a pipeline path; the runtime role cannot do it. The server and database were not re-created between campaigns 1 and 2. The clean-extraction run used a newly initialised server.
- **Mid-publication failure** is produced two ways: a forced error inside an open transaction after all rows are written, and a constraint failure partway through the rows of a deliberately defective staged release. A crash of the server process during publication was not tested.
- **Concurrency:** one publisher and one observer. Two competing publishers were not tested; an advisory lock per source is there and unproven.
- **A29** (lag refused by the database function itself) counts refusal messages for −1, 31 and NULL; it is a thin check.
- **Volume and performance:** 114 published rows. Not measured, and outside the contract.
- **Held releases:** a held file's bytes are not stored, only its hashes. There is no path to approve one.
- **Listing dates outside the label month** (OD-2 of #3) were not exercised. See `FINDINGS.md` section 4.
- **Live retrieval:** none. HTTP 403 and the listing are fixtures.

## 8. Boundaries kept

- No connection to DEV, QA, production, any hosted database or `cyph_proto_math_vectors`. The system PostgreSQL cluster on port 5432 was not connected to.
- No env file opened or loaded. No gcloud. No network request.
- No real AAC or WAC data. No pharmacy file, claim or patient data.
- `PROTO-MATH-VECTORS` and `PROTO-FUL-API` were not modified. The parents were read, not changed.
- No git command that changes anything. New files only under `LABS/PROTOTYPES/PROTO-REFDATA/`, `agent_docs/`, `RECOVERY.md`, `~/Downloads`, `~/.config/cyph-protos/` (two new files beside the math passfile, which was not touched) and `~/.cache/cyph-protos/refdata/` (the throwaway servers).
- The FUL slice, the evidence and the expected lookups are excluded from version control by ignore files.

## 9. Paths

| What | Path |
|---|---|
| Contract | `CONTRACT.md` |
| Schema and functions | `sql/10_schema.sql`, `sql/20_functions.sql`; bootstrap `sql/00_admin_setup.sql` |
| Loader and commands | `scripts/pipeline.sh`, `scripts/validate_release.py`, `scripts/listing_check.py` |
| Guard and its controls | `scripts/guard.sh`, `scripts/guard_selftest.sh`, `scripts/guard_identity_control.sh` |
| Campaign and controls | `scripts/run_all.sh`, `campaign.sh`, `second_session.sh`, `permission_refusals.sh`, `verify_rates.py`, `control_wrong_expectation.sh`, `control_planted_fallback.sh`, `compare_campaigns.sh`, `compare_with_candidate.sh` |
| Planted defect | `sql/control/planted_fallback_lookup.sql` |
| Fixtures and expected results | `fixtures/` |
| Evidence | `evidence/run_2026-12-07_rw1/` (this issue); `evidence/run_2026-12-07/` (candidate); `evidence/rw1_defect_reproduced_before_fix/`; `evidence/README.md` |
| QA records | `QA_RECORDS/QA_LEAD_VERDICT_PROTO_REFDATA_2026-12-07.md` |
| Findings, decisions, transfer | `FINDINGS.md`, `OPEN_DECISIONS.md`, `PHASE_4_5_TRANSFER.md` |
| Verification guide | `RESTORE_WITHOUT_REPOSITORY.md` |

## 10. Rework RW-1 — published data sealed against INSERT

**The defect (found by the QA Lead, QF-R1).** The candidate granted the runtime role INSERT on `refdata.release` and `refdata.price`. With two plain inserts the QA Lead changed what the lookup returns for past dates, with no audit event. I had tested UPDATE, DELETE and TRUNCATE and not INSERT. I reproduced it before changing anything: with the two probes added to the suite and the candidate's schema, both inserts were accepted and the campaign failed 22 checks (`evidence/rw1_defect_reproduced_before_fix/`).

**Mechanism chosen.**

| Part | What | Where |
|---|---|---|
| Privilege | The runtime role's INSERT on `release` and `price` is removed. It keeps SELECT only on both tables | `sql/10_schema.sql`, privileges |
| One writer | `refdata.publish_release` is now `SECURITY DEFINER`. **Owner: `cyph_prd_owner`** (not a superuser). **`search_path` fixed to `pg_catalog, pg_temp`**; every object the function touches is schema-qualified. EXECUTE is revoked from PUBLIC and granted to `cyph_prd_runtime` only. Its logic is unchanged | `sql/20_functions.sql` |
| Trigger `price_sealed` | Before every INSERT on `price`, for every role: the release row must have been created by the current transaction, otherwise refused. This is requirement (a) | `sql/10_schema.sql` |
| Trigger `release_complete` | Deferred to COMMIT, for every new `release` row and every role: the release must hold exactly `row_count` price rows, exactly one PUBLISHED audit event, and its stage must be marked PUBLISHED for it. A release record inserted on its own cannot commit. This also makes "every publication writes its audit event" a database rule | `sql/10_schema.sql` |
| Unchanged | The UPDATE, DELETE and TRUNCATE refusals and the owner-level append-only triggers | A30, A31 |

All other functions still run with the caller's rights.

**What changed in the schema:** one GRANT narrowed; two trigger functions and two triggers added; one function changed to SECURITY DEFINER with a fixed `search_path` and an explicit EXECUTE grant. No table, column or constraint changed. `refdata.lookup` is unchanged.

**Evidence, in each campaign** (`campaign_N/permission_refusals.log`, `campaign_N/assertions_detail.txt`, `campaign_N/actual/release_invariants.csv`):

| Check | Result |
|---|---|
| A32 | QA probe 1, verbatim, as `cyph_prd_runtime`: refused, `42501 permission denied for table price` |
| A33 | QA probe 2, verbatim, as `cyph_prd_runtime`: refused, `42501 permission denied for table release` |
| A34 | A hash over every column of every `release` and `price` row, and the two lookups the probes had changed, are the same before the probes, after them, and after the owner attempts. The lookups: `00002-4415-30` on 2026-06-01 stays "no reference" in FUL:2026-05; `00002-3227-30` on 2026-06-15 stays a match, 0.495924 from FUL:2026-05 |
| A35 | The same two inserts as the **owner** role are refused by the triggers: "price is sealed" and "release … is incomplete at commit" |
| A36 | The runtime role holds none of INSERT, UPDATE, DELETE, TRUNCATE on `release` or `price` |
| A37 | `publish_release` is SECURITY DEFINER, owned by `cyph_prd_owner`, `search_path=pg_catalog, pg_temp`, not executable by PUBLIC, executable by the runtime role |
| A38 and `release_invariants.csv` (9 rows) | Every release holds exactly `row_count` price rows and has exactly one PUBLISHED audit event; 114 price rows equal the sum of `row_count`; no PUBLISHED event without a release |

**Requirement (e).** No existing expected value was changed. `fixtures/expected/assertions.csv` gained 7 rows (A32–A38) and `release_invariants.csv` is new (9 rows): 202 + 16 = 218. In both campaigns the 7 other outcome files are byte-identical to the candidate's, lookups included (`verify_offline.sh` step 5b). The candidate's 202 expectations still pass against the candidate's evidence.

**Slip while doing this.** I first wrote `release_invariants.csv` with wrong row counts for the six synthetic releases (5 each). I corrected it from `fixtures/expected/releases.csv` before any run of the new checks. No expectation was changed after a run.

**Limits of the sealing, stated plainly.**

- It binds the runtime role. **The owner role and any superuser can still drop or disable a trigger, or replace `publish_release`.** That is true of any design that keeps the rule inside the database.
- The owner role could still create a release by hand in one transaction if it also wrote matching price rows, a PUBLISHED audit event and the stage update, that is, by repeating what `publish_release` does.
- `price_sealed` compares the release row's `xmin` with the top-level transaction id. **A publication run inside a savepoint or a PL/pgSQL EXCEPTION block is refused.** That fails closed. The pipeline does neither. The comparison is on 32-bit transaction ids; a collision would need about four billion transactions between the two events.
- **Staging is still trusted (QF-R4, not fixed here).** The runtime role stages and publishes, so it can stage invented rows and publish them through the function; the result is audited and internally consistent, not verified. It can also insert audit and update-check rows directly. A forged PUBLISHED audit event for an existing release would be shown by the invariant check (A38), not prevented. A forged one for a release id not yet used would make that later publication fail at commit; nothing published would change.
- Tested on PostgreSQL 17.12 only. `pg_current_xact_id()` and the `xid8` to `xid` cast need PostgreSQL 13 or newer. I did not run it on 16.

## 11. Rework RW-2 — the QA Lead's independent checks

Summarised from `QA_RECORDS/QA_LEAD_VERDICT_PROTO_REFDATA_2026-12-07.md` (SHA-256 `10fc31c487d62ee2e696ed2977008db61ec83799dcc94c8021a5064e0109fe5d`). **These are the QA Lead's results on the candidate ZIP, not mine. I did not repeat them.**

| Verdict item | The QA Lead's result |
|---|---|
| 3. Slice rebuild, recorded separately from the offline replay | The offline replay needs only the ZIP. Rebuilding the slice needs the three parent extracts of the private #3 handoff. The QA Lead holds that handoff, supplied them, and the slice was reproduced byte for byte |
| 4. Fresh database of the QA Lead's own | New throwaway server made with the package's scripts: PostgreSQL 16.15, `psql` 16.15, Python 3.13, local socket. `RUN_ALL: ALL OK`, exit 0. All eight outcome files of campaign 1 byte-identical to the shipped ones. The package was unchanged by the run |
| 7. Independent lookup reference | The QA Lead's own lookup, written from the slice files and the publication dates, compared with the database function for all 33 slice NDCs, every day from 20 April to 10 August 2026, lags 0, 1, 29 and 30: 14,916 lookups, 0 mismatches, including raw rate string and exact decimal |
| 8. Mutation testing of the lookup | Eight defects planted one at a time (strict boundary, lag ignored, lag reversed, earliest release chosen, publication date in place of effective date, synthetic marker dropped, lag limit raised to 31, ten-digit identifier padded). All eight caught by the package's lookup suite |
| 9. Slice content, with the QA Lead's own script | 33 NDCs, 29 rows per month. Reference NDC in all three months. Two NDCs leave between April and May and three between May and June; two first appear in May and two in June; 21 have three different rates; three have an equal value with a different published string between May and June; three exact five-decimal midpoints per month; all six unit types in every month |

The QA Lead's runtime (PostgreSQL 16.15, `psql` 16.15, Python 3.13.18, socket mode, no `ss` installed) is recorded in `DEPENDENCIES.md` and `RESTORE_WITHOUT_REPOSITORY.md`. It applies to the candidate; RW-1 has not been run on it.

Findings QF-R1 to QF-R4 are in `FINDINGS.md` section 6 and `PHASE_4_5_TRANSFER.md` section 4.

Section 5 still stands: the R-1 to R-17 mapping by number is not done, because the contract-draft review file has not been supplied. The verdict refers to R-1 to R-17 and does not list them.

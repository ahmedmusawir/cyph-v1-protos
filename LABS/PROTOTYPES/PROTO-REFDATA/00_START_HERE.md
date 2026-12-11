# PROTO-REFDATA — final handoff v1.0 (PRIVATE)

**Start here.** This is the re-issue after the QA Lead's verdict of 2026-12-07 on the candidate: **ACCEPTED WITH REWORK. NOT CLOSED.** It carries rework RW-1 (published data sealed against INSERT) and RW-2 (records). **The rework has not been verified by the QA Lead. Closure is the QA Lead's and is not claimed here.** Nothing here is a Gate Q certificate or a product-readiness claim.

The verdict is in `QA_RECORDS/QA_LEAD_VERDICT_PROTO_REFDATA_2026-12-07.md`. What changed since the candidate is in `ENGINEERING_REPORT.md` section 10.

- **Private:** this ZIP holds a slice of CMS FUL data (`fixtures/ful_slice/`) and copies of its rows in `evidence/` and `fixtures/expected/lookups.csv`. Under contract v1.0 it stays out of the public repository. Do not unpack it into a public repository or attach it anywhere public.
- **Synthetic:** every AAC and WAC file here is invented. No real AAC or WAC data was used. AAC remains on hold.
- **Not in this ZIP:** the parent FUL extracts. They are referenced by SHA-256 in `SLICE_RULE.md`.

Built 2026-12-07 by Claudy (Engineering Executor) under the Director's order and contract v1.0 (`CONTRACT.md`), with decision D-R1. Candidate ZIP reviewed by the QA Lead: SHA-256 `148cedae4b522fd5431924edcc78fa341b623dc9e297270230e5704dc6f0fa50`.

## What this is

A small local pipeline that validates whole price releases, publishes them, keeps history, and returns the reference price in force on a date, with its source. It runs against a dedicated throwaway PostgreSQL database. It needs no repository checkout, original VM, hosted database or live credential.

## Read in this order

1. `FINDINGS.md` — what was shown, what was observed, limits.
2. `ENGINEERING_REPORT.md` — what ran, database identity, versions, requirement-to-evidence map, failures and fixes, gaps.
3. `OPEN_DECISIONS.md` — what is not decided.
4. `PHASE_4_5_TRANSFER.md` — what the receiving phases get and must not assume.
5. `RESTORE_WITHOUT_REPOSITORY.md` — runtime, commands and expected results for a clean verification.
6. `SLICE_RULE.md` — the FUL slice rule, parent hashes and fixture hashes.

Reference: `CONTRACT.md`, `sql/` (schema and functions), `scripts/` (loader, guard, campaigns, controls), `fixtures/` (inputs and expected results), `evidence/` (see `evidence/README.md`; the current run is `evidence/run_2026-12-07_rw1/`), `DEPENDENCIES.md`, `QA_RECORDS/`.

## Result

| Check | Result |
|---|---|
| Campaign 1 from an empty database | 218 of 218 expected results (the candidate's 202, unchanged, plus 16 added for RW-1) |
| Campaign 2 from an empty database | 218 of 218 expected results |
| Campaigns compared | 9 outcome files identical |
| Candidate outcomes | the 7 outcome files other than assertions are byte-identical to the candidate's; the candidate's 34 assertion rows are unchanged, 7 appended |
| RW-1: the QA Lead's two INSERT probes as the runtime role | both refused (permission denied); published rows and both affected lookups unchanged |
| RW-1: release invariant | all 9 releases hold exactly `row_count` price rows and one PUBLISHED audit event |
| Control: deliberately wrong expectation | caught (exactly case F02) |
| Control: planted fallback to an older release | caught (exactly F14, F16, F18, S06); real function restored; suite passes again |
| Guard identity control | successful login to another local database, then refusal |
| Second-session publication failure | only the prior releases visible before, during and after |
| Runtime UPDATE and DELETE on published prices and releases | all four refused |

## Verify this copy

Without a database:

```
sha256sum -c SHA256SUMS.txt
bash scripts/verify_offline.sh
```

Expected last line: `VERIFY_OFFLINE: ALL OK`.

Against a fresh local database: follow `RESTORE_WITHOUT_REPOSITORY.md`, then

```
bash scripts/run_all.sh /some/new/evidence/dir
```

Expected last line: `RUN_ALL: ALL OK`.

## Known gaps, stated up front

- **Friday's contract review file was not available to the engineer.** `QA_LEAD_REVIEW_PROTO_REFDATA_CONTRACT_DRAFT_2026-12-07.md` was not on the VM. The work follows contract v1.0, which says it incorporates R-1 to R-17. The engineering report maps every contract clause to evidence, but it cannot label the clauses R-1 to R-17. See `ENGINEERING_REPORT.md` section 5.
- **The engineer tested one PostgreSQL server version:** 17.12, with the 19.0 `psql` client. The QA Lead ran the candidate on 16.15. **The RW-1 change has run on 17.12 only.**
- **RW-1 limits:** the sealing stops the runtime role. It does not stop the owner role or a superuser, who can drop a trigger. The runtime role can still write staging, audit and update-check rows (QF-R4). See `ENGINEERING_REPORT.md` section 10.
- **The database server was a private throwaway server owned by the engineer's OS user,** not the system cluster. The `sudo` path for a system cluster is written and was not run.
- **The #3 handoff ZIP itself was no longer on the VM.** The parent extracts were taken from the PROTO-FUL-API working tree; their SHA-256 values equal those in the #3 handoff's `HISTORY_COVERAGE.csv`.
- Still open and outside this proof: Alabama implementation timing, billed-unit mapping, FUL rounding policy, real AAC and WAC, the 231 MB CMS file.

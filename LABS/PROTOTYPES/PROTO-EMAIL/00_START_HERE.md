# PROTO-EMAIL (#6) — final handoff v1.0

**Start here.** This is the re-issue after the QA Lead's verdict of 2026-12-08 on the candidate: **ACCEPTED WITH REWORK. NOT CLOSED.** It carries rework RW-1 (the suite now tests a status query that gets no usable answer) and RW-2 (records). **The rework has not been verified by the QA Lead. Closure is the QA Lead's and is not claimed here.** Nothing here is a Gate Q certificate or a product-readiness claim.

The verdict is in `QA_RECORDS/QA_LEAD_VERDICT_PROTO_EMAIL_2026-12-08.md`. What changed since the candidate is in `ENGINEERING_REPORT.md` sections 10 and 11. Candidate ZIP reviewed by the QA Lead: SHA-256 `ef704a215c03ecfb20e8c30437d94dd5f9125128a9309615ac71036ef4000d8b`.

- **Simulated:** the mail provider is a local simulator. No email was sent to anyone. Nothing here proves anything about a real provider.
- **Synthetic:** two invented pharmacies, invented recipients on reserved test domains, a four-line placeholder "report". No pharmacy, patient, claim or PBM data.
- **Local:** one dedicated throwaway PostgreSQL database. No hosted database, no network, no env file, no provider key.

Built 2026-12-08 by Claudy (Engineering Executor) under the Director's order, contract v1.0 (`CONTRACT.md`) and decision D-E1. The QA Lead's scope review of 2026-12-08 is in `QA_RECORDS/`, unchanged.

## What this is

A local report-email workflow: a send ledger in PostgreSQL, a sender, and a simulated provider. It shows that one report version goes to one recipient once: across repeated requests, lost answers, a killed worker, two workers at once, and a provider that has forgotten the idempotency key.

## Read in this order

1. `FINDINGS.md` — what was shown, the simulator's counts, what is not proven, limits, and (section 6) the QA Lead's verdict, her checks and her findings QF-E1 to QF-E5.
2. `ENGINEERING_REPORT.md` — what was built, database identity, the E-1 to E-22 map, the figures, controls, failed checks and corrections, gaps; sections 10 and 11 are the rework.
3. `SIMULATOR_ASSUMPTIONS.md` — the simulator's rules, each marked as an assumption, with sources.
4. `OPEN_DECISIONS.md` — what is not decided.
5. `PHASE_6_TRANSFER.md` — what the next phase gets and must not assume.
6. `RESTORE_WITHOUT_REPOSITORY.md` — runtime, commands and expected results for a clean verification.

Reference: `CONTRACT.md`, `sql/`, `scripts/`, `control/` and `sql/control/` (the two planted defects), `fixtures/` (inputs and the 327 expected results), `evidence/` (see `evidence/README.md`; the current run is `evidence/run_2026-12-08_rw1/`), `DEPENDENCIES.md`, `QA_RECORDS/`.

## Result of the engineer's run

| Check | Result |
|---|---|
| Guard self-test and identity control | pass |
| Campaign 1 from an empty database | 327 of 327 expected results (the candidate's 279, unchanged, plus 48 added for RW-1) |
| Campaign 2 from an empty database | 327 of 327 expected results |
| Campaigns compared | 19 outcome files identical |
| Candidate outcomes | the candidate's 12 checked outcome files are unchanged in this run (`histories.csv` extended by 7 rows) |
| RW-1: a status query with no answer or an unreadable answer, 7 cases | the send stays unresolved; 0 send calls by the query or the automatic pass, at once and after the retry delay; provider counts for the pair unchanged; then a clean query resolves each to exactly one message |
| Two workers, one pair | 200 trials per campaign: exactly one provider call in every trial |
| Both timeout kinds | unresolved, not resent; each resolved to exactly one provider message, by same-key retry and by status query |
| Worker killed after the provider call | unresolved after restart, not resent, one provider message |
| Retry after the simulator forgot the key | no second message |
| Forbidden state moves | 45 of 45 refused by the database, state unchanged |
| Direct writes by the runtime role | 32 of 32 refused on 8 tables; ledger hash and provider counts unchanged |
| Control 1: wrong expectation | caught |
| Control 2: duplicate checking removed | caught on 9 named cases, by provider counts |
| Control 3: timeout treated as failure and resent | caught on 6 named cases, by provider counts |
| Control 4 (RW-1): the QA Lead's planted line, a failed status query read as "never received" | caught on 7 named cases, by provider counts |
| Simulator counters at the end of a campaign | 263 send calls received, 7 dropped before receipt, 34 status queries (16 without a usable answer), 249 messages held |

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

Expected last line: `RUN_ALL: ALL OK`. About twelve minutes.

## Known gaps, stated up front

- **Two runtimes for the candidate, one for the rework.** The QA Lead ran the candidate on PostgreSQL 16.15, `psql` 16.15, Python 3.13.18. The RW-1 additions have run only on the engineer's PostgreSQL 17.12, `psql` 19.0, Python 3.12.3.
- **The QA Lead's findings QF-E1 to QF-E4 are recorded, not fixed:** a wrong clock defeats the key-expiry guard; reconciliation is not single-flight; the claim lease must outlast the longest provider call; a forged delivery report is applied. The verdict asked for them to be carried to Phase 6 and for the sender to stay as it is.
- **The simulator's rules are assumptions.** Four are simulator-only, with no documentation behind them (A-4, A-5, A-6, A-11). One of those carries half of the reconciliation paths: looking a message up by our own reference (A-5). See `SIMULATOR_ASSUMPTIONS.md`.
- **The documentation sources were recalled from memory, not opened.** Network access was not allowed.
- **The database does not check that the worker tells the truth** about the provider's answer. The owner role can bypass the ledger's rules by dropping a trigger. See `FINDINGS.md` section 5.
- **Five checks failed during the candidate build, and three more things went wrong during the rework** (suite and packaging code, and wrong predictions by the engineer). They are recorded with their corrections in `ENGINEERING_REPORT.md` sections 7 and 10. The candidate's 279 expected results were never changed; six of the 48 new values were corrected, as described there.
- **`CONTRACT.md` was typed from pasted text,** not copied from a file.
- Everything in the contract's open list stays open: real provider idempotency and delivery-event authenticity, sender domain, Reply-To in real clients, attachment size, the PDF, attachment versus link, patient data through the provider, resend authority, unresolved alert timing, preview and confirmation, bounce feedback, the production sending domain.

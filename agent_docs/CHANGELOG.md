# Agent Changelog — cyph-v1-protos

Separate from the root `CHANGELOG.md`, which is the imported OwedBook product changelog and is not to be touched (Tony, 2026-12-02: "keep a separate changelog for now"). Entries follow the Changelog Protocol in `CLAUDE.md`. `[CC]` = Claude Code, `[TS]` = Tony.

## 2026-12-02 04:10 UTC — [CC] Claude Code

- **Created:** `agent_docs/CHANGELOG.md` — separate changelog for agent doc changes.
- **Created:** `RECOVERY.md`, `agent_docs/SESSIONS/session_2026-12-02.md`, `agent_docs/RESPONSES/` — session and recovery layout required by `CLAUDE.md` v3.1.
- **Updated:** `LABS/PROTOTYPES/PROTO-MATH-VECTORS/` `README.md`, `FINDINGS.md` (section 9), `ENGINEERING_REPORT.md` (section 8), `fixtures/README.md`, `evidence/README.md`, `CONTRACT.md` (Appendix E.8) — QA rework RW-1 and RW-2.
- **Reason:** Tony added `CLAUDE.md` to the repo on 2026-12-02; rework ordered by the QA Lead's verdict of 2026-12-01.

## 2026-12-07 04:04 UTC — [CC] Claude Code

- **Created:** `LABS/PROTOTYPES/PROTO-FUL-API/` documents (FINDINGS, ENGINEERING_REPORT, EVIDENCE, API_CONTRACT_OBSERVED, FIELD_MAP, DATE_SELECTION_EXAMPLES, RIGHTS_AND_PACKAGING, OPEN_DECISIONS, DEPENDENCIES, 00_START_HERE, PHASE_4_5_TRANSFER, RESTORE_WITHOUT_REPOSITORY) — FUL discovery outputs.
- **Created:** `LABS/PROTOTYPES/PROTO-AAC-HISTORY/HOLD.md` — marks the staged AAC README as held documentation.
- **Updated:** `RECOVERY.md` — state after PROTO-FUL-API.
- **Reason:** Director's FUL-only execution order of 2026-12-07 (execution pack v1.0).

## 2026-12-07 07:19 UTC — [CC] Claude Code

- **Updated:** `LABS/PROTOTYPES/PROTO-FUL-API/` documents (00_START_HERE, FINDINGS, FIELD_MAP, PHASE_4_5_TRANSFER, RIGHTS_AND_PACKAGING, OPEN_DECISIONS, ENGINEERING_REPORT, EVIDENCE, DEPENDENCIES, RESTORE_WITHOUT_REPOSITORY, QA_RECORDS/README) — RW-3 edits, QF-1 to QF-3, OD-8 decision, review-candidate label removed.
- **Added:** QA Lead verdict, QA Lead replay review and QA Executor replay record under `QA_RECORDS/`; `scripts/qa_figures_recount.py`; `evidence/raw/.gitignore`.
- **Updated:** `RECOVERY.md` — state after the final handoff.
- **Reason:** Director's finalize order of 2026-12-07 following the QA Lead's verdict (DISCOVERY ACCEPTED WITH REWORK).

## 2026-12-07 09:45 UTC — [CC] Claude Code

- **Created:** `LABS/PROTOTYPES/PROTO-REFDATA/` documents (CONTRACT, 00_START_HERE, ENGINEERING_REPORT, FINDINGS, OPEN_DECISIONS, PHASE_4_5_TRANSFER, RESTORE_WITHOUT_REPOSITORY, SLICE_RULE, DEPENDENCIES, fixtures/README, QA_RECORDS/README) — PROTO-REFDATA candidate.
- **Updated:** `RECOVERY.md` — state after the PROTO-REFDATA candidate.
- **Reason:** Director's order for #4 of 2026-12-07 (contract v1.0, D-R1).

## 2026-12-07 11:40 UTC — [CC] Claude Code

- **Updated:** `LABS/PROTOTYPES/PROTO-REFDATA/` docs (`00_START_HERE.md`, `ENGINEERING_REPORT.md`, `FINDINGS.md`, `PHASE_4_5_TRANSFER.md`, `OPEN_DECISIONS.md`, `DEPENDENCIES.md`, `RESTORE_WITHOUT_REPOSITORY.md`, `SLICE_RULE.md`, `fixtures/README.md`, `QA_RECORDS/README.md`, new `evidence/README.md`) — RW-1 sealing mechanism and limits, QA Lead's runtime and independent checks, QF-R1 to QF-R4, RD-13 to RD-15.
- **Updated:** `RECOVERY.md` — state after the PROTO-REFDATA re-issue.
- **Reason:** QA Lead's verdict ACCEPTED WITH REWORK (RW-1, RW-2) of 2026-12-07.

## 2026-12-08 06:20 UTC — [CC] Claude Code

- **Created:** `LABS/PROTOTYPES/PROTO-EMAIL/` documents (CONTRACT, 00_START_HERE, ENGINEERING_REPORT, FINDINGS, SIMULATOR_ASSUMPTIONS, OPEN_DECISIONS, PHASE_6_TRANSFER, RESTORE_WITHOUT_REPOSITORY, DEPENDENCIES, fixtures/README, evidence/README, QA_RECORDS/README) — PROTO-EMAIL candidate.
- **Updated:** `RECOVERY.md` — state after the PROTO-EMAIL candidate.
- **Reason:** Director's order for #6 of 2026-12-08 (contract v1.0, D-E1, QA Lead review E-1…E-22).

## 2026-12-08 08:16 UTC — [CC] Claude Code

- **Updated:** `LABS/PROTOTYPES/PROTO-EMAIL/` docs (`00_START_HERE.md`, `ENGINEERING_REPORT.md` sections 10–11, `FINDINGS.md` section 6, `PHASE_6_TRANSFER.md` section 5, `OPEN_DECISIONS.md` OE-19…OE-21, `DEPENDENCIES.md`, `RESTORE_WITHOUT_REPOSITORY.md`, `SIMULATOR_ASSUMPTIONS.md` A-12, `fixtures/README.md`, `evidence/README.md`, `QA_RECORDS/README.md`) — RW-1 status-query cases and control 4, QA Lead's runtime, checks and findings QF-E1…QF-E5.
- **Updated:** `RECOVERY.md` — state after the PROTO-EMAIL re-issue.
- **Reason:** QA Lead's verdict ACCEPTED WITH REWORK (RW-1, RW-2) of 2026-12-08.

## 2026-12-09 02:16 UTC — [CC] Claude Code

- **Added:** `LABS/PROTOTYPES/PROTO-PDF/` — PROTO-PDF (#5) candidate v1.0: generator, settings, fixtures, expected results, suite, controls, samples, evidence, documents.
- **Updated:** `RECOVERY.md` — state after the PROTO-PDF candidate delivery.
- **Reason:** QA Lead's build order of 2026-12-09, issued on the Director's instruction.

## 2026-12-10 04:30 UTC — [CC] Claude Code

- **Added:** `LABS/PROTOTYPES/PROTO-LIBERTY/` — prototype #7 candidate v1.0 (docs, importer, simulated feed, schema, fixtures, expected results, evidence, live scripts).
- **Updated:** `RECOVERY.md`, `agent_docs/SESSIONS/session_2026-12-09.md` — state after the #7 candidate.
- **Reason:** QA Lead's build order of 2026-12-09 with Addenda 01 and 02; Director's approval of D-L1, Q7 and D-L2.

## 2026-12-10 06:50 UTC — [CC] Claude Code

- **Updated:** `LABS/PROTOTYPES/PROTO-LIBERTY/` docs (`00_START_HERE`, `ENGINEERING_REPORT`, `FINDINGS`, `FEED_ASSUMPTIONS`, `OPEN_DECISIONS`, `PHASE_5_TRANSFER`, `RESTORE_WITHOUT_REPOSITORY`) and added `CHANGES_SINCE_CANDIDATE.md` — rework RW-1 to RW-3.
- **Updated:** `RECOVERY.md`, session log — FINAL v1.0 delivered.
- **Reason:** QA Lead verdict of 2026-12-10 on the #7 candidate (Part A accepted with rework).

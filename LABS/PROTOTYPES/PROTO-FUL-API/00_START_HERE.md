# PROTO-FUL-API — final handoff v1.0 (PRIVATE)

**Start here.** This is the final handoff of the FUL discovery, re-issued after the QA Lead's review. It replaces the review candidate of 2026-12-07 (ZIP SHA-256 `4159f1ab…b879c`).

- **QA status:** the QA Lead's verdict of 2026-12-07 is **DISCOVERY ACCEPTED WITH REWORK**. The rework (RW-1, RW-2, RW-3) is recorded in this package. **Closure is the QA Lead's and is not claimed here.** She checks this issue and then closes. Nothing in this package is a Gate Q certificate or a product-readiness claim.
- **Private:** this ZIP holds five raw CMS extracts in `evidence/raw/`. The Director decided on 2026-12-07 (OD-8) that they are included here and kept out of the public repository. Do not unpack this ZIP into a public repository or attach it anywhere public.
- **AAC:** on hold. Nothing AAC is in this package.

Built 2026-12-07 by Claudy (Engineering Executor) under the Director's FUL-only order and finalize order. No new source request was made for this issue; the evidence is what the review candidate held.

## What this is

A self-contained record of the discovery "can the official FUL history for the validation interval be retrieved, and what is needed to use it?". It needs no prototype repository, original VM, database, credential or product service to read or to run its offline checks.

## Read in this order

1. `FINDINGS.md` — the answer, the route statuses and the QA Lead's ruling, coverage, caveats, QA findings QF-1 to QF-3.
2. `QA_RECORDS/QA_LEAD_VERDICT_PROTO_FUL_API_2026-12-07.md` — the QA Lead's verdict.
3. `QA_RECORDS/QA_LEAD_REPLAY_REVIEW_PROTO_FUL_API_2026-12-07.md` — her review of the independent replay.
4. `PHASE_4_5_TRANSFER.md` — what the receiving phases get and must not assume. **Section 6 carries QF-1, a correction to an earlier math-prototype finding.**
5. `OPEN_DECISIONS.md` — what is not decided, and who owns it.
6. `ENGINEERING_REPORT.md` — what ran, budget, slips, untested claims, and what changed after the review (section 9).
7. `EVIDENCE.md` — numbered claims tied to the request ledger and the QA records.
8. `RESTORE_WITHOUT_REPOSITORY.md` — how to verify and run this copy.

Reference: `README.md` (the v1.0 contract), `API_CONTRACT_OBSERVED.md`, `FIELD_MAP.md`, `DATE_SELECTION_EXAMPLES.md`, `HISTORY_COVERAGE.csv`, `SOURCE_REGISTER.csv`, `RIGHTS_AND_PACKAGING.md`, `DEPENDENCIES.md`, `QA_RECORDS/README.md`.

## Result

- **API route:** SUPPORTED for retrieval (QA Lead's ruling). 4 of 4 required publications and the predecessor retrieved complete; reproduced byte for byte by the QA Executor's independent replay.
- **Official-file route:** BLOCKED within this campaign, by budget (single 231 MB file against a 60 MiB budget; no per-month files listed). Its content is unknown.
- **Use in the math:** not established.
- **Offline:** 61 of 61 synthetic checks pass; negative control caught; evidence report 33 of 33. Also passed on the QA Lead's machine with Python 3.13.

## Still open

| Decision | ID | Owner |
|---|---|---|
| Alabama FUL implementation timing | OD-1 | Director / Frank |
| Mapping of a claim's billed unit to the six MDR unit types | OD-3 | Architect / Frank (proposed) |
| FUL rounding policy (see QF-1) | OD-9 | Architect (proposed) |

The per-unit basis of the published rate is INFERRED and corroborated by the QA Lead; the label has not been raised. The full list is in `OPEN_DECISIONS.md`.

## QA findings in one line each

- **QF-1:** FUL rates have six decimals and 352 to 479 NDCs per month sit on an exact five-decimal midpoint. This corrects carried-forward finding A1 of PROTO-MATH-VECTORS. Open under OD-9.
- **QF-2:** July and August 2026 have the same row count and different content. Closed by the QA Lead as coincidence.
- **QF-3:** the listing host `www.medicaid.gov` refused the QA Executor's client with HTTP 403. A loader must not read a refusal as "no new publication".

## Verify this copy

```
sha256sum -c SHA256SUMS.txt
bash scripts/run_offline.sh
```

Both run without network. Expected last line: `RUN_OFFLINE: ALL OK`. `INVENTORY.csv` lists every file with size and SHA-256.

## Honest limits

- The rows were served on 2026-12-07. It cannot be shown that they equal what was published in April to July 2026.
- History before 2026 was not queried.
- The site-terms search found nothing and was limited to four hosts, one of which refused the client (`RIGHTS_AND_PACKAGING.md` section 1a).
- Live replay needs internet and depends on CMS keeping the endpoints and data as they were. The engineer's `scripts/live_campaign.sh` has not been run end to end; the independent replay used the QA Executor's own fetch.
- The engineer ran the offline checks on one VM, from a clean extraction outside the repository.

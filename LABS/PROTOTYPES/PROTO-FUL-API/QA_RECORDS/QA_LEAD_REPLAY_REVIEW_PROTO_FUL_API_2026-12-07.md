# QA Lead review of the independent replay — PROTO-FUL-API

**Date:** 7 December 2026, Asia/Dhaka
**Reviewer:** Friday (QA Lead)
**Reviewed:** `PROTO_FUL_API_QA_REPLAY_2026-12-07.zip` from the QA Executor (3 files; both listed files match `SHA256SUMS.txt`)
**Follows:** `QA_LEAD_VERDICT_PROTO_FUL_API_2026-12-07.md`. This is not a Gate Q certificate.

## RW-1 — independent live replay: MET

The QA Executor re-fetched the five monthly exports with his own fetch, about two hours after the Engineer's campaign, from a clean directory.

| Calc month | Rows | Compared with the Engineer's SHA-256 |
|---|---|---|
| 2026-03 | 19,687 | MATCH |
| 2026-04 | 19,728 | MATCH |
| 2026-05 | 19,385 | MATCH |
| 2026-06 | 18,942 | MATCH |
| 2026-07 | 19,196 | MATCH |

All five are byte-identical. The API route is reproducible by a second party. This also covers the live replay the Engineer recorded as never run end to end.

## QF-2 — July and August share a row count: CLOSED, coincidence

August 2026 has 19,196 rows, the same count as July. 18,406 NDCs are in both months, 790 are only in July and 790 only in August, and 18,369 of the shared NDCs carry a different FUL. August is not a copy of July. Lesson for a loader: an equal row count says nothing about equal content.

## RW-2 — site terms: NOT FOUND within the allowed hosts

The QA Executor found no terms page on the four hosts my prompt allowed. The data portal's footer points to a CMS policy page on `www.cms.gov`, which my allowlist excluded. That limit was mine, not his.

My own read on 7 December 2026, as leads and not as package evidence:

- CMS's "Data Available to Everyone" page describes its public data products as freely available on its open data websites and names data.medicaid.gov among them.
- CMS's page on data disclosures says public use files need no data use agreement, are not tracked by CMS, and can be accessed freely on data.cms.gov and data.medicaid.gov.
- The CMS web-policies page did not load for me.

What this gives the Director for OD-8: a catalog label of US government works, public access level, and CMS's own statements of free access with no data use agreement. Still not found: a sentence granting redistribution in those words, and anything on whether the descriptor columns carry third-party rights from the commercial compendium the methodology guide names. I am not a lawyer and give no legal view.

**My recommendation on OD-8:** keep the five raw extracts in the private final handoff; do not commit them to the public repository. Hashes, row counts and one GET per month are enough to re-create them.

## QF-3 — new: the listing page host refused an automated client

`www.medicaid.gov` answered the QA Executor with HTTP 403 three times. The Engineer received HTTP 200 from the same host earlier the same day. The publication dates exist only in the listing table on that host. A Phase 4 loader that depends on it must expect refusals and must not treat a refusal as "no new publication". Record in `FINDINGS.md` and `PHASE_4_5_TRANSFER.md`.

## What remains before closure

1. The Director's OD-8 decision.
2. RW-3, the Engineer's document edits, now including this replay record, QF-2 closed, QF-3, and the OD-8 decision.
3. The re-issued final handoff, which I check and then close.

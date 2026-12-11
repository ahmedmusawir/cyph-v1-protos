# QA Lead verdict — PROTO-REFDATA

**Date:** 7 December 2026, Asia/Dhaka
**Reviewer:** Friday (QA Lead)
**Reviewed:** `PROTO_REFDATA_HANDOFF_CANDIDATE_PRIVATE_v1_0.zip`, SHA-256 `148cedae4b522fd5431924edcc78fa341b623dc9e297270230e5704dc6f0fa50`, against CONTRACT.md v1.0 and my review items R-1 to R-17
**This is a prototype verdict. It is not a Gate Q certificate and certifies no product.**

## Verdict

**ACCEPTED WITH REWORK. NOT CLOSED.**

Every behavior the contract lists is demonstrated, and I reproduced all of it independently. One defect stops closure: **the runtime role can change what published data returns, by INSERT.** The contract tested UPDATE and DELETE, and those are refused. INSERT was left open. One rework item (RW-1) and a set of record edits (RW-2) remain.

## What I verified myself

1. **ZIP and manifest.** The ZIP's SHA-256 matches the sidecar. 143 of 143 entries in `SHA256SUMS.txt` verify. `INVENTORY.csv` lists 142 files and all exist.
2. **Offline replay from a clean extraction**, emptied environment, no database, no network: `VERIFY_OFFLINE: ALL OK`. Both shipped campaigns grade 202 of 202 against the expected results and are identical to each other; the wrong-expectation control is caught.
3. **Slice rebuild, recorded separately from the offline replay.** The offline replay needs nothing but the ZIP. Rebuilding the slice needs the three parent extracts from the private #3 handoff. I hold that handoff, supplied them, and the slice was reproduced byte for byte.
4. **Fresh database of my own.** A new throwaway server created with the package's own scripts: PostgreSQL 16.15, `psql` 16.15, Python 3.13, local socket. The Engineer tested 17.12, `psql` 19.0 and Python 3.12. `RUN_ALL: ALL OK`, exit 0. All eight outcome files of my campaign 1 are byte-identical to the shipped ones. The package was unchanged by the run.
5. **Guard.** The identity control logged in successfully to database `postgres` as the runtime role and was then refused with exit 3 and "unexpected server identity". The endpoint is configurable and local only; no server version is hard-coded; the math database is refused by name.
6. **Both controls.** Wrong expectation: caught, exactly one failure (F02). Planted fallback to an older release: caught on exactly F14, F16, F18 and S06; the real function restored with the same definition hash; suite passes again.
7. **Independent lookup reference.** I wrote my own lookup from the slice files and the publication dates and compared it with the database function for all 33 slice NDCs, every day from 20 April to 10 August 2026, and lags 0, 1, 29 and 30: **14,916 lookups, 0 mismatches**, including the raw rate string and the exact decimal.
8. **Mutation testing of the lookup.** I planted eight defects one at a time: strict boundary, lag ignored, lag reversed, earliest release chosen, publication date used in place of effective date, synthetic marker dropped, lag limit raised to 31, ten-digit identifier padded. **All eight were caught** by the package's lookup suite.
9. **Slice content, checked with my own script.** 33 NDCs, 29 rows per month. The reference NDC is in all three months. Two NDCs leave between April and May and three between May and June; two first appear in May and two in June; 21 have three different rates; three have an equal value with a different published string between May and June; three exact five-decimal midpoints per month; all six unit types in every month.

## Contract results

| Item | Result |
|---|---|
| June 1 lookups for NDC 00002-3227-30 | **Met.** Lag 0 returns 0.495924 from FUL:2026-05 (published 2026-05-31, effective 2026-06-01). Lag 30 returns 0.636731 from FUL:2026-04 (published 2026-04-28, effective 2026-05-01) |
| Two distinct missing outcomes | **Met.** "no reference in the release in force", naming the release, and "no release in force". Never zero, never an older release |
| Exact rate preservation | **Met.** Every loaded row verified in raw string and exact decimal for all nine releases; rate strings with 3 to 6 decimals stored as published |
| NDC form | **Met.** Raw and 11-digit text stored separately; ten-digit and malformed identifiers reject the release |
| Whole-release accept or reject | **Met.** Eight malformed inputs rejected whole with reasons; nothing published |
| Three dates kept apart; no invented date | **Met.** HTTP 403 gives "could not check for updates"; the release stays staged and publication is refused; "no new release" is a separate outcome |
| Second session during a failed publication | **Met.** The observer session (own backend) saw two releases and 58 prices before, during and after, while the publisher saw three releases and 87 prices inside its uncommitted transaction. A second failure partway through the rows published nothing |
| Replay, held correction, equal counts, identical content | **Met.** Replay writes nothing; different bytes are held with both hashes and the lookup keeps the published rate; the three 29-row releases stay distinct; WAC:2026-07 is recorded as content-identical to WAC:2026-06 |
| Synthetic marker | **Met.** On all AAC and WAC releases and on every lookup result from them |
| UPDATE, DELETE, TRUNCATE by the runtime role | **Met as written.** All refused. Triggers refuse them for the owner as well |
| Published data cannot be altered by the runtime role | **NOT MET.** See RW-1 |

## RW-1 — required: published data is not sealed against INSERT

`sql/10_schema.sql` grants the runtime role INSERT on `release` and `price`, and nothing stops a row being added to a release that is already published. On my own database, as `cyph_prd_runtime`:

**Probe 1.** I inserted one price row into the published FUL:2026-05 for an NDC that release does not contain. The insert was accepted and committed. The lookup for that NDC on 2026-06-01 changed from "no reference in the release in force" to a match with my invented rate 7.777777. The release record still said 29 rows while holding 30. No audit event was written.

**Probe 2.** I inserted a release record directly, with no staging, no validation, invented hashes and an effective date of 2026-06-10. It was accepted and committed. It became the release in force: NDC 00002-3227-30 on 2026-06-15 changed from a match to "no reference in the release in force", naming a release that never existed as a file.

So two plain inserts rewrite historical answers without touching UPDATE or DELETE. The Engineer's records state the "INSERT only" design openly; the consequence was not tested by anyone, including my own contract review.

Required:

a. A price row cannot be added to a release after the transaction that published it.
b. A release record and its price rows can be created only by `publish_release`. A direct INSERT by the runtime role is refused. Every publication still writes its audit event.
c. The existing refusals stay: UPDATE, DELETE and TRUNCATE for the runtime role, and the owner-level triggers.
d. Evidence in each campaign: my two probes as refusal cases, with the before-and-after state hash unchanged; and an invariant check that every release holds exactly `row_count` price rows and has exactly one PUBLISHED audit event.
e. The existing 202 expectations stay as they are. New expectations are additions.

The mechanism is the Engineer's choice.

## RW-2 — record edits and re-issue

- Add my tested runtime to `DEPENDENCIES.md` and `RESTORE_WITHOUT_REPOSITORY.md`: PostgreSQL 16.15, `psql` 16.15, Python 3.13.18, socket mode, no `ss` installed.
- Add this verdict to `QA_RECORDS/` unchanged, and summarize items 3, 4, 7, 8 and 9 above in `ENGINEERING_REPORT.md` and `FINDINGS.md`, attributed to the QA Lead.
- Add findings QF-R1 to QF-R4 below to `FINDINGS.md` and `PHASE_4_5_TRANSFER.md`.
- Re-issue as `PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0.zip` with rebuilt checksums, inventory, sidecar and a fresh clean-extraction verification.

## Findings to carry

- **QF-R1 — sealing.** The defect above. Closed when RW-1 is verified.
- **QF-R2 — one release per effective date.** `release` is unique on source and effective date, and FUL's effective date is the first of the month after publication. Two FUL publications dated in the same calendar month, or one dated a day late into the next month, would collide and the second could not publish. The 2026 listing had one per month. Phase 4 must define the behavior.
- **QF-R3 — the lookup answers "as known now".** If a release for an earlier period is loaded late, answers for past dates change from that moment. The pipeline does not record what was known on the day a claim was priced. Phase 5 needs the per-claim record of which release was used.
- **QF-R4 — staging is trusted.** Validation runs in Python outside the database, and the same role stages and publishes. The database constraints catch malformed rows, not invented ones. The runtime role can also insert audit and update-check rows directly. Phase 4 must decide which role stages, which publishes, and where validation is enforced.

## Outside this verdict

Alabama implementation timing, claim-unit mapping, the FUL rounding policy, and real AAC and WAC. Also outside: performance and volume, live retrieval, scheduling, and the 231 MB official CMS file.

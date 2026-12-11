# FINDINGS — PROTO-REFDATA

Engineer's findings, re-issued after the QA Lead's verdict of 2026-12-07: **ACCEPTED WITH REWORK. NOT CLOSED.** The QA Lead's findings QF-R1 to QF-R4 are in section 6 and her independent checks in section 7. **No closure, Gate Q certificate or product-readiness claim is made here.**

## 1. Answer

On the tested fixtures, a local pipeline validated and published whole price releases, kept every release, and returned the reference price in force on a supplied date with its source. Updates that failed or could not be verified left the earlier good data available. Two campaigns from an empty database gave identical outcomes, and both planted failures were caught.

This covers the tested behaviour only. It says nothing about volume, live retrieval, scheduling, Alabama's timing, unit conversion, rounding policy or real AAC and WAC.

## 2. What was shown

| Behaviour | Result |
|---|---|
| Whole-release validation | 8 bad files rejected as a whole with file-level or row-level reasons; nothing published from them |
| Publication | 9 releases, 114 price rows: FUL 2026-04, 05, 06 (29 rows each) and 3 synthetic AAC and 3 synthetic WAC releases |
| Both rate forms | For all 114 rows the stored raw string equals the file's string and the stored decimal equals it exactly |
| NDC | Raw and normalized stored separately; all 114 normalized values are 11 ASCII digits; 92 begin with zero |
| Unverified update | With a simulated HTTP 403 the release stayed staged and reported "could not check for updates"; lookups kept returning the earlier release |
| No new release | Reported as its own outcome, different from "could not check" |
| June boundary | `00002-3227-30` on 2026-06-01: lag 0 returns `0.495924` from the May publication; lag 30 returns `0.636731` from the April publication |
| Missing NDC | "no reference in the release in force", naming the release. No zero and no older price |
| Before coverage | "no release in force" |
| Replay | Same file, same identity: nothing written, no duplicate |
| Changed bytes, same identity | Held for review; both hashes in the audit; the published version still returned |
| Failed publication | A second session saw only the earlier releases before, during and after |
| Published data is append-only | The runtime role's UPDATE, DELETE and TRUNCATE on prices and releases were refused |
| Published data is sealed (RW-1) | The runtime role's INSERT on prices and releases is refused; a release and its prices are created only by `publish_release`. In the candidate INSERT was open and changed past answers (QF-R1) |
| Synthetic marker | On every lookup result that names an AAC or WAC release, including "no reference" results |

## 3. How the pipeline decides (for the reader of the evidence)

- **Identity** of a release is source plus calc period, for example `FUL:2026-05`.
- **Three separate steps:** load (validate and stage), check for updates (verify the publication date from the listing), publish. A release cannot be published until a listing has supplied its publication date.
- **Effective date** is derived when publishing. FUL: the first day of the month after the publication date, CMS's stated rule. Synthetic AAC and WAC: the publication date itself, which is a fixture assumption and not a statement about any real list.
- **Release in force** for a date and a lag: the newest release of that source whose effective date plus the lag is on or before the date. The NDC is then looked for in that release only.
- **Content hash** is taken over normalized NDC, raw rate string and unit, in NDC order. It is what "content-identical" means here. The retrieval hash is the SHA-256 of the file's bytes.

## 4. Observations worth carrying forward

1. **A refusal must not look like "nothing new".** While building, my first rule for "new release" made "no new release" unreachable (the listing names a month this prototype never loads). The fixed rule compares listed periods with the newest published one. Phase 4 should test all three outcomes explicitly: new, none, could not check. This matches QF-3 of the FUL review.
2. **Release ids have gaps after a failed publication.** PostgreSQL sequences do not roll back. In both campaigns the June FUL release is id 5, not 3, because two failed publications used ids. Ids must not be read as a count or as an order of validity; the effective date decides.
3. **Two releases of one source cannot share an effective date.** The schema enforces this. Publication of approved corrections is therefore not possible in this prototype, as the contract expects. It also bears on OD-2 of the FUL discovery: 11 historical FUL listing rows are dated in the month after their label, so "first day of the month after the publication date" would give such a release the same effective date as the next one, and this pipeline would refuse the second. **This follows from the schema and was not run.** A rule is needed before history before 2026 is loaded.
4. **All three FUL slices have 29 rows and different content.** Row counts cannot detect a change. The pipeline tells them apart by hash. This matches QF-2 of the FUL review.
5. **Equal rates arrive as different strings.** `134.758000` in May and `134.758` in June are returned exactly as published by each release, with equal decimals. Comparing strings across releases would report a change that is not one.
6. **Six-decimal midpoints are kept as published.** Nine midpoint picks are in the slice (for example `0.679025`). The pipeline never rounds. Any rounding happens later and needs the policy that is still open (QF-1 of the FUL review).
7. **The lag is applied to every source alike.** The contract makes the lag a lookup input. Whether an implementation lag has any meaning for AAC or WAC is not decided here.
8. **Non-ASCII digits are refused.** Eleven Arabic-Indic digits do not pass as an NDC, in the validator or in the lookup.
9. **A held or rejected file leaves only hashes and reasons.** The bytes are not kept by the pipeline. Whoever reviews a held release needs the file from somewhere else.

## 5. Limits

- The engineer: one server version (PostgreSQL 17.12), one client (`psql` 19.0), one machine. The QA Lead ran the candidate on 16.15. The RW-1 change has run on 17.12 only.
- The sealing binds the runtime role, not the owner role or a superuser. Staging is trusted (QF-R4).
- 114 rows. No statement about speed or size.
- No live retrieval. The listing and the HTTP 403 are fixtures.
- The FUL rows were served by CMS on 2026-12-07; as recorded in #3, it cannot be shown they equal what was published in April to June.
- No server crash during publication and no competing publishers were tested.
- The mapping of the QA Lead's corrections R-1 to R-17 by number is missing; see `ENGINEERING_REPORT.md` section 5.

## 6. The QA Lead's findings (verdict of 2026-12-07)

Wording follows the verdict in `QA_RECORDS/`.

- **QF-R1 — sealing.** The runtime role could change what published data returns, by INSERT. `sql/10_schema.sql` granted it INSERT on `release` and `price`, and nothing stopped a row being added to a release already published. Probe 1 added a price row to the published FUL:2026-05; the lookup for that NDC on 2026-06-01 changed from "no reference in the release in force" to a match with an invented rate, the release said 29 rows while holding 30, and no audit event was written. Probe 2 inserted a release record directly, effective 2026-06-10; it became the release in force and a match on 2026-06-15 became "no reference", naming a release that never existed as a file. **Fixed under RW-1** (`ENGINEERING_REPORT.md` section 10). The QA Lead closes it when RW-1 is verified; it is not closed by this document.
- **QF-R2 — one release per effective date.** `release` is unique on source and effective date, and FUL's effective date is the first of the month after publication. Two FUL publications dated in the same calendar month, or one dated a day late into the next month, would collide and the second could not publish. The 2026 listing had one per month. Phase 4 must define the behavior. (Observation 3 in section 4 is the same constraint seen from the pre-2026 history.)
- **QF-R3 — the lookup answers "as known now".** If a release for an earlier period is loaded late, answers for past dates change from that moment. The pipeline does not record what was known on the day a claim was priced. Phase 5 needs the per-claim record of which release was used.
- **QF-R4 — staging is trusted.** Validation runs in Python outside the database, and the same role stages and publishes. The database constraints catch malformed rows, not invented ones. The runtime role can also insert audit and update-check rows directly. Phase 4 must decide which role stages, which publishes, and where validation is enforced. **Not changed by RW-1.**

## 7. The QA Lead's independent checks of the candidate

The QA Lead's results, not the engineer's. Detail in `ENGINEERING_REPORT.md` section 11 and the verdict.

- **Slice rebuild**, recorded separately from the offline replay: reproduced byte for byte from the three #3 parent extracts, which the QA Lead supplied.
- **Fresh database** on PostgreSQL 16.15, `psql` 16.15, Python 3.13, local socket: `RUN_ALL: ALL OK`; all eight outcome files of campaign 1 byte-identical to the shipped ones.
- **Independent lookup reference:** 14,916 lookups (33 NDCs, every day from 20 April to 10 August 2026, lags 0, 1, 29, 30), 0 mismatches.
- **Mutation testing:** eight planted lookup defects, all eight caught by the package's lookup suite.
- **Slice content check** with her own script: 33 NDCs, 29 rows per month, and every required feature present.

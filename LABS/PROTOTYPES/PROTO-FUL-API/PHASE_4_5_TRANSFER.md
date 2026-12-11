# PHASE_4_5_TRANSFER — what PROTO-FUL-API hands to Phase 4/APBM-004 and Phase 5/APBM-005

Final handoff issue, revised under RW-3 of the QA Lead's verdict of 2026-12-07 (DISCOVERY ACCEPTED WITH REWORK). Closure is the QA Lead's and is not claimed here. Nothing here is a product requirement until the Architect adopts it.

> **CORRECTION TO AN EARLIER FINDING — read section 6 first.** QA finding QF-1 corrects carried-forward finding A1 from the PROTO-MATH-VECTORS closure. A1 said an exact rounding midpoint cannot occur on real price lists. That is wrong for FUL.

## 1. What is established (with evidence)

| Item | Statement | Evidence |
|---|---|---|
| Source | Dataset `ce4cf49b-a21b-5a53-bbc3-509414940847` on data.medicaid.gov, one distribution, queried at `/api/1/datastore/query/{datasetId}/0` | `API_CONTRACT_OBSERVED.md` |
| Retrieval | One documented GET per month returns a complete publication as CSV (about 2 MB, about 19,000 rows). No credential. Reproduced byte for byte by the QA Executor's independent replay (RW-1 MET) | `HISTORY_COVERAGE.csv`, ledger seq 29–33; `QA_RECORDS/QA_EXECUTOR_REPLAY/` |
| Required history | Publications effective 2026-05-01, 06-01, 07-01, 08-01 and the predecessor effective 2026-04-01 are held with hashes | `HISTORY_COVERAGE.csv` |
| Record shape | 14 text columns; one row per NDC; rate per product group | `FIELD_MAP.md` |
| NDC | Hyphenated 5-4-2; canonical form is the 11 digits with hyphens removed | `FIELD_MAP.md` section 2 |
| Rates | Decimal strings up to 6 places; padding is not stable between months | `FIELD_MAP.md` section 3 |
| Unit basis of the published rate | Per MDR unit: INFERRED, corroborated from the data by the QA Lead. The billed-unit mapping is not established (OD-3) | `FIELD_MAP.md` section 3 |
| Dates | Calc year/month in rows; publication date only in the CMS listing table; effective date derived by the documented rule | `FIELD_MAP.md` section 4 |

## 2. What Phase 4 / APBM-004 can build on

- A monthly fetch using `year` and `month` equality conditions, sorted by `ndc`, through the download endpoint.
- A second fetch of the CMS pharmacy-pricing page to resolve the current listing JSON and read the publication date. Its URL changes every month and must be read from the page, not constructed. **That host refused the QA Executor's client with HTTP 403 three times on 2026-12-07 (QF-3).** The loader must expect refusals, must report them, and must not treat a refusal as "no new publication".
- Per-month record: calc period, listing publication date, derived effective date, retrieval timestamp, byte count, SHA-256, row count, API `count`.
- Parser rules proven on synthetic fixtures: reject empty, HTML, wrong header, truncated row, malformed decimal, API error payload; detect page overlap and duplicate identifiers (`scripts/ful_lib.py`, `scripts/offline_checks.py`).

## 3. What Phase 5 / APBM-005 receives for the minimum reference slice

- Five monthly extracts as evidence files. **They are not loaded reference data.** Loading, idempotency, versioning and integrated selection are PROTO-REFDATA's to prove.
- A selection function with the implementation lag as an explicit input (`select_ful` in `scripts/ful_lib.py`) and 14 worked synthetic cases. It is an illustration of the two readings, not an approved rule.
- Outcome vocabulary that must survive into the product: `OK`, `NO_PUBLICATION_AVAILABLE`, `NO_MATCHING_IDENTIFIER`, `UNIT_MISMATCH`. A missing reference is never a zero rate and never last month's rate.

## 4. What must not be assumed

1. That the CMS effective date is the date Alabama applied a publication (OD-1, open).
2. That `aca_ful` can be compared with a claim's unit price without a unit crosswalk (OD-3, open). **This blocks math integration.**
3. That a FUL applies to rows marked not A-rated (OD-4, open).
4. That rate strings can be compared as text, or that every month has six decimal places.
5. That the API's rows for a past month equal what was published in that month. There is no version field; keep hashes.
6. That history before 2026 behaves the same. It was not queried.
7. That the official bulk file is usable. It was not downloaded.
8. That anything here applies to AAC. It does not.
9. That rounding a FUL to five decimals is neutral, or that an exact midpoint cannot occur. It occurs in every month examined (QF-1, section 6).
10. That an equal row count between two months means equal content (QF-2).
11. That the listing host always answers an automated client (QF-3).

## 5. Work remaining before integration

| Work | Owner (proposed) |
|---|---|
| Rule on OD-1 and OD-11 (timing, claim date) | Director / Frank |
| Settle OD-3 (billed-unit mapping) and OD-9 (FUL rounding policy, with QF-1 in hand) | Architect / Frank |
| Versioned load and re-fetch comparison (PROTO-REFDATA) | Architect, Engineer |
| File route (OD-7): not requested now by the QA Lead; she suggests PROTO-REFDATA test the 231 MB file as a cross-check | Director / QA Lead |
| Carry the QF-1 correction into whatever record holds the PROTO-MATH-VECTORS carried-forward findings | Architect / QA Lead (proposed) |

## 6. QA findings carried to Phase 4 and Phase 5

Source: the QA Lead's verdict and replay review of 2026-12-07 in `QA_RECORDS/`. Full text in `FINDINGS.md` sections 9 and 10.

### QF-1 — CORRECTION to carried-forward finding A1 of PROTO-MATH-VECTORS

| | |
|---|---|
| What the earlier finding said | Carried-forward finding A1 from the PROTO-MATH-VECTORS closure said an exact midpoint cannot occur on real price lists. The math prototype's own findings record the basis as reported at the time: published AAC and FUL rates carry five decimals, so rounding at five decimals changes nothing |
| What the FUL data shows | FUL rates carry up to six decimals. In each month, 352 to 479 NDCs have a FUL on an exact midpoint where half-to-even and half-away-from-zero give different five-decimal rates (QA Lead). Engineer's recount on the held extracts: 386, 352, 385, 431, 479 for calc months 2026-03 to 2026-07 |
| Status of A1 | **Wrong for FUL. Still untested for AAC** (AAC is on hold; no AAC data was examined) |
| What the math prototype does | Rounds a rate to five decimals, half-to-even. Its synthetic midpoint control is therefore not only a synthetic concern for FUL |
| What is not decided | Whether a FUL should be rounded to five decimals at all, and by which rule. That is **OD-9, open** |
| What was not done | The closed math module was not modified or re-run. Its documents still carry the earlier wording. Updating them is outside this assignment and is listed in section 5 |

Consequence for Phase 4 and Phase 5: do not round or truncate FUL rates on load. Store the published string and the exact decimal. Apply rounding only under a ruled policy, and test that policy against real midpoint rows from these extracts.

### QF-2 — equal row counts, different content (closed by the QA Lead)

July and August 2026 both have 19,196 rows. The QA Executor's replay showed 790 NDCs only in July, 790 only in August, and 18,369 shared NDCs with a different FUL. A loader must not use the row count to decide that a month is unchanged or carried forward.

### QF-3 — the listing host can refuse an automated client

`www.medicaid.gov` returned HTTP 403 three times to the QA Executor and HTTP 200 to the engineer earlier the same day. Publication dates exist only in the listing table on that host. Treat a refusal as "date not obtained", never as "no new publication", and keep a manual path for entering the date from the page.

### Still open, and not to be assumed either way

- Alabama FUL implementation timing (OD-1).
- Mapping of a claim's billed unit to the six MDR unit types (OD-3).
- FUL rounding policy (OD-9).

### Raw extracts (OD-8, decided)

The Director approved on 2026-12-07 that the five verified raw CMS extracts are included in the private final ZIP and kept out of the public repository. In the prototype repository they are excluded by `evidence/raw/.gitignore`. A receiving phase that needs them takes them from the private ZIP or re-creates each with one GET and checks the hash in `HISTORY_COVERAGE.csv`.

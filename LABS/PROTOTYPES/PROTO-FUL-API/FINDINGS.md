# FINDINGS — PROTO-FUL-API

Engineer's findings, revised under RW-3 of the QA Lead's verdict of 2026-12-07 (**DISCOVERY ACCEPTED WITH REWORK**) and her replay review of the same day. Both records are in `QA_RECORDS/`. **This is the final handoff issued for the QA Lead's closure check. Closure is hers and is not claimed here. Nothing here is a Gate Q certificate or a product-readiness claim.** Section 2 gives the engineer's proposed statuses and then the QA Lead's ruling; where they differ in wording, her ruling governs. Sections 9 and 10 record what the QA review added.

## 1. Answer

The official FUL history needed for the validation interval can be retrieved through the documented read-only API. All four required publications, and the predecessor, were retrieved complete on 2026-12-07 UTC. The official-file route could not be exercised inside the campaign budget. Three things the API does not give are needed before the data can be used in the math: the effective date, the claim-unit crosswalk, and the Alabama timing rule.

## 2. Capability status (two routes, reported separately)

| Route | Proposed status | Basis |
|---|---|---|
| **API** (documented GET query and CSV export) | **SUPPORTED**, with the caveats in section 4 | 4 of 4 required publications retrieved through this route, row counts equal to the API's own counts, one repeat byte identical; identifier level, unit field, precision and date fields mapped in `FIELD_MAP.md` |
| **Official file** (catalog distribution / listed historical files) | **BLOCKED within this campaign** | 0 of 4 retrieved. No per-month file is listed anywhere official. The single catalog distribution reports 231,221,243 bytes against a 60 MiB budget and was refused before its body. Its content is unverified |
| Combined | All four required publications held, **through the API route only** | The file route adds nothing. The API status is not raised or lowered by it |

The file-route result is a budget limit, not a refusal by the source: the server answered 200 and reported a length. Whether the file holds the full history is not known. Testing it needs a budget of at least 221 MiB (OD-7).

**QA Lead's ruling (verdict, 2026-12-07):**

| Route | Ruling |
|---|---|
| API | **SUPPORTED for retrieval.** All four required publications and the predecessor were retrieved complete through the documented read-only API |
| Official file | **BLOCKED within this campaign, by budget.** Not blocked by the source. What the file contains is unknown |
| Use in the math | **Not established.** Alabama timing and the claim-unit mapping stay open and block integration |

The QA Lead did not request a larger budget for the file now; she suggests testing it in PROTO-REFDATA as a cross-check (OD-7).

## 3. Four-month coverage

| Effective date (INFERRED) | Publication (listing date) | Calc month in data | Rows | Retrieved |
|---|---|---|---|---|
| 2026-05-01 | April 2026 (2026-04-28) | 2026-04 | 19,728 | complete, twice, identical |
| 2026-06-01 | May 2026 (2026-05-31) | 2026-05 | 19,385 | complete |
| 2026-07-01 | June 2026 (2026-06-30) | 2026-06 | 18,942 | complete |
| 2026-08-01 | July 2026 (2026-07-29) | 2026-07 | 19,196 | complete |
| 2026-04-01 (predecessor) | March 2026 (2026-03-30) | 2026-03 | 19,687 | complete |

No required month is missing. Hashes are in `HISTORY_COVERAGE.csv`.

## 4. Caveats on the API result

1. **No effective date in the data.** Rows carry only the calc year and month. The publication date exists only in the listing table on the CMS page; the effective date is derived by the documented rule. A consumer needs both sources.
2. **Retrieved in December, not as published.** The rows labelled April–July 2026 are what the API served on 2026-12-07. The dataset has no version field and no publisher checksum, so it cannot be shown that they equal what was published at the time.
3. **History before 2026 was not queried.** The listing shows 129 months from March 2016 and the resource holds 2,320,056 rows; API availability of 2016–2025 is inferred, not observed.
4. **Offset paging was proved at one moment only** (two pages, terminal page, one repeat). A whole-month CSV export in a single request is the safer extraction and is what was used.
5. **Per-unit basis is INFERRED**, now corroborated from the data by the QA Lead (section 5). No crosswalk from a claim's billed unit to MDR unit types is supplied; that stays open (OD-3).

## 5. Identifier, unit, precision and date findings

- **Identifier:** the FUL is set per product group and published per NDC. Each row is one NDC with its group's rate. No separate crosswalk is needed to look up a rate by NDC. Product group numbers are grouping keys and are never treated as NDCs.
- **NDC form:** hyphenated 5-4-2 in all 96,938 rows. Removing the hyphens gives 11 digits; no padding is ever applied; about 3,000 NDCs per month start with zero. The API matches only the hyphenated form.
- **Churn:** 560–1,150 NDCs leave and 600–890 join between consecutive months, and over 99% of the NDCs present in both months carry a different rate. A missing NDC is "no reference", not zero and not last month's rate.
- **Units:** six MDR unit types (`TAB`, `CAP`, `ML`, `TDP`, `GM`, `SUP`). One unit per group in every month examined.
- **Unit basis, corroboration by the QA Lead (verdict, 2026-12-07). Label stays INFERRED.** No CMS sentence states the per-unit basis. The QA Lead added observed support from the five extracts: in all 42,370 rows flagged `N`, the published FUL equals 1.75 times the published weighted average AMP; in all 54,568 rows flagged `Y`, the FUL is higher than 1.75 times that average, consistent with the documented rule that those rows are set to NADAC; package size is a separate column and is not folded into the rate. Her conclusion: the FUL is on the same basis as the weighted average AMP, per MDR unit. Her ruling: this meets the discovery exit criterion. The engineer recounted both figures on the held extracts and gets the same numbers (`scripts/qa_figures_recount.py`; the equality holds at six decimals). **How a claim's billed unit maps to the six MDR unit types stays OPEN (OD-3)** and blocks any comparison with a claim.
- **Precision:** up to six decimal places. Fixed six places in the March–May publications; from June the source stops padding with zeros (1 to 6 places). For the one NDC sampled across 2026, the October and November rows are padded again. Rates must be compared as decimals, never as strings. No rounding rule is published. The sixth decimal makes the choice of rounding rule matter: see QF-1 in section 9. The FUL rounding policy stays open (OD-9).
- **Dates:** calc month, publication date, effective date, state implementation, download time and `Last-Modified` are six different things and are kept apart in `FIELD_MAP.md` section 4.
- **Listing anomalies:** 11 of 129 historical listing rows are dated in the month after their label (none in the required period). The November 2026 row carries an ID the metastore does not know (404).
- **Dictionary mismatch:** the dictionary calls a column `weighted_average_amps`; the datastore and every response call it `weighted_average_of_amps`.

## 6. The June boundary

For a synthetic claim on 2026-06-01 the CMS effective-date reading selects the May 2026 publication (effective 2026-06-01); an illustrative delayed-implementation reading of 1 to 30 days selects the April 2026 publication (effective 2026-05-01). For one public reference NDC the two rates are 0.495924 and 0.636731 per unit. Alabama timing stays **OPEN** (OD-1). The QA Lead confirmed the two rates and that nothing in this discovery says which reading Alabama used.

## 7. Consequences

**Phase 4 / APBM-004**

- Retrieval can be built on the documented GET endpoints with one request per month. No credential, no POST.
- The loader must also read the listing table to obtain publication dates, or dates must be entered by hand from it. The listing JSON's URL changes monthly and must be resolved from the CMS page each time.
- Store raw strings, hashes and the retrieval ledger with each month. Detecting a silent change by the publisher depends on it.
- The listing host can refuse an automated client (QF-3). A refusal is not "no new publication".
- An equal row count between two months says nothing about equal content (QF-2). Compare hashes or rows.

**Phase 5 / APBM-005 (minimum reference slice)**

- The four required publications and the predecessor are in hand as evidence, not as loaded reference data. Loading, idempotency and versioning belong to PROTO-REFDATA and were not attempted.
- Reference selection cannot be finalised until OD-1 (timing) and OD-11 (which claim date) are ruled.
- A comparison against a claim is unsafe until OD-3 (billed-unit mapping) is settled. This is the main open blocker to integration.
- Rounding a FUL to five decimals is not neutral (QF-1). It needs a ruling under OD-9 before any FUL enters the math.

## 8. Not shown by this discovery

- That the data equals what CMS published in each month.
- That the official file contains the same rows as the API.
- Any behaviour under load, any rate limit, any page size above 25.
- Any Alabama fact.
- Anything about AAC.

## 9. Findings added by the QA Lead

Source: `QA_RECORDS/QA_LEAD_VERDICT_PROTO_FUL_API_2026-12-07.md` and `QA_RECORDS/QA_LEAD_REPLAY_REVIEW_PROTO_FUL_API_2026-12-07.md`. The findings are hers; the wording below is the engineer's summary and the records govern.

**QF-1 — The sixth decimal makes the rounding rule matter. OPEN, linked to OD-9.**
FUL rates carry up to six decimals. The math prototype rounds a rate to five decimals, half-to-even. In each month, 352 to 479 NDCs have a FUL that lands on an exact midpoint where half-to-even and half-away-from-zero give different five-decimal rates. **This corrects carried-forward finding A1 from the PROTO-MATH-VECTORS closure**, which said an exact midpoint cannot occur on real price lists. That is wrong for FUL. It is still untested for AAC. Whether FUL should be rounded to five decimals at all is OD-9, which stays open.
Engineer's recount on the held extracts (`scripts/qa_figures_recount.py`, no new request): 386 (2026-03), 352 (2026-04), 385 (2026-05), 431 (2026-06), 479 (2026-07). This agrees with her range. The closed math module was not changed or re-run; the correction is carried in `PHASE_4_5_TRANSFER.md` section 6.

**QF-2 — July and August 2026 report the same row count (19,196). CLOSED by the QA Lead: coincidence.**
The QA Executor fetched the August export in the independent replay. 18,406 NDCs are in both months, 790 only in July and 790 only in August, and 18,369 of the shared NDCs carry a different FUL. August is not a copy of July. Lesson for a loader: an equal row count says nothing about equal content. The August rows are not in this package; only their hash, size and row count are, in `QA_RECORDS/QA_EXECUTOR_REPLAY/`.

**QF-3 — The listing page host refused an automated client.**
`www.medicaid.gov` answered the QA Executor with HTTP 403 three times (05:46–05:47 UTC). The engineer's campaign received HTTP 200 from the same host earlier the same day (ledger seq 4, 6, 8). The publication dates exist only in the listing table on that host. A Phase 4 loader that depends on it must expect refusals and must not treat a refusal as "no new publication". Why the two clients were treated differently is not known.

## 10. QA review record

| Item | Result | Record |
|---|---|---|
| Verdict | **DISCOVERY ACCEPTED WITH REWORK.** A discovery verdict, not a Gate Q certificate | verdict |
| Package integrity of the review candidate | ZIP checksum and all 90 listed files matched | verdict, item 1 |
| Offline suite on a third machine | The QA Lead ran `run_offline.sh` in her own workspace with an emptied environment on Python 3.13: 61 of 61, wrong expectation caught, evidence report rebuilt byte for byte. This is the fresh-machine run the engineer had recorded as not performed | verdict, item 2 |
| Independent profile of the five extracts | The QA Lead's own script, none of the engineer's code: row counts, API counts, unique 5-4-2 NDCs, one rate and one unit per group, 96,938 rows, six unit types, no zero or blank rate, churn and the June decimal change all as reported | verdict, item 3 |
| RW-1, independent live replay | **MET.** The QA Executor re-fetched the five monthly exports with his own fetch from a clean directory about two hours after the engineer's campaign. All five SHA-256 values match `HISTORY_COVERAGE.csv`; the files are byte-identical. The API route is reproducible by a second party. The QA Lead records that this also covers the live replay the engineer had recorded as never run end to end. The engineer's own `scripts/live_campaign.sh` has still not been run end to end | replay review; `QA_RECORDS/QA_EXECUTOR_REPLAY/` |
| RW-2, site terms | **NOT FOUND within the allowed hosts.** See `RIGHTS_AND_PACKAGING.md` section 1a for the links tried and the limits of the search | replay review |
| File cap | **Accepted at 6.** The cap bounds how much source data is pulled; the six counted items are the dataset exports and the other saved bodies are inside the byte budget. The QA Lead asks the Architect to reword the cap as "data files" in the AAC README | verdict |
| OD-8 | The QA Lead recommended keeping the five raw extracts in the private final handoff and out of the public repository. **The Director approved that on 2026-12-07** | replay review; `RIGHTS_AND_PACKAGING.md` section 3 |
| RW-3, document edits | Applied in this issue with no new source request | this package |

Still open after the review: Alabama implementation timing (OD-1), the billed-unit mapping (OD-3) and the FUL rounding policy (OD-9). Standing limits restated by the QA Lead: the rows were served on 7 December 2026 and cannot be shown to equal what was published in April to July; history before 2026 was not queried; nothing here concerns AAC.

# QA Lead verdict — PROTO-FUL-API

**Date:** 7 December 2026, Asia/Dhaka
**Reviewer:** Friday (QA Lead)
**Reviewed:** `PROTO_FUL_API_HANDOFF_REVIEW_CANDIDATE_v1_0.zip`, SHA-256 `4159f1aba952d0b65ef3eb61e1b4bf1bbba6b88a59c60cde5bd285ac423b879c`, against README v1.0
**This is a discovery verdict. It is not a Gate Q certificate and certifies no product.**

## Verdict

**DISCOVERY ACCEPTED WITH REWORK.** The findings stand. Two small evidence items and a set of document edits remain before the final handoff is issued.

| Route | Ruling |
|---|---|
| **API** | **SUPPORTED for retrieval.** All four required publications and the predecessor were retrieved complete through the documented read-only API |
| **Official file** | **BLOCKED within this campaign, by budget.** Not blocked by the source. What the file contains is unknown |
| **Use in the math** | **Not established.** Alabama timing and the claim-unit mapping stay open and block integration |

## What I verified myself

1. **Package integrity.** ZIP checksum matches. All 90 listed files match `SHA256SUMS.txt`; the inventory accounts for every file.
2. **Offline suite on a third machine.** I ran `run_offline.sh` in my own workspace with an emptied environment, on Python 3.13 (the Engineer used 3.12). 61 of 61 checks pass, the deliberate wrong expectation is caught, and the evidence report rebuilds byte for byte. This is the fresh-machine run the Engineer recorded as not performed.
3. **Independent profile of the five extracts**, with my own script and none of the Engineer's code. Every figure I checked matches the candidate:

| Calc month | Rows | Matches API count | NDCs unique, all 5-4-2 | One rate and one unit per group |
|---|---|---|---|---|
| 2026-03 (predecessor) | 19,687 | yes | yes | yes |
| 2026-04 | 19,728 | yes | yes | yes |
| 2026-05 | 19,385 | yes | yes | yes |
| 2026-06 | 18,942 | yes | yes | yes |
| 2026-07 | 19,196 | yes | yes | yes |

   Total 96,938 rows. Six unit types. No zero or blank rate. Month-to-month churn and the decimal-place change from June are as reported. The April repeat download is byte-identical.
4. **Publication dates.** The official listing table saved in the package shows April 2026 dated 2026-04-28, May 2026-05-31, June 2026-06-30, July 2026-07-29, and March 2026-03-30, each linking to the same year and month in the dataset.
5. **Request ledger.** 39 requests (38 GET, 1 HEAD) to four official hosts only; 12,427,210 bytes; no AAC or Myers and Stauffer request.
6. **The June boundary example.** For NDC 00002-3227-30 the May-calc rate is 0.495924 and the April-calc rate is 0.636731, as stated.

## Coverage of the required publications

Confirmed. The four publications effective 2026-05-01, 2026-06-01, 2026-07-01 and 2026-08-01 cover every claim date from 1 June to 31 August 2026 under both readings (CMS effective date, and a delay of up to 30 days). The predecessor effective 2026-04-01 is held as well; it would only be needed for May claims under the delayed reading, which is outside the validation interval.

## Unit basis — ruling

**Meets the discovery exit criterion.** The candidate labels the per-unit basis INFERRED, which is the honest label: no CMS sentence states it. I add observed support from the data:

- In all 42,370 rows flagged N, the published FUL equals 1.75 times the published weighted average AMP.
- In all 54,568 rows flagged Y, the FUL is higher than 1.75 times that average, consistent with the documented rule that those rows are set to NADAC.
- Package size is a separate column and is not folded into the rate.

So the FUL is on the same basis as the weighted average AMP, per MDR unit. The label stays INFERRED, now corroborated. **How a claim's billed unit maps to the six MDR unit types stays OPEN (OD-3)** and blocks any comparison with a claim.

**Alabama implementation timing stays OPEN (OD-1).** Nothing in this discovery says which reading Alabama used.

## The two disclosed judgment calls

**File cap: accepted at 6.** The cap exists to bound how much source data is pulled. The six counted items are the dataset exports. The other saved bodies are small metadata responses, API samples and web pages; all their bytes are inside the byte budget (11.85 MiB of 60). For the AAC README the Architect should reword the cap as "data files" so the question does not come up again.

**Raw FUL extracts in the handoff: not yet confirmed.** I am not a lawyer and give no legal view. Evidence still needed before the final handoff keeps them:

1. The data.medicaid.gov site's own terms or usage policy, reached from an official link. The candidate records this as NOT CHECKED.
2. The Director's recorded decision on OD-8, made with item 1 in hand.

Until then the extracts may stay in the private review candidate. They must not be committed to the public repository. If the Director prefers the conservative reading, remove `evidence/raw/`; the candidate already documents that path and its effect on check 4.

## Findings I am adding

**QF-1 — The sixth decimal makes the rounding rule matter.** FUL rates carry up to six decimals. The math prototype rounds a rate to five decimals, half-to-even. In each month, 352 to 479 NDCs have a FUL that lands on an exact midpoint where half-to-even and half-away-from-zero give different five-decimal rates. This corrects carried-forward finding A1 from the PROTO-MATH-VECTORS closure, which said an exact midpoint cannot occur on real price lists. That is wrong for FUL. It is still untested for AAC. Whether FUL should be rounded to five decimals at all is OD-9.

**QF-2 — July and August 2026 report the same row count (19,196).** August is outside the required interval and its rows were not retrieved. It may be coincidence. It is worth one look, because a month carried forward unchanged would matter to a loader.

## Rework

**RW-1 — Independent live replay (QA Executor).** Re-fetch the five monthly exports from a clean directory and compare SHA-256 with `HISTORY_COVERAGE.csv`. A difference is a finding about the source, not a failure. Also fetch the August export and compare it with July (QF-2). This also exercises live replay, which the Engineer recorded as never run end to end.

**RW-2 — Site terms evidence (QA Executor, same run).** Locate the data.medicaid.gov terms or usage policy from an official link, save it with a hash, or record NOT FOUND with the links tried.

**RW-3 — Document edits for the final handoff (Engineer, no new requests).**
- Add the unit-basis corroboration above to `FIELD_MAP.md` and `FINDINGS.md`, attributed to the QA Lead; keep the label INFERRED.
- Add QF-1 to `FINDINGS.md` and `PHASE_4_5_TRANSFER.md`; link it to OD-9.
- Add QF-2 with the replay result.
- Record the file-cap ruling and the third-machine offline run.
- Record RW-2's result in `RIGHTS_AND_PACKAGING.md` and the Director's OD-8 decision when made.
- Add this verdict and the replay record under `QA_RECORDS/`, remove the "review candidate" label, rebuild checksums.

## Not requested

- No larger budget for the 231 MB official file now (OD-7). The API route is sufficient for the validation interval. The file is better tested in PROTO-REFDATA as a cross-check.
- No further API testing (larger pages, other operators, history before 2026).

## Standing limits

- The rows were served on 7 December 2026. It cannot be shown they equal what was published in April to July.
- History before 2026 was not queried.
- Nothing here concerns AAC, which remains on hold with Frank and Coach.

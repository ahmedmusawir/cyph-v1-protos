✅ EXECUTION COMPLETE — PROTO-FUL-API (review candidate, not QA-closed)

The FUL discovery is done and the review-candidate ZIP is in Downloads. All four required publications were retrieved through the official API; the official bulk-file route could not be tested inside the 60 MiB budget. QA closure is Friday's; I claim none.

HANDOFF
- ~/Downloads/PROTO_FUL_API_HANDOFF_REVIEW_CANDIDATE_v1_0.zip
- sha256 4159f1aba952d0b65ef3eb61e1b4bf1bbba6b88a59c60cde5bd285ac423b879c (also in the .zip.sha256 file beside it)
- Extracted outside the repo and run from / with an emptied environment: integrity 90/90 files, offline checks 61/61, negative control caught, evidence report 33/33 and rebuilt byte for byte. Transcript: ~/Downloads/PROTO_FUL_API_HANDOFF_REVIEW_CANDIDATE_v1_0.HANDOFF_VERIFICATION.txt
- Same VM only; no second machine.

CAPABILITY (my proposed statuses; Friday rules)
- API route: SUPPORTED, with caveats. 4 of 4 required publications retrieved complete, row counts equal to the API's own counts.
- Official-file route: BLOCKED within this campaign. CMS lists no per-month files; the only file is one cumulative CSV reporting 231,221,243 bytes, refused before the body. Content unverified.
- Combined: all four held, through the API only.

FOUR-MONTH COVERAGE
| Effective (derived) | Publication (listing date) | Rows |
| 2026-05-01 | April 2026 (2026-04-28) | 19,728 |
| 2026-06-01 | May 2026 (2026-05-31) | 19,385 |
| 2026-07-01 | June 2026 (2026-06-30) | 18,942 |
| 2026-08-01 | July 2026 (2026-07-29) | 19,196 |
Predecessor (effective 2026-04-01, 19,687 rows) also retrieved. No required month missing.

IDENTIFIER / UNIT / PRECISION / DATE FINDINGS
- Identifier: FUL is set per product group and published per NDC; no separate crosswalk needed to look up by NDC.
- NDC: hyphenated 5-4-2 in all 96,938 rows; removing hyphens gives 11 digits, no padding, leading zeros kept. The API only matches the hyphenated form.
- Units: six MDR unit types (TAB, CAP, ML, TDP, GM, SUP). Per-unit basis is inferred, and there is no crosswalk to claim billing units. This blocks math integration.
- Precision: up to 6 decimals. Fixed 6 places March–May; from the June publication the source stops zero-padding. Compare as decimals, never as strings.
- Dates: rows carry only calc year/month. The publication date exists only in the CMS listing table; the effective date is derived by CMS's stated rule. No version field.
- June boundary: the CMS-effective reading picks the May publication, a 1–30 day delayed reading picks the April one. For one public NDC that is 0.495924 vs 0.636731 per unit.

OPEN DECISIONS (12 in OPEN_DECISIONS.md; the ones that matter most)
- OD-1 Alabama FUL implementation timing — Director/Frank. OPEN.
- OD-3 unit basis and claim-unit crosswalk — blocks integration.
- OD-7 whether to test the file route with a budget of at least 221 MiB.
- OD-8 confirm packaging the five raw monthly extracts (catalog label is "government works"; the repo is public).

BUDGET
39 of 120 requests, 6 of 20 data files, 11.85 of 60 MiB. GET/HEAD only.

BLOCKERS AND THINGS TO KNOW
- The catalog file's size was not reported on HEAD, only on the GET headers; that is where it was refused.
- I counted the 6 dataset exports as "resource files". 31 other small bodies (metadata, API samples, pages) were saved too; if Friday counts every saved body the figure is 37, over the 20 limit.
- The fetcher's truncation, retry and redirect paths never fired live. The live replay script was assembled from the ledger afterwards and not run end to end.
- API history before 2026 was not queried. Today's rows cannot be shown to equal what was published in April–July.

THINGS I DIDN'T TOUCH
- PROTO-MATH-VECTORS: 354 files, all hashes match the baseline taken before I started.
- AAC: no request sent, nothing parsed. README staged as held documentation with a HOLD.md.
- No database, frontend, credentials, env files, git writes, or repo cleanup.

PATHS (under LABS/PROTOTYPES/PROTO-FUL-API/)
FINDINGS.md · ENGINEERING_REPORT.md · EVIDENCE.md · OPEN_DECISIONS.md · API_CONTRACT_OBSERVED.md · FIELD_MAP.md · DATE_SELECTION_EXAMPLES.md · HISTORY_COVERAGE.csv · SOURCE_REGISTER.csv · RIGHTS_AND_PACKAGING.md · evidence/requests.csv · evidence/reports/EVIDENCE_REPORT.md
Pack preserved at LABS/PROTOTYPES/_SOURCE_PACKS/.

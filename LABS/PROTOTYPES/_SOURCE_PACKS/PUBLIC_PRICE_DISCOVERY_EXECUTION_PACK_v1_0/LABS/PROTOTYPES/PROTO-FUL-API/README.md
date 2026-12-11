# PROTO-FUL-API — contract and runbook

**Revision:** 1.0 — QA review corrections incorporated; no second contract review required.  
**Owner:** Engineer · **Architect:** JARVIS · **QA Lead:** Friday · **Director:** Tony.  
**Consumers:** Phase 4/APBM-004, minimum reference slice for Phase 5/APBM-005, then PROTO-REFDATA.  
**Interface:** public HTTPS retrieval and local files. No database or frontend.

**Execution release: FUL ONLY.** The Director instructed continuation while AAC is held. No AAC requests, files or pricing work are part of this assignment. No extra contract review round is needed.

## 1. Question and bounded success

Can official FUL metadata, documented read-only API queries and available distributions retrieve the required history, with stable identifiers, understood units, exact rate precision and defensible effective-date semantics? If API support is partial or absent, distinguish that from historical-file availability and report the bounded fallback.

Required FUL publications are those effective **2026-05-01, 2026-06-01, 2026-07-01 and 2026-08-01**. This widens the discovery lower boundary to address the state implementation window for claims in the validation interval 2026-06-01 through 2026-08-31. Enumerate the corresponding publications from official listings. This is an evidence period, not a delivery deadline. Distinguish source publication/effective dates from a state's implementation and the project's approved benchmark policy. Discovery does not choose a legal or product adoption rule.

## 2. Official starting sources (resolve, do not assume)

- CMS pharmacy-pricing source page: https://www.medicaid.gov/medicaid/prescription-drugs/pharmacy-pricing
- ACA Federal Upper Limits catalog lead: https://data.medicaid.gov/dataset/ce4cf49b-a21b-5a53-bbc3-509414940847
- Official API documentation: https://data.medicaid.gov/about/api
- Official metadata catalog: https://data.medicaid.gov/data.json

The catalog UUID above is an observed starting lead, not a promise that a datastore resource ID/version shares that identity. Resolve dataset metadata, data dictionary and actual resource/distribution URL at execution. Record all IDs separately. Do not assume an old Socrata URL is current or substitute NADAC for FUL.

CMS's source page describes monthly publication and an effective-date relation; the API docs describe bounded limit/offset retrieval. Preserve those statements as DOCUMENTED and compare with actual resource fields. Architect preflight could read official source/API descriptions; the dataset application's page returned no readable text to the browsing extractor. The engineer must test actual documented endpoints rather than treating that extraction limitation as API failure.

## 3. Scope and retrieval budget

At most 120 HTTP requests including retries, 20 downloaded resource files and 60 MiB total per campaign. Use documented small page sizes, initially 25 rows or fewer. Do not fetch the entire catalog if a bounded official lookup resolves the dataset. If metadata catalog download is needed, enforce the same byte budget. No full-history mirror or load test. Check file size before downloading wherever reported by official metadata/HEAD. If a file exceeds the remaining byte budget, stop before the body and record its reported size and limit. If length is unknown or understated, enforce a streaming byte cap, reject/quarantine a truncated body and never count it as a complete source artifact. Keep partial transfer byte counts in the request budget. Record all request parameters and budgets used.

Retrieve the minimum distributions/pages needed to characterize the requested period and boundary. The QA Lead observed a latest-only distribution in the public catalog and a US-government-works license label; reverify both. Enumerate required past monthly files from an official CMS pharmacy-pricing table or separate official catalog entries. Record each URL exactly as found and cite its listing; a guessed filename does not count. Any required month not found this way is a named gap. If the API holds only a current snapshot, investigate official historical download links and report API-history and download-history capability separately. A latest-file success cannot prove the requested interval. Do not guess distribution URLs from filename patterns.

## 4. Engineer runbook

1. Verify module/review revision and read-only boundaries. Use an isolated dependency environment only if needed; no product packages or env loading.
2. Resolve official dataset/resource metadata and dictionary. Record exact IDs, resource versions, URLs, update metadata, published date-field definitions and rights/usage notices. Save bounded permitted metadata with hashes.
3. Demonstrate one documented GET query returning actual FUL records, or report the exact unsupported/blocked API behavior. If only a documented read-only POST query is available, record it for a scope amendment rather than improvising writes. Existing GET/HEAD work continues.
4. Exercise bounded pagination using at least two pages if records exist. Specify documented sort/key ordering where available. Capture returned record counts, overlap/missing detection, totals if supplied and terminal-page behavior. Offset pagination alone does not prove a stable full extract from mutable data. Prefer a fixed resource snapshot for comparison, or record that stability cannot be assured.
5. Demonstrate a documented bounded filter for the needed period and a public identifier where supported. Compare the filter outcome with a locally filtered bounded sample or official distribution for the same snapshot. If unsupported, document the limitation and file-based alternative; never claim untested API filter support.
6. Before each file download apply the reported-size/streaming safeguards above. Retrieve the four required monthly publications from evidenced official links within budget. The filename date is publication date, not the effective date; record them separately and verify against documented fields/semantics. Build `HISTORY_COVERAGE.csv`, separating publication/vintage, rate effective date, any implementation period, availability and verified interval. Identify predecessor evidence needed at lower boundary.
7. Write `FIELD_MAP.md`. Determine whether FUL keys are NDC-level or another grouping, how an NDC maps to that key, the limit's unit basis and decimal precision, and whether requisite crosswalks are provided. Keep raw identifiers/text; never infer package-to-unit mapping or brand/generic authority from a drug name. Missing crosswalk/unit evidence means incomplete math integration even when retrieval succeeds.
8. DATE_SELECTION_EXAMPLES.md must show both interpretations for a synthetic claim on 2026-06-01: selection using CMS effective dates and selection under the illustrative delayed-state-implementation reading within the stated 30-day window, which may retain the 2026-05-01-effective publication. These are alternatives, not a ruling that Alabama used either one. Record “Alabama FUL implementation timing” as OPEN, owner Director/Frank. Construct independently worked synthetic selection examples using documented date semantics: boundary, preceding publication, multiple versions/corrections, unavailable earlier history, no matching identifier and unit mismatch. Keep official evidence, inference and unresolved product policy distinct. Do not equate CMS effective date with Alabama implementation without evidence.
9. Record safe failure behavior for a bounded no-match and an invalid query if the official API permits it. Do not intentionally overload the service or provoke rate limits. Parsing must reject HTML/error payloads; missing reference is not zero rate.
10. Repeat one small fixed-resource request if possible and compare bytes or normalized rows. Capture revisions instead of overwriting. Finish evidence, limitations and a portable handoff; offline synthetic tests run after extraction with no original repo.

## 5. Topic-specific required outputs

- `API_CONTRACT_OBSERVED.md`: verified endpoint/resource IDs, HTTP methods, exact parameters, pagination/order/filters, response/error shape, no-match behavior and observed bounds. Label documented but untested features.
- `HISTORY_COVERAGE.csv`: API and distribution history capability across requested period, predecessor and gaps.
- `FIELD_MAP.md`: identifier/crosswalk/unit/precision/date mapping, unknowns and downstream normalization requirements.
- `DATE_SELECTION_EXAMPLES.md`: independently worked synthetic outcomes anchored to evidence; no new policy ruling.
- `RIGHTS_AND_PACKAGING.md`: catalog license field plus applicable terms/source reference for each FUL file, permitted metadata/raw transfer classification and any conflict. Classify FUL separately from AAC; no rights inference across sources.
- `OPEN_DECISIONS.md`: Alabama implementation timing, unresolved identifier/unit/date semantics and owners.
- `evidence/requests.csv`, bounded permitted response/metadata samples, SHA-256 and parser/pagination reports.
- Synthetic fixtures for decimal strings, leading zeros, empty/malformed responses, duplicate/overlap, historical missing match, mismatched unit and future-reference exclusion.

## 6. Exit criteria (FUL)

A. Current official dataset/resource identity and dictionary evidenced; historical URL leads distinguished from working endpoints.
B. At least one actual documented FUL API GET succeeds, or its precise bounded failure is recorded. Report API capability separately from file-download capability.
C. Pagination/filter semantics exercised when supported; retrieved coverage is bounded and not described as a full history without proof. Stable ordering/resource-revision limitations are explicit.
D. Coverage explicitly accounts for every publication effective 2026-05-01 through 2026-08-01 from official listing URLs, with publication and effective dates separate. Both 1-June-claim selection readings are shown; Alabama timing stays open. Latest snapshots cannot substitute for missing history.
E. Identifier mapping, unit basis, decimal precision and publication/effective/applicability distinctions documented. Missing crosswalk or implementation semantics remain open blockers to integration, not hidden defaults.
F. Worked synthetic boundary/gap/selection cases, request replay instructions and offline checks supplied. HTTP 200 alone is insufficient.
G. Source rights reflected in handoff content; version/hash provenance retained.
H. Report API capability and official-file capability as **two separate** SUPPORTED/PARTIAL/BLOCKED statuses. For either route, SUPPORTED requires all four required effective-month publications retrieved through that route, with identifier level, unit basis, precision and date fields mapped; PARTIAL means some capability with exact gaps named; BLOCKED means required publications are not retrievable by that route. A current-only API may be PARTIAL while official-file history is SUPPORTED. Report combined historical retrieval separately if the union of routes supplies all four; do not upgrade either route because the other fills a gap. Unresolved Alabama implementation policy remains explicit even if data retrieval is supported.
I. Repository-independent handoff passes extraction/integrity/offline checks, with no product QA claim. Source license and size/budget records are complete.

No DB import, price refresh job or claim integration is part of this topic. PROTO-REFDATA must separately prove versioned loading, idempotency and integrated reference selection.

## Operating boundaries

Run in the existing Ubuntu VM and `~/NEXTJS/CYBER_PHARMA/cyph-v1-protos`, under this topic's `LABS/PROTOTYPES/` directory. Inspect applicable repo instructions and current status; preserve all existing work. The closed math module is reference material, not a target for edits. This discovery uses no PostgreSQL, SQLite, Supabase, product DB, frontend, Node app, cloud CLI, credentials, patient data or real claims. Do not run product entrypoints, source any repo/parent .env, inspect relocated .env.local or use stored cloud credentials. The math-only isolation waiver is not extended to this topic; no credentialed or hosted-service prototype work is authorized here. Public HTTPS source retrieval is the only network activity required.

Read-only means public GET/HEAD requests, not changes to remote records. Do not use provider forms, authenticate, request credentials, bypass access controls, contact third parties, or execute downloaded files/macros. Respect source access guidance; if blocked, capture status and bounded alternatives. Do not turn a challenge page or HTML error into a parsed dataset. No commits, pushes, remote/visibility changes, repo cleanup or deletion. Repository privacy will be handled separately before any commit.

Use small documented request/download budgets and retry at most three times with bounded backoff on transient errors. Record redirects and final URLs. Unknown hosts require verifying that a link comes from an official source; do not crawl broadly. No endless retries or bulk historical mirroring. If limits prevent proof, report PARTIAL with the exact limit and work remaining. Do not expand scope silently.

Store permitted transient/raw downloads under a clearly excluded scratch directory and separate them from curated evidence. Ignore rules are not permission to store PHI. No PHI is allowed. Never use real pharmacy files to supply NDC examples. Use synthetic identifiers or public reference records only, subject to source rights.

## Evidence discipline

Evidence must distinguish DOCUMENTED (publisher statement), OBSERVED (actual request or parsed file), INFERRED (reasoned conclusion), UNCONFIRMED and BLOCKED. Architect preflight source links are starting leads, not engineer execution proof.

For each fetch, record URL and redirect chain, retrieval timestamp/timezone, HTTP status, content type, byte count, SHA-256 of downloaded bytes when saved, source release/vintage, documented applicable period, row effective date where relevant, tool/version, and rights/retention classification. Never confuse download time, Last-Modified, publication date, file applicability and row effective date. Preserve their raw strings and normalized interpretations separately. A checksum establishes byte identity, not publisher authenticity or historical completeness.

Define a normalized observation record using decimal strings (no float parsing) and source identifiers as text. Preserve leading zeros and raw tokens. Include source ID/version, field names/units, classification when provided, raw rate, observed decimal precision, date fields, applicable interval evidence, retrieval evidence reference and uncertainty. Do not coerce an unknown unit or classification into a plausible default.

Use versioned local CSV/JSON and small scripts. List exact dependencies; pin installed versions or provide reproducible environment instructions. Do not install or modify product dependencies. Requests and parsing must work from a fresh extracted copy without the prototype repo. Synthetic fixtures must be labeled and must not masquerade as downloaded proof.

## Output files

- `README.md`: this reviewed contract/runbook, with QA amendments traceable.
- `SOURCE_REGISTER.csv`: all official leads, documentation, actual requests, rights labels and dispositions.
- `EVIDENCE.md`: numbered claims linked to requests/files, exact commands and replay steps.
- `FINDINGS.md`: answer, source limits, uncertainty and consequences for Phase 4/APBM-004 and Phase 5/APBM-005.
- `evidence/`: allowed request logs, metadata, hashes and bounded observations. Include permitted raw evidence only under recorded source rights.
- `fixtures/`: clearly synthetic parser/selection fixtures and their independent expected outputs; permitted public examples only if rights allow transfer.
- `scripts/` and dependency record: retrieval, parsing, checks, report/manifest generation as needed.
- Topic-specific coverage/semantics files specified below.
- `ENGINEERING_REPORT.md`: what actually ran; findings; failures; unsupported claims; limits; evidence paths.

## Required portable outcome

After engineer execution and QA review, assemble a topic-specific handoff ZIP. Include final README, findings, source register, code/dependencies, synthetic/permitted examples, evidence/provenance, source and fixture hashes, QA verdict/closure, replay instructions, an inventory and package checksum. Include `00_START_HERE.md`, `PHASE_4_5_TRANSFER.md`, `OPEN_DECISIONS.md` and `RESTORE_WITHOUT_REPOSITORY.md`. Reading it needs no DB or original repo. Replaying live requests requires internet and source availability; offline synthetic checks must not.

Before calling the handoff complete, extract the ZIP outside the repo, verify hashes, run the included offline checks and prove scripts locate their bundled inputs with relative paths. Record unperformed live/fresh-machine checks honestly. Preserve original evidence; no “PASS” file may replace the source proof. Use a second retained private copy before treating the repo as disposable.

If raw source redistribution is restricted or unconfirmed, omit those bytes and any disallowed reproduced rows from the portable ZIP. Provide exact source URLs, observed hashes, retrieval/provenance metadata, field mapping, scripts, synthetic fixtures and the explicit limitation that offline raw-source reproduction depends on authorized retrieval/retention. A source's future availability or permission cannot be guaranteed by deleting our repo. Do not claim a completely offline source archive when that evidence cannot lawfully be packaged. Lack of redistribution permission does not block metadata discovery or synthetic parser work.

## Review and release

Status of this README: v1.0, issued after the QA Lead’s ACCEPT WITH CORRECTIONS review of v0.1. Corrections A-1–A-6, F-1–F-5 and B-1 are incorporated as applicable. No second contract review is required. No engineer execution or source-coverage PASS is claimed. FUL is released by the Director’s instruction to continue independent work; AAC remains on hold pending D-1. The Director has sent the permission questions to Frank and Coach; no answer has been supplied here. Scope approval is not a source-rights authorization or product release. During authorized execution, do not add routine approval stops; only dependent work with a real missing permission/input stops, while independent metadata/synthetic work continues.

QA closes each prototype as a research outcome with explicit capability status SUPPORTED, PARTIAL or BLOCKED. QA may accept a well-evidenced negative finding as a completed discovery; that never means the source capability was proved. Do not issue Gate Q or product-readiness claims for this discovery.

## Shared NDC normalization (B-1)

Both discoveries use the same canonical NDC field when a source actually supplies an NDC: **text, exactly 11 ASCII digits, leading zeros preserved**. Keep raw identifier, normalized NDC, normalization method and validation outcome separately. Do not parse as integer. Do not blindly left-pad an unsegmented ten-digit code: only apply a documented segment-aware mapping when the source supports it; otherwise flag AMBIGUOUS_NDC. A grouping identifier is not an NDC and must not be forced into this field. Map grouping keys/crosswalks explicitly and leave normalized_ndc NULL when unsupported. Synthetic NDC fixtures must use this same contract in both FIELD_MAP.md files.

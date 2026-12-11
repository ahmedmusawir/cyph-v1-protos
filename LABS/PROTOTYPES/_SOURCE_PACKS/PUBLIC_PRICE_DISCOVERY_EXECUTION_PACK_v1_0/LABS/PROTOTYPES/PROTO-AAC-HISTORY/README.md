# PROTO-AAC-HISTORY — contract and runbook

**Revision:** 1.0 — QA review corrections incorporated; no second contract review required.  
**Owner:** Engineer · **Architect:** JARVIS · **QA Lead:** Friday · **Director:** Tony.  
**Consumers:** Phase 4/APBM-004, minimum reference slice for Phase 5/APBM-005, then PROTO-REFDATA.  
**Interface:** command line, local files only. No database or frontend.

**Execution gate: HOLD — D-1.** Do not download or parse AAC price files or run AAC retrieval. The Director paused AAC pending the permission decision raised with Frank and Coach. v1.0 preparation does not release execution. Do not infer permission from public availability, QA scope acceptance or private storage.

## 1. Question and bounded success

Can the officially published Alabama AAC NDC-level lists establish usable reference history for the required validation interval, with defensible identifier, rate, unit, classification and date provenance? If not, identify precisely which capability or period is missing and what receiving work is needed.

Primary interval: 2026-06-01 through 2026-08-31. This is the source period requested by the recorded validation design, not a schedule. Include the preceding applicable vintage and adjacent boundary evidence where needed. Do not use today's list to price an older synthetic claim. Discover the historical file applicability and termination semantics before applying a naive max(row_effective_date) lookup.

## 2. Official starting sources (reverify at execution)

- Alabama Medicaid AAC source lead: https://medicaid.alabama.gov/content/4.0_Programs/4.3_Pharmacy-DME/4.3.1_AAC.aspx
- Publisher/contractor landing page: https://myersandstauffer.com/provider-resources/alabama/
- Layout/load guide, linked from that landing page: https://myersandstauffer.com/documents/AL/AL%20AAC%20by%20NDC%20Data%20Layout%20and%20Load%20Instructions/Data%20Layout%20and%20Load%20Instructions%20-%20AL%20AAC%20by%20NDC.pdf

Architect preflight found a current NDC workbook link and archived cost-list listings. The guide describes NDC, drug name, BG, row effective date and a five-decimal rate; it distinguishes weekly file applicability from individual row effective dates. It identifies NDC workbooks as the detailed source, with PDFs informational. These are publisher statements to test, not proof that every required vintage can be downloaded or joined correctly.

The BG dictionary includes a non-drug category. Do not convert every value other than generic to brand or infer that the source BG field is automatically the final vendor-classification authority. Preserve its vocabulary and route suitability to Phase 4/5.

## 3. Scope and retrieval budget

Expected workbook leads to verify once D-1 is resolved: 2026-05-26 (predecessor), then 2026-06-02, 06-09, 06-16, 06-23, 06-30, 07-07, 07-14, 07-21, 07-28, 08-04, 08-11, 08-18 and 08-25 (13 in-interval weekly lists). These are QA Lead source observations, not engineer proof. Inventory every lead; about 14 MB was reported for the set, but actual sizes govern the budget. Fetch and hash all 14 if bounds allow. Parse at least the predecessor, first, one middle and last. Full SUPPORTED capability additionally requires every listed workbook parsed under one documented layout, as defined below. Inventory all official entries that can cover the requested interval and its lower boundary. Bound actual downloads to 24 source files and 60 MiB total, with at most 120 HTTP requests including retries/metadata per campaign. Prefer the NDC workbooks and layout guide over duplicate informational PDFs. Store the exact budget used. If an official listing exposes more than this, preserve metadata and report which files remain uninspected. No broad historical crawl or invented archive URLs.

Source rights concern **use and publication**, not only transfer. RIGHTS_AND_PACKAGING.md must identify the publisher’s notice, page location and narrowly relevant exact wording with source reference. Record any applicable allowance/permission evidence without interpreting silence as approval. OPEN_DECISIONS.md must carry “permission to use AAC lists in a commercial product”, owner Director/Frank, with Coach supporting. Product use is never described as cleared by this discovery.

All downloaded AAC workbooks/PDFs must live in a dedicated scratch directory **outside the repository working tree**. Validate its resolved path is outside the Git worktree before retrieval. An ignored repo subdirectory is insufficient. No AAC raw files or reproduced price rows enter a report/handoff ZIP, even if the repo becomes private. Package source URLs, hashes, metadata, aggregate counts, synthetic fixtures and methods only. Public access, an internal read-only plan and the Director’s scope choice do not themselves supply publisher permission.

## 4. Engineer runbook

1. Verify this module/review revision and environment boundaries. List names only if checking for env files. Create a module-local dependency environment if a parser is needed.
2. Reverify the official landing page and links. Record HTTP evidence and redirects. Use the published layout guide to anchor the observed workbook format. If a source cannot be reached, record that bounded failure; do not claim its history never existed.
3. Build `HISTORY_COVERAGE.csv` before claiming coverage: source URL, listed vintage, downloaded status/hash, stated applicable start/end, row-date availability, relationship to previous/next vintage, verification level and unresolved gap.
4. Inspect permitted workbooks as data, with macros/external-link execution disabled. Record sheet/header locations, observed types and parser configuration. Preserve NDC text including leading zeros. Distinguish row rate dates from vintage dates and workbook header applicability.
5. Write `FIELD_MAP.md`. Map raw NDC, BG, rate and date tokens to normalized observation fields. Record rate decimal-scale distribution without binary-float conversion. Do not assume Excel display format proves stored precision. Resolve machine representation against the published five-decimal contract; quarantine ambiguous cells.
6. Evaluate history semantics: effective start, file applicable interval, discontinued/removed entries, repeated rows, corrected vintages and duplicate conflicts. The published guide's descriptions may require reconciliation; report contradictions rather than silently choosing a production policy. Unknown units or non-drug labels remain explicit gaps.
7. Produce bounded synthetic date-selection examples tied to observed semantics. Cover exact applicability boundary, predecessor vintage at interval start, a row whose effective date predates its file, missing history, and a disappearance/termination scenario. Label real-supported versus synthetic-only behavior. Never select a future vintage merely because its row contains an old effective date. Missing historical lookup returns UNRESOLVED, not a current price.
8. Re-fetch one already inspected stable historical file within budget if access permits. Compare hashes and document same/different bytes. Do not overwrite earlier raw observations. A differing hash is a revision finding, not automatically a parser failure.
9. For each consecutive parsed pair, report counts only: NDCs added, NDCs removed, rates changed and unchanged. Define matching keys and treatment of duplicates, missing values and BG changes. Flag non-adjacent available vintages as gap comparisons, not week-over-week proof. For complete support, parse all 14 and compare the 13 adjacent pairs. No raw price rows reproduced. Record earliest listed vintage and signs of archive pruning. One observation cannot prove a rolling retention policy; distinguish documented policy, observed pruning and unconfirmed risk. If rolling/pruned, carry archive-loss risk to Phase 4.
10. Produce engineering evidence and receiving consequences. Keep unproved claims visible. Reuse scripts from a fresh extraction with no repo paths and run offline synthetic checks.

## 5. Topic-specific required outputs

- `HISTORY_COVERAGE.csv`: bounded inventory and explicit coverage gaps for the requested interval.
- `WEEKLY_CHANGE_COUNTS.csv`: adjacent vintage pairs, matching method, added/removed/changed/unchanged counts, duplicate treatment and gaps; no price rows.
- `ARCHIVE_RETENTION.md`: earliest listed vintage, search boundary, pruning evidence and Phase 4 risk.
- `OPEN_DECISIONS.md`: D-1 and commercial-use permission owner/status.
- `FIELD_MAP.md`: raw/normalized fields, NDC width, classification vocabulary, rate precision, unit evidence and date semantics.
- `DATE_SELECTION_EXAMPLES.md`: worked synthetic examples, assumptions and evidence references; independently written expected lookup outcomes.
- `RIGHTS_AND_PACKAGING.md`: applicable source notices, observed versus unconfirmed rights, which bytes may transfer and which must be re-fetched.
- `evidence/requests.csv`, allowed source hashes and parsing/precision summaries; raw source only under its retention/transfer terms.
- Synthetic parser/selection fixtures covering leading-zero NDC, duplicate/conflict, malformed row, missing date/rate and boundary/gap cases. These test discovery tooling, not the product engine.

## 6. Exit criteria (AAC)

A. Official source identity, landing links and layout documentation evidenced; broken/blocked alternatives recorded.
B. Coverage inventory explicitly answers the interval question, including lower-boundary predecessor. Listed, fetched, parsed and semantically supported are distinct states.
C. All 14 expected leads inventoried; every required list fetched and hashed if budget allows; at least predecessor, first, middle and last parsed; one explicit layout-consistency statement across all fetched files. Full SUPPORTED additionally requires every required workbook parsed. Listing metadata is not retrieval proof.
D. Rate precision, identifiers, BG, units and date semantics mapped, with unknowns exposed. No unverified current-price fallback.
E. Date-selection examples cover boundaries, future exclusion, removal and missing history, with independently stated expected outcomes. Source-supported and synthetic-only cases are separated.
F. Reproducible retrieval and offline synthetic checks supplied; checksum/provenance and observed parser results linked to findings.
G. Rights/retention findings govern packaging; no unsupported promise of redistribution or production use.
H. Adjacent parsed change counts and archive-depth/retention findings are delivered without reproduced price rows. Repository-independent handoff passes extraction, integrity and offline checks.

Capability definitions (A-6): SUPPORTED = every required weekly list 2026-05-26 through 2026-08-25 fetched, hashed and parsed under one documented layout, date semantics documented, no unresolved contradiction changing the selected rate on a date. PARTIAL = some requirements met, exact gaps named, including budgets, parse gaps or material date ambiguity. BLOCKED = required lists cannot be retrieved. D-1 remains a separate HOLD until answered; do not relabel permission pending as technical retrieval failure.

No passing outcome here certifies a complete production reference pipeline, vendor coverage, legal reimbursement policy or real-claim acceptance. PROTO-REFDATA must later test versioned loading and integrated as-of selection.

## Operating boundaries

Run in the existing Ubuntu VM and `~/NEXTJS/CYBER_PHARMA/cyph-v1-protos`, under this topic's `LABS/PROTOTYPES/` directory. Inspect applicable repo instructions and current status; preserve all existing work. The closed math module is reference material, not a target for edits. This discovery uses no PostgreSQL, SQLite, Supabase, product DB, frontend, Node app, cloud CLI, credentials, patient data or real claims. Do not run product entrypoints, source any repo/parent .env, inspect relocated .env.local or use stored cloud credentials. The math-only isolation waiver is not extended to this topic; no credentialed or hosted-service prototype work is authorized here. Public HTTPS source retrieval is the only network activity required.

Read-only means public GET/HEAD requests, not changes to remote records. Do not use provider forms, authenticate, request credentials, bypass access controls, contact third parties, or execute downloaded files/macros. Respect source access guidance; if blocked, capture status and bounded alternatives. Do not turn a challenge page or HTML error into a parsed dataset. No commits, pushes, remote/visibility changes, repo cleanup or deletion. Repository privacy will be handled separately before any commit.

Use small documented request/download budgets and retry at most three times with bounded backoff on transient errors. Record redirects and final URLs. Unknown hosts require verifying that a link comes from an official source; do not crawl broadly. No endless retries or bulk historical mirroring. If limits prevent proof, report PARTIAL with the exact limit and work remaining. Do not expand scope silently.

AAC-specific override: store raw downloads only in validated scratch outside the repository; never include AAC raw files or price rows in the handoff. Separate permitted aggregate metadata from raw artifacts. Ignore rules are not permission to store PHI. No PHI is allowed. Never use real pharmacy files to supply NDC examples. Use synthetic identifiers or public reference records only, subject to source rights.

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
- `evidence/`: allowed request logs, metadata, hashes and bounded observations. AAC-specific override: do not include raw workbooks/PDFs or reproduced source price rows; preserve only permitted metadata, counts, URLs and hashes.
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

## AAC packaging precedence

The topic-specific outside-repo/no-raw-file/no-price-row rules override any generic wording about permitted raw evidence elsewhere in this README. Any later change requires an explicit scope amendment supported by source-rights evidence. Current D-1 is unanswered.

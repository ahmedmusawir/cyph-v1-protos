📋 PLAN — PROTO-FUL-API (FUL-only execution, Director's order of 2026-12-07)

Authority: Director's pasted order + PUBLIC_PRICE_DISCOVERY_EXECUTION_PACK_v1_0.zip
(zip sha256 6756a68ffec0150241f5c6e6fa32e817f3334507310b7a7510a558802f8037fe; SHA256SUMS.txt 7/7 OK).
The order says to proceed without routine approval stops, so this plan is recorded and executed, not held.

1. Stage the pack under LABS/PROTOTYPES/ (FUL README active, AAC README as held documentation, pack docs preserved) — nothing existing is overwritten.
2. Write a stdlib-only Python fetcher with a hard budget ledger (120 requests, 20 files, 60 MiB), HEAD-before-GET, streaming cap, redirect log.
3. Resolve dataset/distribution/dictionary identity from official metadata endpoints (no full data.json unless needed).
4. Exercise the documented API: one GET, two pages + terminal page, filter, no-match, invalid query, repeat.
5. Find the four monthly publications (effective 2026-05-01 … 08-01) in official listings; size-check, download to scratch, hash, parse with Decimal.
6. Write SOURCE_REGISTER, API_CONTRACT_OBSERVED, HISTORY_COVERAGE, FIELD_MAP, DATE_SELECTION_EXAMPLES, RIGHTS_AND_PACKAGING, OPEN_DECISIONS, EVIDENCE, FINDINGS, ENGINEERING_REPORT; synthetic fixtures + offline checks.
7. Build PROTO_FUL_API_HANDOFF_REVIEW_CANDIDATE_v1_0.zip in ~/Downloads, extract outside the repo, verify hashes, run offline checks there.

FILES TO CREATE: everything under LABS/PROTOTYPES/PROTO-FUL-API/, LABS/PROTOTYPES/PROTO-AAC-HISTORY/README.md (held), LABS/PROTOTYPES/_SOURCE_PACKS/…, session/response/recovery entries.
FILES I WILL NOT TOUCH: PROTO-MATH-VECTORS (closed), the OwedBook import, root CHANGELOG.md, any env file, git state.
ASSUMPTIONS: stdlib Python 3.12 is enough (no installs); each redirect hop counts against the 120-request budget.
RISKS: historical monthly files may not be listed officially (would be a named gap); API may be current-snapshot only.

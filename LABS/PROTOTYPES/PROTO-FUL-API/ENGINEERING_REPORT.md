# ENGINEERING_REPORT — PROTO-FUL-API

Engineer: Claudy (Claude Code). Date: 2026-12-07. Authority: Director's FUL-only order of 2026-12-07; `README.md` v1.0; `REVIEW_CORRECTIONS_APPLIED.md`.
**Status: final handoff issue, revised under RW-3 of the QA Lead's verdict of 2026-12-07 (DISCOVERY ACCEPTED WITH REWORK). Issued for the QA Lead's closure check. No QA closure is claimed.**

Sections 1 to 8 describe the engineer's campaign and the review candidate as delivered, with the candidate label removed and later rulings noted in place. Section 9 records what happened after the review.

## 1. What actually ran

| Step | What | Result |
|---|---|---|
| Pack | Located `PUBLIC_PRICE_DISCOVERY_EXECUTION_PACK_v1_0.zip` in Downloads; sha256 `6756a68f…8037fe`; 8 files; `SHA256SUMS.txt` 7 of 7 OK | Preserved unchanged under `LABS/PROTOTYPES/_SOURCE_PACKS/` |
| Staging | FUL README copied to this module (sha256 `f5feaebb…e9920`, equal to the pack). AAC README staged as held documentation with a `HOLD.md` | Nothing existing was overwritten |
| Runbook 1 | Read-only boundaries confirmed; standard-library Python only, no install | done |
| Runbook 2 | Dataset, distribution, resource/version, dictionary resolved | seq 1–3, 7 |
| Runbook 3 | One documented GET returning FUL records | seq 10 |
| Runbook 4 | Two pages, terminal page, past-end page, repeat | seq 19–23 |
| Runbook 5 | Period filter and identifier filter, compared with local filter of the same month | seq 11–18, 24 |
| Runbook 6 | Size check, then five monthly publications; coverage table | seq 9, 29–34 |
| Runbook 7 | Field map | `FIELD_MAP.md` |
| Runbook 8 | Both June-boundary readings; 14 worked cases | `DATE_SELECTION_EXAMPLES.md` |
| Runbook 9 | No-match, two invalid queries, format probe | seq 25–28 |
| Runbook 10 | Repeat of one page and one monthly export | seq 23, 37 |
| Offline | 61 synthetic checks; negative control; evidence report 33 lines | all pass; see section 4 |

Live requests ran 2026-12-07 03:44:31Z–03:49:21Z from the Ubuntu VM.

## 2. Budget

| Limit | Allowed | Used |
|---|---|---|
| HTTP requests, including redirects and retries | 120 | 39 (38 GET, 1 HEAD; no retry, no redirect hop) |
| Downloaded resource files | 20 | 6 data files (five monthly exports and one repeat) |
| Bytes | 62,914,560 | 12,427,210 (11.85 MiB) |
| Page size | 25 rows or fewer | 5 and 25 on the row endpoint |

Counting notes, so nobody has to guess:

- The six counted files are the dataset exports. Thirty-one other bodies were saved (6 metadata responses, 19 API samples, three CMS pages, one PDF, two usa.gov pages); their bytes are in the byte total but they are not counted among the 20 "resource files". If the QA Lead counts every saved body, the figure is 37, which is over 20. I read "resource files" as dataset distributions; that reading is mine. **QA Lead's ruling (verdict): file cap accepted at 6.** She asks the Architect to reword the cap as "data files" in the AAC README.
- The monthly exports are whole months (about 19,000 rows each) through the documented download endpoint. The "25 rows or fewer" page size was applied to the paged row endpoint, not to the export. Retrieving the four publications was required by exit criterion H.
- The one over-budget file was refused before any body byte (seq 34, 231,221,243 bytes reported). The HEAD on the same URL (seq 9) reported no length, so the refusal happened on the GET's response headers.

## 3. Findings in brief

Full text in `FINDINGS.md`.

- API route: proposed **SUPPORTED** with five named caveats. File route: **BLOCKED within this campaign** by budget; no per-month official files exist to list.
- All four required publications and the predecessor retrieved complete.
- FUL is per product group, published per NDC; NDCs are hyphenated 5-4-2 and normalise to 11 digits by removing hyphens.
- No effective date in the data; publication dates exist only in the CMS listing table.
- Decimal formatting changes inside the required period.
- Unit crosswalk and Alabama timing are open and block integration, not retrieval.

## 4. Check results

| Check | Command | Result |
|---|---|---|
| Offline synthetic checks | `python3 -I scripts/offline_checks.py` | 61 passed, 0 failed, exit 0 |
| Negative control | `bash scripts/control_wrong_expectation.sh` | one expectation corrupted in a temporary copy; exit 1 with exactly one FAIL (S02); control OK |
| Evidence report | `python3 -I scripts/ful_evidence_report.py` | 33 check lines, 0 failed, exit 0; rebuilt byte for byte |
| Handoff extraction | ZIP extracted outside the repository; `run_offline.sh` started from `/` with an emptied environment | for the review candidate and again for this final issue; transcript of the final run in `PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0.HANDOFF_VERIFICATION.txt` beside the ZIP in Downloads (it cannot be inside the ZIP it verifies) |

The synthetic checks passed on their first run. That is why the negative control exists: it shows the comparison can fail.

## 5. Failures, slips and things that did not go to plan

- **HEAD gave no size.** The pre-download size check by HEAD returned no Content-Length for the catalog file. The safeguard that worked was the check on the GET response headers. For the API exports no length is reported at all, so they were streamed under a 12 MiB cap each; all completed below 2.1 MiB.
- **A capped probe was intended, a refusal happened.** I sent the catalog-file GET with a 1 MiB cap expecting a truncated, quarantined sample. The server reported its length, so the fetcher refused before reading. No partial file exists. The truncation and quarantine path of the fetcher was therefore **not exercised live**; it is covered only by reading the code.
- **Retry and redirect paths of the fetcher were not exercised live** either: no transient error and no HTTP redirect occurred. The usa.gov license URL redirects by HTML meta-refresh, which I followed by hand as a separate logged request (seq 38).
- **The live replay script was assembled afterwards** from the ledger and has not been run end to end. The QA Executor's independent replay (RW-1) re-fetched the five exports with his own fetch and matched every hash; the QA Lead records that this covers the gap. My script itself remains unrun end to end.
- **First profile compared rate strings** and showed zero unchanged rates between May and June. The cause was the source's change in zero-padding. The report compares numerically; this is recorded as a finding.
- `/about/api` returned only an application shell. Documentation was read from the OpenAPI document instead. That the page renders that document is inferred.
- A draft of `FINDINGS.md` said "about 97%" of rates change month to month; the report shows over 99%. Corrected before packaging.

## 6. Unsupported or untested claims

- API history before 2026: not queried.
- Page sizes above 25, operators other than `=`, the SQL endpoint, joins, groupings: documented, untested.
- Rate limits: unknown.
- Content of the 231 MB catalog file: unknown.
- Equality of today's API rows with what was published in April–July 2026: cannot be shown.
- Per-unit basis of `aca_ful`: INFERRED; corroborated from the data by the QA Lead, label unchanged.
- Fresh-machine run: not performed by the engineer. The offline checks ran on this VM only, from an extracted copy outside the repository. The QA Lead ran the suite on a third machine with Python 3.13 and it passed (section 9).
- Publisher authenticity beyond TLS to the official host names: not established by a checksum.

## 7. Boundaries kept

- No AAC request, file or parsing. `PROTO-AAC-HISTORY/README.md` is held documentation only.
- `PROTO-MATH-VECTORS` untouched: 354 files hashed before the work and compared after the documents were written: all 354 match and the file count is still 354.
- No database, frontend, Node, product package, cloud CLI, credential, login, form, `.env` file, patient data or real claim.
- Only GET and HEAD to `data.medicaid.gov`, `download.medicaid.gov`, `www.medicaid.gov` and `www.usa.gov`, each reached from an official page or metadata field. No URL was guessed from a filename pattern.
- No git command that changes anything. No file outside `LABS/PROTOTYPES/PROTO-FUL-API/`, `LABS/PROTOTYPES/PROTO-AAC-HISTORY/`, `LABS/PROTOTYPES/_SOURCE_PACKS/`, `agent_docs/`, `RECOVERY.md` and `~/Downloads` was created or changed.

## 8. Paths

| What | Path (relative to this module) |
|---|---|
| Contract | `README.md` |
| Findings | `FINDINGS.md` |
| Numbered evidence | `EVIDENCE.md` |
| Request ledger | `evidence/requests.csv` |
| Generated report | `evidence/reports/EVIDENCE_REPORT.md` |
| Source register | `SOURCE_REGISTER.csv` |
| API contract | `API_CONTRACT_OBSERVED.md` |
| Coverage | `HISTORY_COVERAGE.csv` |
| Field map | `FIELD_MAP.md` |
| Date examples | `DATE_SELECTION_EXAMPLES.md` |
| Rights | `RIGHTS_AND_PACKAGING.md` |
| Open decisions | `OPEN_DECISIONS.md` |
| Fixtures | `fixtures/` |
| Scripts | `scripts/` |
| Dependencies | `DEPENDENCIES.md` |
| QA records (verdict, replay review, QA Executor's replay) | `QA_RECORDS/` |
| Phase 4/5 transfer notes | `PHASE_4_5_TRANSFER.md` |
| Recount of the QA Lead's figures | `scripts/qa_figures_recount.py` |
| Scratch (not packaged) | `scratch/` |

## 9. After the QA review (RW-3)

| What | Result |
|---|---|
| QA Lead's verdict, 2026-12-07 | DISCOVERY ACCEPTED WITH REWORK. API: SUPPORTED for retrieval. Official file: BLOCKED within this campaign, by budget. Use in the math: not established |
| Third-machine offline run (QA Lead) | Own workspace, emptied environment, Python 3.13: 61 of 61, wrong expectation caught, evidence report rebuilt byte for byte |
| File cap | Accepted at 6 |
| RW-1 independent live replay (QA Executor) | MET. Five exports re-fetched from a clean directory; all five SHA-256 values match mine |
| QF-2 | August export fetched by the QA Executor; not a copy of July. Closed by the QA Lead as coincidence |
| RW-2 site terms (QA Executor) | NOT FOUND within the allowed hosts; limits in `RIGHTS_AND_PACKAGING.md` section 1a |
| QF-3 | `www.medicaid.gov` returned 403 three times to the QA Executor |
| OD-8 | Decided by the Director: raw extracts in the private final ZIP, out of the public repository |
| QF-1 | Recorded in `FINDINGS.md` and flagged in `PHASE_4_5_TRANSFER.md` as a correction to math-prototype finding A1; linked to OD-9 |

What I did for RW-3, on 2026-12-07:

- **No source request.** No HTTP request of any kind was sent. `evidence/requests.csv` is unchanged at 39 rows and `evidence/` is byte for byte what the review candidate held.
- Copied the three QA records into `QA_RECORDS/` unchanged and checked their hashes (listed in `QA_RECORDS/README.md`).
- Edited `FINDINGS.md`, `FIELD_MAP.md`, `PHASE_4_5_TRANSFER.md`, `RIGHTS_AND_PACKAGING.md`, `OPEN_DECISIONS.md`, `EVIDENCE.md`, `DEPENDENCIES.md`, `00_START_HERE.md`, `RESTORE_WITHOUT_REPOSITORY.md`, `QA_RECORDS/README.md` and this report.
- Added `scripts/qa_figures_recount.py`, an offline recount of the QA Lead's figures on the held extracts. It reproduces 42,370 and 54,568 for the unit-basis corroboration and 386, 352, 385, 431, 479 midpoint rows per month for QF-1. It is not part of `run_offline.sh`, so the documented checks are unchanged: 61 synthetic checks, one negative control, 33 report lines.
- Changed `scripts/build_handoff.sh` for the new package name and to leave the repository-only ignore file out of the ZIP. No other script, no fixture and no expectation was changed.
- Added `evidence/raw/.gitignore` in the repository working tree so the raw extracts cannot be staged.
- `PROTO-MATH-VECTORS` was not modified or re-run. The QF-1 correction is recorded here and in the transfer notes only.

Still open: Alabama implementation timing (OD-1), billed-unit mapping (OD-3), FUL rounding policy (OD-9). Not done by me: any run on a second machine; any end-to-end run of `scripts/live_campaign.sh`; any fetch of a terms page.

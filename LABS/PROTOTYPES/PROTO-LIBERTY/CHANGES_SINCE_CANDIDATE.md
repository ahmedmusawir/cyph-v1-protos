# CHANGES_SINCE_CANDIDATE — PROTO-LIBERTY (#7)

Every file changed or added since `PROTO_LIBERTY_HANDOFF_CANDIDATE_v1_0.zip` (SHA-256 `09c4673881a43aa3bd2c0147aa637d45a1e80190ff5ce4291a37b0efd49d4c07`). The list was made by comparing this tree with an extraction of that ZIP, file by file.

## Not changed

- The 414 files frozen on 2026-12-09 (`expected/FROZEN_BEFORE_IMPORTER_SHA256.txt`): every fixture and expected result of the first part, and the two scripts that write them.
- `CONTRACT.md` and the four earlier files in `QA_RECORDS/`.
- **Everything live:** `scripts/live/*`, `scripts/live_cleanup.sh`, `REQUEST_PLAN.md`, `LIBERTY_LIVE_FINDINGS.md`, `live_results/*`. All 20 files are byte-identical to the candidate's. RW-1 and RW-2 forced no change there: the Part C script calls the shared importer, which changed, and was rerun on invented pages (`evidence/run_2026-12-10_rework/live_dry_run_on_invented_pages.txt`).
- `scripts/plb/db.py`, `scripts/plb/feed_client.py`, `scripts/reset_schema.py`, `scripts/setup_admin.sh`, `scripts/local_cluster.sh`, `scripts/compare_campaigns.py`, both guard self-tests, `DEPENDENCIES.md`.

## Changed

| File | What changed | For |
|---|---|---|
| `sql/00_admin_setup.sql` | The owner role is made a member of the importer role, so that the functions can see when an importer session started. | RW-1 |
| `sql/10_schema.sql` | New table `plb.run_session` (no privilege for any caller). The simulated clock is one row per store. Length limits as table constraints on `claim` and `rejected_row`. | RW-1, RW-2 |
| `sql/20_functions.sql` | No advisory lock anywhere. Ownership from `plb.run_session`; order from a lock on the store's own row. `store_page` takes `json`, reads each row alone, rejects a bad row alone, applies the length limits, cuts raw text to 64 characters. New end reason "a database error stopped the run". New refusal `PLB08`. | RW-1, RW-2 |
| `scripts/plb/importer.py` | Sends the page as `json`. A database error is caught: the run is closed as incomplete, the status "database_error" is returned, only the error class is reported. New test hook `db_error@P`. | RW-2 |
| `scripts/import_run.py` | Exit code 12 for a database error, 13 for anything unexpected. Never a traceback. | RW-2 |
| `scripts/feed_sim.py` | The fixture marker `<NUL>` is sent as a NUL character. | RW-2 |
| `scripts/run_campaign.py` | After the first part, runs the rework stages, the attack checks a, b and c, the "by hand" checks and a second forbidden-value search. Three direct calls of `store_page` in the first part now cast the page to `json` (the expected results did not change). The probe's own closing call no longer stops the campaign if a planted defect let another session close the run. | RW-1 to RW-3 |
| `scripts/check_expectations.py` | Grades the rework part after the first part: 288 new checks, all named `rw/…`. Prints the two parts separately. The first part's code is unchanged. | all |
| `scripts/run_controls.py` | New controls 0R, 5, 6, 7 and 8. Control 3's planting text follows the new indentation. Controls 5 to 8 count as caught only if the campaign also ran to its end. | RW-1, RW-2 |
| `scripts/run_all.sh`, `scripts/verify_offline.sh` | Also check the rework's frozen list, rebuild its expected results, check the verdict's hash, rerun control 0R, and expect ten control verdicts. | all |
| `scripts/build_handoff.sh` | The ZIP's name. | |
| `00_START_HERE.md`, `ENGINEERING_REPORT.md`, `FINDINGS.md`, `FEED_ASSUMPTIONS.md`, `OPEN_DECISIONS.md`, `PHASE_5_TRANSFER.md`, `RESTORE_WITHOUT_REPOSITORY.md` | The rework: the new mechanism (report, sections 2a and 2b), the limits as assumptions, the restart limit stated plainly, QF-L4 to QF-L9 as known limits, readings OD-22 to OD-29, new totals, my mistakes 8 to 11. The first line of `FINDINGS.md` still says real Liberty verification is BLOCKED. | records |
| `QA_RECORDS_SHA256.txt` | One line added for the verdict. | |

## Added

| File | What it is |
|---|---|
| `QA_RECORDS/QA_LEAD_VERDICT_PROTO_LIBERTY_2026-12-10.md` | The verdict, unchanged (SHA-256 `2726c8d76660f1bf5ad1a4ab2434752a73beddb3309ec2d4485c1222ef44a4b7`). |
| `CHANGES_SINCE_CANDIDATE.md` | This file. |
| `fixtures/make_fixtures_rw.py`, `fixtures/stages_rw.tsv` | The rework's fixture script and its 17 stages (runs 64 to 80). |
| `fixtures/feed/g8_limits.tsv`, `g9_before.tsv`, `g9_after.tsv`, `g10_attack.tsv`, `g11_plain.tsv` | Five invented datasets. |
| `expected/make_expected_rw.sh` | The rework's expected results, by shell and awk. |
| `expected/rw/stage_64` to `stage_80` (16 folders, 128 files), `expected/rw/attacks.csv`, `expected/rw/importer_exits.csv` | The expected results themselves. Stage 78 has no folder: its run is read back after stage 79. |
| `expected/FROZEN_REWORK_BEFORE_IMPORTER_SHA256.txt` | Hashes of those 138 files, written 2026-12-10T05:57:15Z, before the reworked functions and importer existed. |
| `evidence/run_2026-12-10_rework/` | The official run of this package, with `live_dry_run_on_invented_pages.txt`. |
| `evidence/development_runs/run3_candidate_superseded/`, `run4_first_rework_campaign/` | The candidate's run summary and control log; the first rework campaign's check output and first control log. |

## Removed

| File | Why |
|---|---|
| `evidence/run_2026-12-10/` | The candidate's official run. It no longer matches the code. Its summary and control log are kept (see above); the whole run is in the candidate ZIP. |

## New totals

| | Candidate | Now |
|---|---|---|
| Checks per campaign | 804 | 1,092 (804 unchanged + 288 new) |
| Single values compared | 57,197 | 66,345 |
| Controls | 5 (0 to 4) | 10 (0 to 4, and new: 0R, 5, 6, 7, 8) |
| Stages | 48, and 5 trials | 48, 5 trials, and 17 rework stages |

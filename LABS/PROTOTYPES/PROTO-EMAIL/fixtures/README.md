# Fixtures

Everything here is synthetic. No pharmacy, patient, claim, PBM or mail-provider data.

| Path | What |
|---|---|
| `pharmacies.csv` | two synthetic pharmacies, each with its own Reply-To; one shared From address |
| `recipients.csv` | the recipients each pharmacy may send to. `billing@pbm-one.example` is on both lists on purpose |
| `reports.csv` | report identities and their owning pharmacy: one per scenario, plus 200 for the concurrency trials. Seven (`RPT-Q01` to `RPT-Q07`) were added for RW-1 |
| `reports/placeholder_report_v1.txt`, `_v2.txt` | placeholder report content, two versions. Each carries the marker `CANARY-REPORT-CONTENT-7f3a91`, which the suite searches for in every log and in the ledger (it must not be there) |
| `expected/*.csv` | the expected results: 327 checks in 15 files. The candidate's 279 (12 files) were written before the first run of the suite and have not been changed. RW-1 added 48: three new files (`status_faults.csv`, `simulator_status.csv`, `totals_rw1.csv`) and 7 rows appended to `histories.csv`. See `ENGINEERING_REPORT.md` sections 7 and 10 |
| `EXPECTED_CANDIDATE_SHA256.txt` | SHA-256 of the 12 expected files as they were in the candidate; `verify_offline.sh` step 4b compares |
| `FIXTURES_SHA256.txt` | SHA-256 of every file above |

All addresses use reserved test domains (`.example`, `.test`). The addresses used to prove that a real-looking recipient is refused (`billing@real-pbm-claims.com` and two look-alikes) appear only in `scripts/campaign.py` and are never queued.

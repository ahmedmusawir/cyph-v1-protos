# EVIDENCE — numbered claims

Every claim cites the request ledger `evidence/requests.csv` by `seq` and the saved body. Ledger paths read `scratch/…`; the curated copy of the same bytes is at `evidence/…` with the same sub-path (`scratch/api/a01…` → `evidence/api/a01…`). `scripts/ful_evidence_report.py` re-hashes every curated body against the SHA-256 logged at download time.

Campaign: 2026-12-07, 03:44:31Z to 03:49:21Z. Tool: `scripts/ful_fetch.py` 1.0 on Python 3.12.3. 39 requests (38 GET, 1 HEAD), 12,427,210 bytes, 6 data files.

| # | Claim | Label | Evidence |
|---|---|---|---|
| E-01 | The catalog lead resolves to dataset "ACA Federal Upper Limits", modified 2026-11-25T17:36:00+00:00, with exactly one distribution | OBSERVED | seq 1, `evidence/meta/dataset_item_refids.json` |
| E-02 | Dataset, distribution, source-resource/version and dictionary ids are four distinct values | OBSERVED | seq 1, 2 |
| E-03 | The dictionary has 14 fields, all strings, and no effective-date or publication-date field | OBSERVED | seq 2, `evidence/meta/data_dictionary.json` |
| E-04 | Catalog search for "federal upper limits" returns one dataset; there are no separate catalog entries per month | OBSERVED | seq 3, `evidence/meta/search_ful.json` |
| E-05 | CMS states FUL values are updated monthly, "effective on the first day of the month following the publication", and "States have up to 30 days after the effective date to implement" | DOCUMENTED | seq 4, `evidence/pages/pharmacy_pricing.html`; repeated on seq 6 |
| E-06 | The FUL listing table on the CMS page is filled from a JSON file named in the page's own settings | OBSERVED | seq 4 (settings key `nid_87386`, `remote_json`), seq 8 |
| E-07 | The listing has 129 rows, March 2016 to November 2026; every row links to a year/month filter of the one dataset; no row links to a file | OBSERVED | seq 8, `evidence/meta/ful_listing_table.json`; report section 2 |
| E-08 | Listing dates for March–August 2026 are 03-30, 04-28, 05-31, 06-30, 07-29, 08-27 | OBSERVED | seq 8; report section 2 |
| E-09 | Effective dates 2026-04-01 … 2026-09-01 for those publications | INFERRED | E-05 applied to E-08 |
| E-10 | 11 listing rows are dated in the month after their label; none in 2026 | OBSERVED | report section 2 |
| E-11 | The November 2026 listing row carries ID `d07eb137-…`, which the metastore answers with 404 | OBSERVED | seq 8, 35 |
| E-12 | `/about/api` returns an application shell without documentation text; the OpenAPI document at `/api/1` is titled "API Documentation" and lists the endpoints used | OBSERVED | seq 5, 7 |
| E-13 | A documented GET returns actual FUL records (5 rows, `count` 2,320,056) | OBSERVED | seq 10, `evidence/api/a01_basic_limit5.json` |
| E-14 | The API returns row counts for 2026 calc months 3, 4, 5, 6, 7, 8, 10, 11 | OBSERVED | seq 11–18 |
| E-15 | Paging with `limit`/`offset` and `sorts` gives ordered, non-overlapping pages, a short terminal page and an empty page past the end, all with HTTP 200 | OBSERVED | seq 19–22; report section 4 |
| E-16 | A repeated page is byte identical | OBSERVED | seq 19, 23 |
| E-17 | An identifier filter returns one row per calc month, equal to the local filter of each monthly export | OBSERVED | seq 24, 29–33; report section 4 |
| E-18 | No-match gives HTTP 200, empty results, count 0 | OBSERVED | seq 25 |
| E-19 | Invalid column gives HTTP 400 "Column not found."; `limit=0` gives HTTP 400 schema failure | OBSERVED | seq 26, 27 |
| E-20 | The API does not normalise NDCs: the unhyphenated form matches nothing | OBSERVED | seq 28 |
| E-21 | Five complete monthly exports were retrieved; each row count equals the API count | OBSERVED | seq 29–33 vs 11–15; report section 3 |
| E-22 | A repeat export of calc month 2026-04 is byte identical | OBSERVED | seq 30, 37 |
| E-23 | Every NDC in the five exports is hyphenated 5-4-2 and normalises to 11 digits without padding; no duplicate NDC within a month | OBSERVED | report section 3 |
| E-24 | Each product group has one FUL value and one unit type per month; no NDC changes group between consecutive months | OBSERVED | report section 3 |
| E-25 | Decimal places are fixed (6/6/3) in 2026-03 to 05 and variable in 2026-06 and 07 | OBSERVED | report section 3 |
| E-26 | The catalog distribution file reports no length on HEAD and 231,221,243 bytes on GET; the body was not read | OBSERVED | seq 9, 34 |
| E-27 | Dataset license field is `https://www.usa.gov/government-works`, which redirects to a general federal copyright page | OBSERVED | seq 1, 36, 38 |
| E-28 | The CMS guide lists the published data elements, the Y/N basis legend, NDC-11 inclusion and a commercial pricing compendium among inputs | DOCUMENTED | seq 39, `evidence/pages/ful_methodology_guide.txt` |
| E-29 | `aca_ful` is a price per one MDR unit | INFERRED (corroborated by the QA Lead, E-31) | E-28 method; not stated outright |
| E-30 | API history for 2016–2025 exists | INFERRED, UNTESTED | E-07 and the total in E-13 |

### Added after the QA review (no new request by the engineer)

These rows cite the QA records in `QA_RECORDS/`, not the engineer's ledger. Requests behind E-33 to E-36 were made by the QA Executor and are logged in `QA_RECORDS/QA_EXECUTOR_REPLAY/requests.csv`.

| # | Claim | Label | Evidence |
|---|---|---|---|
| E-31 | In all 42,370 rows flagged `N` the FUL equals 1.75 times the weighted average AMP; in all 54,568 rows flagged `Y` it is higher | OBSERVED by the QA Lead; recounted by the engineer | verdict, "Unit basis"; `scripts/qa_figures_recount.py` on `evidence/raw/` |
| E-32 | In each month 352 to 479 NDCs have a FUL on an exact five-decimal midpoint where half-to-even and half-away-from-zero differ (QF-1) | OBSERVED by the QA Lead; recounted by the engineer (386, 352, 385, 431, 479) | verdict, QF-1; `scripts/qa_figures_recount.py` |
| E-33 | An independent re-fetch of the five monthly exports about two hours later returned byte-identical files (RW-1 MET) | OBSERVED by the QA Executor | `QA_RECORDS/QA_EXECUTOR_REPLAY/REPLAY_REPORT.md`; hashes equal `HISTORY_COVERAGE.csv` |
| E-34 | The August 2026 export has 19,196 rows and is not a copy of July (QF-2) | OBSERVED by the QA Executor; rows not held here | same record; replay review |
| E-35 | No site terms page was found within the allowed hosts (RW-2) | NOT FOUND, search limited | same record; `RIGHTS_AND_PACKAGING.md` section 1a |
| E-36 | `www.medicaid.gov` answered an automated client with HTTP 403 three times on 2026-12-07 (QF-3); the engineer's client received 200 earlier that day | OBSERVED by the QA Executor; seq 4, 6, 8 for the 200s | same record |
| E-37 | The offline suite passes on a third machine with Python 3.13 | OBSERVED by the QA Lead | verdict, item 2 |

## Commands

Offline, no network (from the module or an extracted handoff):

```
bash scripts/run_offline.sh                 # integrity, 61 synthetic checks, negative control, report rebuild
python3 -I scripts/offline_checks.py        # synthetic checks only
python3 -I scripts/ful_evidence_report.py   # rebuild evidence/reports/EVIDENCE_REPORT.md
```

Live replay, needs internet and counts against a fresh budget: see the header of `scripts/live_campaign.sh`. Single requests:

```
python3 -I scripts/ful_fetch.py head URL
python3 -I scripts/ful_fetch.py get URL --save scratch/NAME [--cap BYTES] [--file]
python3 -I scripts/ful_api.py scratch/api/NAME.json "note" limit=25 offset=0 'conditions[0][property]=year' 'conditions[0][value]=2026' 'conditions[0][operator]=='
```

A replay will not reproduce the December bytes if CMS has loaded a new month: the catalog file name, the listing JSON name, `count` totals and `record_number` values change. The monthly exports for past calc months should hash the same unless the publisher has changed them; a different hash is itself a finding.

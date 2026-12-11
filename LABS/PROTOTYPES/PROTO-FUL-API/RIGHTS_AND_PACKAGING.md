# RIGHTS_AND_PACKAGING — FUL only

This record covers the FUL source only. **Nothing here says anything about AAC.** AAC is on hold under D-1; no AAC request was sent and no AAC byte is in this module or its handoff. No right is inferred from one source to the other.

I am an engineer recording what the publisher's pages and metadata say. This is not legal advice. **The packaging choice was decided by the Director on 2026-12-07 (OD-8): the five verified raw extracts are included in the private final ZIP and are kept out of the public repository.** Section 3 records the decision; section 1a records the site-terms search that preceded it and its limits.

## 1. What the source says

| Evidence | Wording / value | Label |
|---|---|---|
| Dataset metadata `license` (seq 1) | `https://www.usa.gov/government-works` | OBSERVED |
| Dataset metadata `accessLevel` (seq 1) | `public` | OBSERVED |
| Dataset metadata `publisher` (seq 1) | `data.medicaid.gov`; contact `Medicaid.gov@cms.hhs.gov` | OBSERVED |
| License URL (seq 36, 38) | Redirects by meta-refresh to `https://www.usa.gov/government-copyright`, a general page: U.S. government works are not subject to copyright protection in the United States; content on federal sites may include third-party material; "Check with the federal agency or program that manages the website"; no implied endorsement; no use of agency logos | OBSERVED |
| CMS pharmacy-pricing page (seq 4) | Disclaimer that the page "does not bind or obligate" CMS and does not modify statute or regulation. No reuse restriction and no reuse grant for FUL data found on the page | OBSERVED |
| CMS methodology guide (seq 39) | Lists "A National Drug Pricing Compendium" among the data sources used to calculate the FUL. Says individual AMPs are confidential and are not published | DOCUMENTED |
| Per-file terms inside the data | None. The CSV export carries no notice, header comment or terms row | OBSERVED |
| Separate terms-of-use document for data.medicaid.gov | Not looked for in the engineer's campaign. Searched afterwards by the QA Executor under RW-2: **NOT FOUND within the allowed hosts** (section 1a) | NOT FOUND (search limited) |

## 1a. Site-terms search (RW-2) and its limits

Run by the QA Executor on 2026-12-07 at the QA Lead's request, not by the engineer. Record: `QA_RECORDS/QA_EXECUTOR_REPLAY/REPLAY_REPORT.md` and its `requests.csv`; reviewed in `QA_RECORDS/QA_LEAD_REPLAY_REVIEW_PROTO_FUL_API_2026-12-07.md`.

**Result: NOT FOUND within the allowed hosts. No terms page was obtained, so none is in this package.**

| Time (UTC) | Link tried | Result |
|---|---|---|
| 05:45:29 | `https://data.medicaid.gov/` (data portal homepage) | HTTP 200; no terms page; the footer lists a CMS Privacy Policy on `www.cms.gov` |
| 05:46:07 | `https://www.medicaid.gov/` | HTTP 403 |
| 05:46:33 | `https://www.medicaid.gov/medicaid-and-chip-eligibility-operations-and-enrollment-snapshot` (linked in the portal metadata) | HTTP 403 |
| 05:47:03 | `https://www.medicaid.gov/` (retry) | HTTP 403 |
| 05:47:12 | `https://data.medicaid.gov/Enrollment/2019-12-Preliminary-applications-eligibility-deter/xd6e-bwuk/data` (canonical URL in the homepage metadata) | HTTP 404 |

Limits of this search, stated so nobody reads it as more than it is:

1. **Host allowlist.** The search was confined to the four hosts in the QA Lead's prompt. The only policy link found points to `www.cms.gov`, which the allowlist excluded. The QA Lead records that this limit was hers, not the QA Executor's. The `www.cms.gov` page was not fetched.
2. **Refusals.** `www.medicaid.gov` refused the QA Executor's client three times (QF-3), so that host was not actually searched.
3. **Five requests.** NOT FOUND means not found by these five requests. It does not mean no terms exist.
4. **The QA Lead's own reading is a lead, not package evidence.** She reports reading on 2026-12-07 that CMS's "Data Available to Everyone" page describes its public data products as freely available on its open data websites and names data.medicaid.gov among them; that CMS's page on data disclosures says public use files need no data use agreement, are not tracked by CMS, and can be accessed freely on data.cms.gov and data.medicaid.gov; and that the CMS web-policies page did not load for her. None of those pages is saved or hashed here, and the engineer did not fetch them.
5. **Still not found by anyone:** a sentence granting redistribution in those words, and anything on whether the descriptor columns carry third-party rights from the commercial compendium the methodology guide names.

The QA Lead states she is not a lawyer and gives no legal view. Neither does the engineer.

## 2. Per-file record (F-3)

| File | Route | Catalog license applied to it | Per-file terms found | Classification |
|---|---|---|---|---|
| `evidence/raw/ful_api_download_2026_03.csv` | API CSV export | usa.gov/government-works (dataset level) | none | transfer treated as permitted under the catalog label; see section 3 |
| `evidence/raw/ful_api_download_2026_04.csv` (+ `.seq037` repeat) | API CSV export | same | none | same |
| `evidence/raw/ful_api_download_2026_05.csv` | API CSV export | same | none | same |
| `evidence/raw/ful_api_download_2026_06.csv` | API CSV export | same | none | same |
| `evidence/raw/ful_api_download_2026_07.csv` | API CSV export | same | none | same |
| `aca-federal-upper-limits-11242026.csv` (catalog distribution, 231,221,243 bytes reported) | official file | same | not examined: body never read | **not held, not packaged** |
| `evidence/api/*.json`, `evidence/meta/*.json` | API / metadata | same (dataset) or site metadata | none | bounded samples and metadata; packaged |
| `evidence/pages/*.html`, `ful_methodology_guide.pdf` / `.txt` | CMS and usa.gov web pages | federal web pages; CMS disclaimer | none | packaged as provenance for quoted statements |

The license is a dataset-level catalog field. It was not found restated per file or per month. The same label is therefore recorded against each extract rather than a separate grant per file.

## 3. Packaging decision and its limits

- **Decision (OD-8), Director, 2026-12-07:** include the five verified raw CMS extracts in the private final ZIP; keep the raw files out of the public repository. This follows the QA Lead's recommendation in her replay review. "Verified" here means: each extract's SHA-256 was reproduced by the QA Executor's independent re-fetch (RW-1) and each was profiled independently by the QA Lead. The decision was given to the engineer as a pasted order in the session; the original message is not reproduced as a file.
- **How it is carried out:** the final ZIP is private and contains `evidence/raw/`. In the prototype repository's working tree, `evidence/raw/.gitignore` excludes every raw file from version control; that ignore file is not part of the ZIP. The engineer has run no git command that changes anything, so nothing has been committed. The ZIP must not be attached to, or unpacked into, anything public.
- **Included in the handoff:** the five monthly API extracts and the repeat (about 11.8 MiB), the API samples, metadata, pages and the request ledger. Reason: the catalog labels the dataset a U.S. government work with public access level, and offline replay of the parser profile needs the bytes.
- **Residual uncertainty, stated plainly:**
  1. The license is a label on a catalog record. No page fetched grants redistribution in so many words.
  2. The methodology guide names a commercial drug pricing compendium as an input. Whether any published column (for example the descriptors) carries third-party rights is not answered by any source fetched. The usa.gov page says to check with the agency.
  3. The prototype repository is public. Committing these files would publish them. The Director has decided they stay out of it.
  4. The site-terms search found nothing and was limited (section 1a).
- **Conservative alternative, not chosen:** delete `evidence/raw/` from the package. Everything else still stands: URLs, hashes and row counts are in `HISTORY_COVERAGE.csv` and `evidence/requests.csv`; an authorised recipient re-creates each file with one GET (`scripts/live_campaign.sh`). Check 4 of `run_offline.sh` would then fail for lack of input and must be reported as not run; checks 1–3 are unaffected.
- **Not included, and why:** the 231 MB catalog distribution (never downloaded, over budget); anything AAC (on hold); any pharmacy file, claim or patient data (none was used anywhere).
- No PHI exists in this module. The only non-synthetic NDC quoted in prose is `00002-3227-30`, taken from the public dataset as the first row of an API page.

## 4. Retention and availability

- The dataset is replaced monthly under a new file name (`…-11242026.csv`). Past URLs of the catalog file are not listed anywhere official and were not guessed.
- Whether CMS keeps earlier months unchanged in the API is not guaranteed by any statement found. The hashes here fix what was served on 2026-12-07 UTC; they do not prove what was published in April–July 2026.
- A checksum shows byte identity with what was received. It does not prove publisher authenticity or historical completeness. The metadata `checksum` field for the source file is `null`, so there is no publisher hash to compare against.
- Scratch downloads sit in `scratch/` with a local ignore file and are not part of the package. Curated copies are in `evidence/`.

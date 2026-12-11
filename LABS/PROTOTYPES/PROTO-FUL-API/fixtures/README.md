# Fixtures — all SYNTHETIC

Nothing in this directory was downloaded. Every identifier, ingredient name and
rate here is invented for parser and selection checks and must not be read as
source evidence. Labeler `99999` and the `00009-0003-01` token are made-up
values chosen to exercise leading zeros; they are not taken from any pharmacy
file or from the FUL dataset.

| Path | Purpose |
|---|---|
| `responses/ok_page.csv` | well-formed CSV in the observed export layout: mixed decimal scales, leading zeros |
| `responses/empty.csv` | zero-byte body |
| `responses/html_error.html` | HTML challenge/error page that must never be parsed as data |
| `responses/bad_header.csv` | a different dataset's header (guards against a NADAC-for-FUL mix-up) |
| `responses/truncated_row.csv` | body cut mid-row |
| `responses/bad_decimal.csv` | rate with a thousands separator |
| `responses/api_page1.json`, `api_page2_overlap.json` | two pages sharing one row (overlap detection) |
| `responses/api_page_duplicate.json` | same NDC twice in one page with different rates |
| `responses/api_error.json`, `api_nomatch.json`, `api_missing_fields.json` | error payload, empty result, incomplete record |
| `ndc_cases.csv` | B-1 normalisation cases with expected outcome |
| `decimal_cases.csv` | decimal-string cases with expected value and scale |
| `selection/publications.csv` | synthetic publications: four effective months, one corrected version, no April |
| `selection/claims.csv` | synthetic claim lines |
| `selection/expected.csv` | expected outcomes, worked by hand (see `DATE_SELECTION_EXAMPLES.md`), not produced by the code under test |

`lag_days` in the claims is an input, not a finding: Alabama FUL implementation
timing is OPEN (owner Director/Frank).

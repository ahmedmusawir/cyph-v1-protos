# API_CONTRACT_OBSERVED — data.medicaid.gov, ACA Federal Upper Limits

Campaign of 2026-12-07 (UTC 03:44–03:49). Every line cites `evidence/requests.csv` by `seq`.
Labels: **DOCUMENTED** (publisher statement), **OBSERVED** (this campaign), **INFERRED**, **UNTESTED**.

## 1. Identity

| Item | Value | Label |
|---|---|---|
| Dataset id | `ce4cf49b-a21b-5a53-bbc3-509414940847` ("ACA Federal Upper Limits") | OBSERVED seq 1 |
| Distribution id (datastore resource) | `cf99d589-628d-50e9-af73-f02a8a451dd9` | OBSERVED seq 1, echoed in every query response |
| Source resource id / version | `e60ec90b4a80c6094b27ac8151311094` / `1795628173` | OBSERVED seq 1 |
| Data dictionary id | `2e1dbc07-71ac-4672-87ba-9f81acee1865` | OBSERVED seq 2 |
| Dataset `modified` | `2026-11-25T17:36:00+00:00` | OBSERVED seq 1 |
| Distributions in the dataset | 1 (index `0`) | OBSERVED seq 1 |
| API specification | OpenAPI document at `https://data.medicaid.gov/api/1`, title "API Documentation", version "v1" | OBSERVED seq 7 |

The four ids are different things and are recorded separately. The catalog UUID is the dataset id; it is not the datastore resource id.

## 2. Endpoints used (all GET)

| Purpose | URL pattern | Documented in the OpenAPI document | Result |
|---|---|---|---|
| Dataset metadata | `/api/1/metastore/schemas/dataset/items/{identifier}?show-reference-ids` | yes | 200 JSON (seq 1); unknown id gives 404 JSON (seq 35) |
| Data dictionary | `/api/1/metastore/schemas/data-dictionary/items/{identifier}` | schema path yes | 200 JSON (seq 2) |
| Catalog search | `/api/1/search?fulltext=…&page-size=…` | yes | 200 JSON, `total` 1 (seq 3) |
| Row query | `/api/1/datastore/query/{datasetId}/{index}` | yes | 200 JSON (seq 10–25, 28); 400 JSON on invalid input (seq 26, 27) |
| CSV export | `/api/1/datastore/query/{datasetId}/{index}/download?format=csv` | yes | 200 `text/csv` (seq 29–33, 37) |

No POST, PUT, PATCH or DELETE was sent. The specification also lists write methods (imports, harvest, metastore POST/PUT/PATCH); they were not touched.

## 3. Query parameters

| Parameter | Documented | Observed behaviour |
|---|---|---|
| `limit` | integer, minimum 1 | Works (5, 25). `limit=0` gives 400 "JSON Schema validation failed … Number must be greater than or equal to 1" (seq 27). When omitted the echoed query shows `limit: 8000` (seq 11). A maximum is not stated in the specification; **the largest value sent was 25, so any larger page size is UNTESTED.** |
| `offset` | integer, default 0 | Works (0, 25, 19720, 19728). |
| `conditions[i][property|value|operator]` | condition objects, AND-combined | Works with operator `=` on `year`, `month`, `ndc`. Values compare as text. Other operators are DOCUMENTED but UNTESTED. |
| `sorts[i][property|order]` | sorting directives | Works: `ndc` `asc` gave ascending, contiguous pages. |
| `count` | boolean, default true | `count` is returned on every page, including the empty page. |
| `results` | boolean | `results=false` gives count only (seq 11–18). |
| `schema` | boolean, default true | `schema=false` drops the schema block. |
| `rowIds` | boolean, default false | `rowIds=true` adds `record_number` to each row. |
| `format` | `json` (default) or `csv` | `csv` used on the download endpoint only. |
| `keys`, `properties`, `groupings`, `joins`, `/api/1/datastore/sql` | documented | UNTESTED. |

Bracketed names were sent percent-encoded (`conditions%5B0%5D%5Bproperty%5D=year`); the official listing links use the unencoded form. Exact URLs are in `evidence/requests.csv`.

## 4. Response shapes

Row query, JSON object:

- `results`: array of objects keyed by column machine name. All values are JSON **strings**, including rates, package size, year and month.
- `count`: integer, total matches ignoring limit/offset.
- `schema`: per-resource field list (all `text`), unless `schema=false`.
- `query`: echo of the parsed query, including the distribution id.

Column machine names: `product_group`, `ingredient`, `strength`, `dosage`, `route`, `mdr_unit_type`, `weighted_average_of_amps`, `aca_ful`, `package_size`, `ndc`, `arated`, `multiplier_greater_than_175_percent_of_weighted_avg_of_amps`, `year`, `month` (+ `record_number` with `rowIds=true`).

The data dictionary names the seventh field `weighted_average_amps`; the datastore column and every response call it `weighted_average_of_amps`. A filter or sort must use the datastore name.

CSV export: header row with human titles (`"Product Group",Ingredient,…,Year,Month`), one row per record, no `record_number`, no Content-Length header, `text/csv; charset=utf-8`.

Errors: HTTP 400 or 404 with JSON `{"message": …, "status": …, "timestamp": …}` and, for schema failures, a `data` object. No HTML error page was met. The parser still rejects HTML (offline checks P10, P15).

## 5. Pagination (seq 19–23)

Filter `year=2026 AND month=4`, sort `ndc asc`, `limit=25`, `rowIds=true`.

| Request | Rows | `count` | Observation |
|---|---|---|---|
| offset 0 | 25 | 19728 | ascending |
| offset 25 | 25 | 19728 | no overlap with page 1; first key greater than page 1's last |
| offset 19720 | 8 | 19728 | terminal page holds `count − offset` rows |
| offset 19728 | 0 | 19728 | empty `results`, HTTP 200, not an error |
| offset 0 again | 25 | 19728 | byte identical to the first response |

Pages 1 and 2 equal the first 50 rows of the CSV export of the same filter and sort, and the terminal page equals its last 8 rows.

Limits of this proof:

- Two pages, a terminal page and one repeat were taken minutes apart. That shows consistent ordering at one moment; **it does not prove a stable full extract by offset paging from a dataset that is replaced monthly.** The specification offers no snapshot token.
- `ndc` was unique within each month examined, so `ndc asc` is a total order inside one month. Without an explicit sort the order is not documented.
- `record_number` values are not contiguous and not ordered by month (2026-10 rows carry numbers near 52,000 while 2026-04 rows are near 10,977,000). It is not a publication sequence and must not be used as one.
- A whole-month CSV export in one request avoids offset paging altogether and was byte identical on repeat (seq 30 vs 37).

## 6. Filters (seq 24, 25, 28)

- Period filter: `year` and `month` equality, as used by every link in the official listing table.
- Identifier filter: `ndc=00002-3227-30` with `year=2026` returned 11 rows, one for each calc month 1–11. The rows for months 3–7 equal the locally filtered rows of the five CSV exports (report section 4).
- The NDC must be given in the stored hyphenated 5-4-2 form. `ndc=00002322730` returned zero rows (seq 28). The API does not normalise identifiers.
- No-match: HTTP 200, `results: []`, `count: 0` (seq 25). An empty result is "no reference found"; it is not a zero rate.

## 7. History depth

- Total rows in the resource: 2,320,056 (seq 10).
- Counts returned for 2026 calc months 3, 4, 5, 6, 7, 8, 10 and 11; rows returned for one NDC in months 1–11.
- The listing table has 129 monthly rows from March 2016. **Only 2026 was queried. Availability of 2016–2025 through the API is INFERRED from the listing links and the total row count, not OBSERVED.**

## 8. Bounds respected

39 of 120 requests, 6 of 20 data files, 12,427,210 of 62,914,560 bytes. One second between API calls, two between exports. No retry was needed, no rate-limit response was received, and none was provoked. Rate limits are not stated in the specification and remain unknown.

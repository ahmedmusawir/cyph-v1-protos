# REQUEST_PLAN — Part B, live read-only discovery (PROTO-LIBERTY #7)

**Written:** 2026-12-09, before any live request.
**Governs:** `scripts/live/live_pull.py`. The script holds this plan as data and refuses anything outside it.
**No values appear here.** No host, no credential, no date taken from a response.

## 1. The one call

| Item | Value |
|---|---|
| Method | `GET` |
| Path template | `<base>/claims` |
| Parameter names | `StartDate`, `EndDate`, `PageSize`, `Page` |
| Sign-in | HTTP Basic (username, password) plus a `Customer` header: base64 of `NPI:location key` |
| Body | none |

**Where it comes from in Frank's code:**

- The call and its four parameters: `imports.py` lines 3046 to 3051.
- The date format sent (`YYYY-MM-DDTHH:MM:SS.000Z` and `.999Z`): `imports.py` lines 3038 and 3039.
- Page size 100, pages counted from 1: `imports.py` lines 3043 and 3044.
- The response is read as an object with a `Claims` list: `imports.py` line 3055.
- The last page is taken to be the first page shorter than the page size: `imports.py` lines 3057 and 3058.
- Basic sign-in: `liberty_client.py` line 55. The `Customer` header: lines 43, 44 and 56.
- `liberty_api_endpoints.csv` line 31 lists the same call with the same four parameters.

**Not used:** Frank's second call, `GET /prescription/{scriptNumber}/{refillNumber}` (`imports.py` line 3081). It is not the claims call, so it is outside the approval. See section 5.

## 2. The requests, in order

"The week" is the last full Monday-to-Sunday week before the day of the run, in UTC, sent in Frank's format.

| Step | Purpose | Window | PageSize | Page | Maximum count |
|---|---|---|---|---|---|
| S1 | Sign-in works; first look at the shape | the week | 5 | 1 | 1 |
| S2 | The same request again: same rows, same order? | the week | 5 | 1 | 1 |
| S3 | Paging: does page 2 follow page 1 without overlap or gap? | the week | 5 | 2 | 1 |
| S4 | The week, for Part C and for profiling | the week | 100 | 1, 2, 3 … until a page shorter than 100 | 28 |
| S5 | What a page past the end looks like | the week | 100 | one page after the last page read in S4 | 1 |
| S6 | Are the window ends inclusive? Start and End both set to the exact time of one row already received | one instant | 5 | 1 | 1 |
| S7 | Only if S6 returns no row: which end is exclusive (the instant with one second added to End; then with one second taken from Start) | two seconds | 5 | 1 | 2 |
| S8 | How far back history goes: one single-row probe | one calendar month, 24 months before the week | 1 | 1 | 1 |

**Maximum total: 36 requests.** The script's hard limit is 40.

- S5 is skipped if S4 already ended on an empty page.
- S6 and S7 are skipped if no row carries a time the script can use. The question is then reported as not tested.
- If S4 uses all 28 requests without reaching a short page, the week is reported as partly read.
- S6 and S7 send one real time from a response back to the service as a parameter. That value stays inside the script and the live folder. The ledger records the path template only.

## 3. Limits the script enforces

| Limit | How |
|---|---|
| GET only | Any other method is refused before a connection is made. |
| One host | The host is taken from the credentials file. Any other host is refused. Redirects are not followed. |
| HTTPS only | Plain HTTP is refused. Certificate checking is the Python default and is not switched off. |
| Planned path only | Only `<base>/claims` with the four parameter names above. |
| One store | One key-and-NPI pair, the one in the credentials file. No second pair is ever built. |
| 401, 403 or 429 | The script stops and writes a stop marker in the live folder. While the marker exists, no request is made. No retry, no variation. |
| Any other non-200 | The script stops that step and makes no retry. |
| Budget | A request counter is kept in the live folder across runs. Request 41 is refused. |
| Spacing | At least 2 seconds between requests. |
| Wrong pair | Not tested. Location binding is reported as not tested. |
| Credentials | Read only by the script. The file must be outside the repository, owned by the user and readable by no one else, or the script refuses. No value is printed, logged or put on a command line. |
| Output | Raw responses go to `~/.cache/cyph-protos/liberty-live/` only. The script prints step, status, size, row count and duration. Everything printed passes the leak check first. |

## 4. Check against the Director's conditions

The Director pre-approved this plan on 2026-12-09 on three conditions. Checked line by line:

| Condition | Plan | Meets it |
|---|---|---|
| Uses only the claims call that Frank's `imports.py` already uses | Every step S1 to S8 is `GET <base>/claims` with `StartDate`, `EndDate`, `PageSize`, `Page`, as `imports.py` lines 3046 to 3051. No other path. | Yes |
| GET only | Every step is GET. The client refuses other methods. | Yes |
| Read-only | No body is sent. | Yes |
| One store, one pair | One pair from the credentials file. | Yes |
| Stop on first 401 or 403; stop on 429 | Stop marker, no retry. | Yes |
| No wrong-pair test | None planned. | Yes |
| At most 40 requests | 36 planned; hard limit 40. | Yes |
| At least 2 seconds apart | Enforced by the script. | Yes |
| Small page sizes | 1, 5 and 100. 100 is the page size Frank's code already uses (`imports.py` line 3044). Nothing larger is sent. | Yes, on this reading |
| One recent closed week | S1 to S7 stay inside the last full week. | Yes |
| One single-row probe of an old date | S8: PageSize 1, one request. | Yes |
| Host, HTTPS, certificate checking, planned path | Section 3. | Yes |

**One reading to flag.** "Small page sizes" is not given a number. I read Frank's 100 as the ceiling. At a smaller size a full week would not fit in the budget, and Part C needs the week.

## 5. Outside the plan; not done without the Director

- **`GET /prescription/{scriptNumber}/{refillNumber}`.** Frank's code takes the drug code, the quantity and the patient's name from this call, not from `/claims`. It returns patient information and needs one request per fill. If Part B shows `/claims` lacks the drug code or the quantity, that is reported as a finding and the Director decides.
- Any parameter not in Frank's call, such as one to leave fields out. Trying one would be a guess against the live service.
- Page sizes above 100.
- A second store, or a deliberately wrong pair.

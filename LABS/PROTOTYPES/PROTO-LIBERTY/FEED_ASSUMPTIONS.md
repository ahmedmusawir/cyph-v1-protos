# FEED_ASSUMPTIONS — the simulated feed's rules (L-19)

**Every rule below is our assumption. None was observed live.** Part B (the live read-only test) did not reach the Liberty service: see `LIBERTY_LIVE_FINDINGS.md`. Each rule is marked **assumed**; none can be marked "observed live".

"From Frank's code" means the rule matches what Frank's existing importer does. That is a description of his code, not of Liberty.

| # | Rule in the simulated feed | Status | Basis |
|---|---|---|---|
| F-1 | One call: `GET /claims` with `StartDate`, `EndDate`, `PageSize`, `Page`. | Assumed | From Frank's code (`imports.py` lines 3046 to 3051) and his endpoint list |
| F-2 | Sign-in is HTTP Basic with one account shared by all stores, plus a `Customer` header: base64 of `NPI:location key`. | Assumed | From Frank's code (`liberty_client.py` lines 43, 44, 55, 56) |
| F-3 | The key-and-NPI pair is checked by the feed: an unknown or mismatched pair gets status 401. | Assumed | The QA Lead's review, section 2 |
| F-4 | The answer is an object with one list, `Claims`. | Assumed | From Frank's code (`imports.py` line 3055) |
| F-5 | Paging: `Page` counts from 1; each page holds `PageSize` rows. | Assumed | From Frank's code (lines 3043 to 3050) |
| F-6 | The last page is the first page with fewer rows than `PageSize`. A page past the end is an empty list. | Assumed | From Frank's code (lines 3057, 3058) |
| F-7 | Order: fill date, then claim identifier. The same request returns the same rows in the same order unless the data changed. | Assumed | Ours |
| F-8 | The window filters on the fill date. Both ends are included. | Assumed | Ours. Frank's code does not show which date Liberty filters on |
| F-9 | Each row carries the five fields the importer needs: `claim_id`, `fill_date`, `drug_code`, `quantity`, `paid`. | Assumed | Contract section 4. **Frank's code suggests otherwise for real Liberty:** it takes the drug code and the quantity from a second call, `GET /prescription/{scriptNumber}/{refillNumber}`, not from `/claims` |
| F-10 | The claim identifier arrives as one text value shaped like `2112702-00`. | Assumed | Contract section 4. Frank's code builds it from two numbers, `ScriptNumber` and `RefillNumber`, and writes the refill without a leading zero |
| F-11 | The fill date arrives as a calendar date, `YYYY-MM-DD`, with no time and no zone. | Assumed | Ours. Frank's code reads a date-and-time, `DateSubmitted`, and cuts it to a date in UTC |
| F-12 | Each row carries a last-changed marker, `last_changed`, a UTC time ending in `Z`. A correction arrives as the same claim identifier with new values and a newer marker. | Assumed | Addendum 01, Q1. **If Liberty supplies no such marker, the old-versus-new rule cannot be used as built and the product needs another** |
| F-13 | Each row names its location in `location_npi`. | Assumed | Addendum 01, Q3. Frank's code reads no location from a claim row |
| F-14 | A claim that is reversed or deleted simply stops appearing. | Assumed | Unknown; the importer deletes nothing (L-8) |
| F-15 | Quantity and paid arrive as JSON numbers; the importer keeps them as written, never as floating point. | Assumed | Ours |
| F-16 | The feed can fail on a page (status 500), can send a page cut short, and can change between two page requests. | Assumed | Contract L-10, L-11 |
| F-17 | No rate limit. | Assumed | Unknown |

## Length limits (rework RW-2)

**These limits are our assumption.** Nothing about Liberty's real field lengths is known. They exist so that no value can be stored at unlimited length, and they must be set again once real data has been seen.

| Field | Limit | A longer value |
|---|---|---|
| Claim identifier | 64 characters | Row rejected: "claim identifier is longer than 64 characters". The identifier column of the rejected row is left empty. |
| Drug code | 32 characters | Row rejected: "drug code is longer than 32 characters" |
| Quantity, as written | 20 characters | Row rejected: "quantity is longer than 20 characters" |
| Paid amount, as written | 16 characters | Row rejected: "paid amount is longer than 16 characters". The largest amount that fits is 9,999,999,999,999.99. |
| Raw text kept with any rejected row | 64 characters | Only the first 64 characters are kept. |

- The length is checked straight after "missing" and before any other check of that field. A quantity that is both negative and too long is reported as too long.
- The fill date and the last-changed marker have a fixed shape, so they need no limit of their own. The raw text of a bad one is cut to 64 characters like any other.
- Lengths are counted in characters. The tests use plain ASCII values only.
- The claim table and the rejected list enforce the same limits as table constraints.

**A row with a NUL character** (or any other text the database cannot hold) in one of the seven named fields is rejected alone, with the reason "row holds a value that cannot be stored as text". Nothing of it is kept: no identifier, no field name, no raw text. Its location cannot be read, so it takes no part in the location check (see `OPEN_DECISIONS.md`, OD-22). A NUL in a field that is not ours never passes the importer's door.

**No shape is required** of a claim identifier or a drug code beyond the length. Free text within the limit is still stored as sent, and up to 64 characters of a rejected value are kept (OD-24).

## The rule for old and new (L-7)

A row is applied only if its last-changed marker is newer than the stored one.

- **Same marker, same content:** unchanged; no history entry.
- **Same marker, different content:** not applied; the row goes to the rejected list with the reason "same last-changed marker, different content".
- **Older marker:** not applied; counted as unchanged, and also in the run's `stale` count.
- **Newer marker:** applied, with the earlier version kept in the history. This holds even when the new values equal an earlier version (tested in stage 10).
- **No marker, or a marker that is not a UTC time:** rejected with a reason.

## Window ends (L-5)

Both ends are included. A claim filled on the window's last day is imported; one filled the next day is not (stage 5, claims `3300005-00` and `3300006-00`).

## How the importer knows it reached the last page (L-13)

It takes the first page with fewer rows than the page size as the last page (F-6). Two consequences:

- When the number of rows is an exact multiple of the page size, one more request is made and returns an empty page (stage 6).
- **A page that arrives short for another reason would be taken as the end.** A page cut off in transit is caught, because it is not valid JSON (L-10 d). A page the service itself shortened would not be. Only a total count from the service would settle this; whether Liberty gives one is unknown.

## The simulated feed's test controls

`POST /_control` tells the simulated feed which dataset to serve and which one-time fault to produce. It exists only for the tests and is not part of the assumed Liberty service. The importer never calls it.

## Where the feed listens

On the literal address `127.0.0.1`, on a port the system chooses. The importer refuses any address that is not `http://127.0.0.1:PORT`, including a host name such as `localhost`, before any connection (`evidence/…/actual/address_check.txt`).

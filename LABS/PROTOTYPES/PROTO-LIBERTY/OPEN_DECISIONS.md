# OPEN_DECISIONS — PROTO-LIBERTY (#7)

Nothing here is decided by this prototype. Each item says who decides.

## For the Director

| ID | Decision | Why it is open |
|---|---|---|
| OD-1 | **Part B could not reach Liberty.** Decide how the live test gets a route: ask Liberty or Frank whether the service only accepts listed source addresses, or run the test from a machine that is already allowed. | From this VM the host name resolves, but the connection to port 443 times out. No sign-in was attempted. See `LIBERTY_LIVE_FINDINGS.md`. |
| OD-2 | Whether the live test may also use `GET /prescription/{scriptNumber}/{refillNumber}`. | Frank's code takes the drug code, the quantity and the patient's name from that call, not from `/claims`. It returns patient information and costs one request per fill. It is outside the approved plan. |
| OD-3 | Whether our agreement with Liberty and with Frank's pharmacies covers the pull. | Recorded as open in Addendum 02, section 9. |
| OD-4 | When to run `scripts/live_cleanup.sh`. | It removes the live folder and the live database. I have not run it. The live folder currently holds one empty response, a ledger with one line, and logs. |
| OD-5 | The name of the key line in the credentials file. | The file names it `LIBERTY_CUSTOMER`; the order says `LIBERTY_CUSTOMER_KEY`. On your instruction the scripts accept either as the raw location key. |

## Business rules awaiting real data and Frank (Addendum 01, Q5)

Real feeds may carry reversals as negatives. Today's rules are placeholders.

| ID | Rule as built | Open question |
|---|---|---|
| OD-6 | A negative paid amount is rejected, with the reason "negative paid amount". | Does Liberty send reversals or clawbacks as negative payments? |
| OD-7 | A negative quantity is rejected, with the reason "negative quantity". | Does Liberty send returns to stock as negative quantities? |
| OD-8 | A zero quantity is stored. | Is a zero-quantity claim meaningful, or an error? |
| OD-9 | A zero paid amount is stored. | Same question for a zero payment. |

## Kept pages (Addendum 01, Q6)

| ID | As built | Open question |
|---|---|---|
| OD-10 | No copy of any page is kept. Only a fingerprint over the five accepted fields of each claim is stored. | Whether raw pages may ever be kept is undecided. **What is lost by not keeping them: a past import cannot be re-examined from our side.** If a stored value is later disputed, we can show our history of versions, not what Liberty sent. |

## My readings where the contract and addenda are silent (for the QA Lead to confirm)

| ID | Reading |
|---|---|
| OD-11 | A row with a newer marker and the same content as the stored claim is applied as an update, with a history entry. The stored marker has to move forward, or a later old row could not be told from a new one. |
| OD-12 | A row older than the stored claim is counted as `unchanged`, and also in a separate `stale` count on the run. The sum of L-9 therefore still has four parts. |
| OD-13 | A paid amount with more than two decimals is rejected, not rounded. A paid amount with one decimal (`45.5`) is accepted as 4550 cents. |
| OD-14 | Unknown field names on a page refused for location are not recorded. Addendum 01 says nothing at all is kept from such a page. |
| OD-15 | A restart is asked for explicitly (`--resume`). A run without it starts at page 1. A restart resumes only a run for the same store and the same window. |
| OD-16 | Storing a page and recording its progress are two separate steps, as L-10 (b) describes. In the product they could be one transaction, which would remove failure (b) altogether. See `PHASE_5_TRANSFER.md`. |
| OD-17 | A run left "running" by a killed importer is marked incomplete when the next run for that store opens, not before. Until then its record says "running", never "succeeded". |
| OD-18 | Besides the key-and-NPI pair, an NPI alone and a key alone must also be unique across stores. |
| OD-19 | A session may have one open run at a time, and only the session that opened a run can write to it. This goes beyond Addendum 01, Q4. |
| OD-20 | "Small page sizes" in Addendum 02 is read as at most 100, the size Frank's code uses (`REQUEST_PLAN.md`, section 4). |
| OD-21 | The run's status for a refused location is the word `refused_location`. |

## Readings made in the rework of 2026-12-10 (for the QA Lead to confirm)

| ID | Reading |
|---|---|
| OD-22 | A row that cannot be read (a NUL character, for example) takes no part in the page's location check. L-15 says a row naming "another location or none" refuses the whole page; RW-2 says one bad row must not stop a page. A row that cannot be read would otherwise stop its page at every restart. Nothing of such a row is stored. |
| OD-23 | The limits: claim identifier 64 characters, drug code 32, quantity 20, paid amount 16, raw text 64. All are my choice, stated as assumptions in `FEED_ASSUMPTIONS.md`. |
| OD-24 | No shape rule was added for the claim identifier or the drug code. The verdict notes that free text in those fields is a path for patient text into storage; the rework order asks for length limits only. Within the limits that path is narrower, not closed: up to 64 characters are stored, or kept as raw text of a rejected row. A shape rule needs real data. |
| OD-25 | `store_page` now takes the page as `json`, not `jsonb`. A page with a NUL in it cannot be made into `jsonb` at all, so the function could never have seen it. A direct caller must pass `'…'::json`. The suite's own direct calls were changed to match; no expected result changed. |
| OD-26 | The simulated clock is now one per store, so that one store's work never waits on another's. Times in the outcome files therefore differ from the candidate's. Times are not part of any expected result; they are compared between the two campaigns only. |
| OD-27 | The owner role is made a member of the importer role, in the one-time bootstrap. PostgreSQL shows a session's start time only to a member of that session's role, and the functions (which run as the owner) need it to name the session. The importer role has no table privilege, so the owner gains nothing else. A server set up with the candidate's bootstrap must run `setup_admin.sh` again. |
| OD-28 | A new end reason for a run, "a database error stopped the run", and a new importer exit code, 12. |
| OD-29 | A test hook, `--fault db_error@P`, makes the importer send a page number the database refuses. It exists to show the importer's behaviour on a database error, since no row can cause one any more. |

## Kept open by the contract (section 6), unchanged

Everything about real Liberty. The real claim key. How corrections and reversals really arrive. Negative quantities and payments. Whether raw pages may be kept at all. Scheduling of pulls. The other pharmacy systems.

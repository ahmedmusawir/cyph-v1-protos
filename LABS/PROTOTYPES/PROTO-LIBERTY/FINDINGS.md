**Real Liberty verification: BLOCKED.** A live read-only test was approved and attempted (Part B). The Liberty service could not be reached from the build VM, and no sign-in was attempted. Nothing here verifies anything about Liberty.

# FINDINGS — PROTO-LIBERTY (#7), local import rehearsal

This is the replacement for the candidate of 2026-12-10, reworked on the QA Lead's verdict of the same day (`QA_RECORDS/QA_LEAD_VERDICT_PROTO_LIBERTY_2026-12-10.md`): Part A accepted with rework, Parts B and C blocked before sign-in. Closure of Part A is hers.

## 0. What the rework changed

| Item | Finding | What is true now, on invented data |
|---|---|---|
| RW-1 | QF-L1: a run could be written to by any session that took its lock by hand | No lock that a caller can take decides anything. A run can be written to only by the database session that opened it with the store's pair. The QA Lead's three attacks are graded, as the importer and as a reader, and all are refused or without effect. |
| RW-2 | QF-L2: one bad row could stop a store's import for good | A row that cannot be stored is rejected alone, with a named reason; the other rows of its page are stored; the count identity holds; a restart finishes. Length limits apply. The importer ends with a status, never a traceback. |
| RW-3 | QF-L3: a restart can skip a claim and still say "succeeded" | **Not fixed, and not fixable while the feed is read by page number.** Now tested and stated: see section 2a. |

The 804 checks of the candidate are unchanged and still pass. None of the 414 files frozen on 2026-12-09 was changed. The rework adds 288 checks beside them, with their own fixtures and their own independently written expected results (`expected/rw/`), frozen before the reworked importer ran.

## 1. What was shown, on invented data

Our importer, run against a simulated feed with two invented pharmacies, stored what an independent calculation said it should, at every one of 48 stages, after five two-at-once trials, and at every one of the 17 rework stages.

- **Suite:** 1,092 named checks per campaign (the candidate's 804, unchanged, and 288 new), holding 66,345 single value comparisons. Two campaigns from an empty database both passed, and their outcome files are identical.
- **Controls:** two wrong expectations and eight planted defects each failed the suite on the checks named for them. The four planted for the rework (ownership check removed; ownership checked for the session but not the run; a hand-takeable lock put back; a length limit removed) also ran to their end without a crash.
- **Graded from stored data:** every claim, history, run and rejected-row check compares rows read back from the database by each store's own reader role.

| Contract point | What the evidence shows |
|---|---|
| L-1, L-2 | The same identifier in two stores is two claims (`2112702-00`, `0012345-00`). `-00` and `-01` are separate. Leading zeros and case are kept (`0012345-00`, `rx77-00` beside `RX77-00`). |
| L-3 | Drug code `00093015001` stored as text. Quantity `0.125` and `2.5` exact. Paid `1234567.89` stored as 123,456,789 cents. A fill date on the last day of the month with a marker at 23:30 stays on that day. |
| L-4 | A replay leaves every claim, fingerprint and last-updated value as it was, adds no history, and the run records every row as unchanged. |
| L-5 | An overlapping window adds only the new claims. Both window ends are included (an assumption). |
| L-6, L-7 | A corrected paid amount, and separately a corrected quantity and drug code, are stored, with the earlier version in the history naming the run. The first version served again changes nothing. A real change back with a newer marker is applied. |
| L-8 | A claim that disappears from the feed stays stored. No delete exists. |
| L-9 | Eleven kinds of bad row go to the rejected list with a reason. received = inserted + updated + unchanged + rejected holds for every run, and is also a database constraint. |
| L-10 | All four failures, for both stores: after restart the stored claims equal the expected set, each once. |
| L-11 | A claim appearing between two page requests: after the run nothing is doubled; after one further run nothing is missing. |
| L-12 | A page is one transaction. A page killed before commit leaves nothing; a page with one wrong location stores nothing. |
| L-13 | Every run has a record. A killed, failed or refused run is never "succeeded". |
| L-14 | Five trials. In each, two runs for store A and one for store B started together and ended with the expected set. |
| L-15 | The store comes from the key-and-NPI pair held on our side. A page with one row of another location, or of none, is refused whole. A restart asks for the refused page again. A repeated pair cannot be configured. |
| L-16, L-17 | 183 isolation and privilege checks: each reader sees zero rows of the other store in all four tables; every write by a reader or the importer on every table is refused; the stored data is identical afterwards. |
| L-18 | Three invented patient-like values, one value hidden in a field name, and six claim identifiers from refused pages are found nowhere: not in any table, outcome file, importer log, feed log or the server log. |
| L-19 | `FEED_ASSUMPTIONS.md`. Eight non-local addresses are refused before any connection. |
| RW-1 a | Store B's importer is killed and leaves its run open. A new importer session takes the old lock by hand and tries to store a forged claim, record progress and close the run: refused three times (`PLB02`). The same as each reader: refused for lack of privilege. The forged claim is found nowhere. |
| RW-1 b | The same three attempts from a session holding its own open run for store A: refused three times. Its own run still works. |
| RW-1 c | An importer session holds every lock it can take by hand (among them the next run number's and store B's) and an uncommitted page for store A. Store B's restart starts, marks the dead run incomplete, and succeeds. The same with a reader holding the locks and an open transaction on the claim table. |
| RW-1, by hand | The importer and both readers cannot read or write the table that records run ownership, call the two functions that decide it, lock the store table, lock the claim table against writers, or lock claim rows: 21 refusals. |
| RW-2 | On one page each: a paid amount of 20 digits, a paid amount one step past what the database can count in cents, a quantity of 200 digits, a claim identifier of 65 characters, a drug code of 33, and NUL characters in a drug code and in a claim identifier. Each is rejected alone; the good rows beside them are stored. Values exactly at each limit are stored. Raw text is cut to 64 characters; the full over-long values and their ends are found nowhere. |
| RW-2 restart | Store B's importer is killed inside the page that holds the NUL row; the restart finishes the import. A database error at page 2 (a test hook) ends the importer with exit code 12 and the run as "incomplete"; the restart finishes. No import ended in a traceback. |

## 2. What was not shown

- **Nothing about Liberty.** Every feed rule is our assumption (`FEED_ASSUMPTIONS.md`).
- **Part B is BLOCKED and Part C did not run.** See `LIBERTY_LIVE_FINDINGS.md`. The Part B and Part C scripts were exercised only on invented pages.
- **The old-versus-new rule depends on a last-changed marker** that Liberty may not supply.
- **A feed that drops a row between two page requests of one run** was not tested; only a row that appears was, and (in the rework) a row dropped before a restart. A dropped row shifts later rows back, so one row can be skipped in that run. The next full run would pick it up.
- **Whether the two store-A runs truly overlapped** in each trial depends on timing. The count is in `evidence/…/campaign_*/trials_overlap_not_compared.csv` and is not graded.
- **Speed and volume** were not measured. Pages are 1 to 3 rows.

## 2a. "Succeeded" on a restarted run does not prove that nothing was skipped (RW-3)

- **The test** (rework stages 70 to 75, both stores). Nine claims, pages of three. The import is killed during page 3, so six claims are stored. The first claim then leaves the feed. The restart begins at page 3, receives two claims, and closes as **succeeded**. Eight of the nine claims are stored; the seventh is missing. The next full run stores it.
- **Why.** A restart asks for pages by number. When a claim on an earlier page leaves the feed, every later claim moves up one place, and the one that moves back across the restart point is never asked for. The importer cannot see this: it has no total and no stable position to check against.
- **What it means.** "Succeeded" on a restarted run means "reached the end of what the feed served". It does not mean "every claim in the window was seen".
- **What the product must do** is in `PHASE_5_TRANSFER.md`: one more full pass after any restart, overlapping windows, and a total or a cursor from Liberty if one exists.

## 2b. Known limits from the QA Lead's verdict (no rework; carried to Phase 5)

| Id | Limit |
|---|---|
| QF-L4 | A wrong last-changed marker far in the future (year 9999) is accepted. After that, no honest correction of that claim is applied. A marker of `24:00:00` is accepted as the start of the next day. |
| QF-L5 | The server log can hold small pieces of row data in error context lines, and the key and NPI in a duplicate-store error. Statement text is kept out. In Part C the log is written inside the live folder. |
| QF-L6 | Run, history and rejected-row numbers are shared across stores. A reader can see the gaps in its own numbers and infer that the other store was active. |
| QF-L7 | From Frank's code, not from Liberty: no last-changed marker is used; one fill can have several claim rows; the drug code and the quantity come from a second call that also returns the patient's name; the date is cut in UTC. Each undercuts an assumption of this rehearsal. |
| QF-L8 | Rejecting negative paid amounts may reject real reversals. The dry run on invented pages rejected 22 of 233 rows for this reason. Unknown for real data. |
| QF-L9 | "A closed run can be written again" was reachable only through the hand-taken lock of QF-L1. RW-1 removes that path; a closed run is refused by its status as before. |

## 3. L-24: isolation here is not isolation in the product

The read barrier is PostgreSQL row-level security in a local database, keyed to a database role per store. The hosted product has its own sign-in and its own database rules. **Nothing here shows that the product isolates stores.** What carries over is the design, not the proof.

Roles that can bypass the barrier: the server superuser (the OS user who initialised the private server) and `cyph_plb_owner`, which owns the tables. The suite uses the owner once, to install the schema, and never the superuser. Every import, read-back and check runs as the importer or a reader (`roles_used.tsv`, graded).

A limit, as Addendum 01 records: an importer holding both pairs can import for both stores. That is its job. What is shown is that it cannot cross stores within a run and cannot choose the store by assertion.

## 4. L-20: what needs approved Liberty access

For each: what we assumed, and the one question that settles it. None was answered by Part B.

| # | Item | What we assumed | The question |
|---|---|---|---|
| 1 | Authentication | Basic sign-in with a shared account, plus a `Customer` header: base64 of `NPI:key` | Does one planned request with the real credentials return status 200? |
| 2 | Location mapping | One key-and-NPI pair per location; the pair selects the location | Does a store's pair return that store's claims and only those? |
| 3 | Field meanings | The five fields exist and mean what their names say | Which `/claims` fields are the fill date, drug code, quantity and amount paid? |
| 4 | Stable identifiers | Prescription number plus refill number identifies a claim for ever | Can one prescription fill have more than one claim row, and does any number get reused? |
| 5 | Date filters | The window filters on the fill date; both ends included | Which date do `StartDate` and `EndDate` filter on, and is a row exactly on an end returned? |
| 6 | Pagination | Pages from 1; a short page is the last | Does Liberty give a total, and what does a page past the end return? |
| 7 | Available history | Unlimited | How far back does a request return claims? |
| 8 | Corrections | The same identifier with new values and a newer marker | When a claim is re-billed or adjusted, what changes in its row? |
| 9 | Access limits | The account may read every store it has a pair for | What may this account read, and is the source address restricted? |
| 10 | Rate limits | None | What limit applies, and how is it signalled? |
| 11 | Last-changed marker | Every row has one | Is there a field that changes whenever the claim changes? |
| 12 | Reversals | A reversed claim stops appearing | How does a reversed claim appear: a flag, a negative amount, a new row, or nothing? |
| 13 | Time zone of dates | The fill date is a plain calendar date | Are dates local to the pharmacy or UTC, and do they carry a zone? |
| 14 | Patient fields at the source | They arrive and we drop them | Can a caller ask Liberty to leave patient fields out? |
| 15 | Agreement | Not assumed; the Director decided to proceed | Does our agreement with Liberty, and with each pharmacy, cover pulling claims this way? |
| 16 | Issuing a location key | The customer gives it to us | How does a pharmacy issue, rotate and revoke a location key? |

## 5. Open, outside the verdict (contract section 6)

Everything about real Liberty. The real claim key. How corrections and reversals really arrive. Negative quantities and payments. Whether raw pages may be kept at all. Scheduling of pulls. The other pharmacy systems.

## 6. Decisions waiting

`OPEN_DECISIONS.md`. The one that matters most: **OD-1, how the live test gets a route to Liberty.**

# CONTRACT — PROTO-LIBERTY (#7) — Addendum 02: Director decisions and the live read-only test

**Date:** 2026-12-09
**Issued by:** the QA Lead, on the Director's instruction
**To:** the Engineer; copy to the Director
**Adds to:** `CONTRACT_PROTO_LIBERTY_v1_0.md` (`9fb743c8…ae9031`) and Addendum 01 (`53427a84…ac03c2c`). Both unchanged. Where this addendum differs from either, this addendum wins.

Package this file unchanged under `QA_RECORDS/`.

## 1. Director decisions recorded

The Director told the QA Lead on 2026-12-09: "everything approved", and "i need the live test also done on this prototype … it's staying in my local system and going no where".

| ID | Decision |
|---|---|
| D-L1 | **Approved.** A dedicated local PostgreSQL database for this prototype under the six isolation conditions. |
| Q7 | **Approved.** Same form as #4 and #6: a private throwaway server under `~/.cache/cyph-protos/liberty/`, its own loopback port, no sudo. The simulated feed is HTTP on the literal address 127.0.0.1 only. |
| D-L2 | **Approved.** A live, read-only test against the real Liberty service is part of this prototype. Real data may be held on the Director's VM. It must go nowhere else. |

**The build hold in the contract is still lifted only by the Director's own words to the Engineer.** This file records what he told the QA Lead; it does not replace that.

D-L2 is the Director's reassessment under isolation condition 6. It changes two contract boundaries, for Part B and Part C only: network access is allowed to the one Liberty host over HTTPS, and real data may exist in the one live folder named below. Everything else in the contract stands.

## 2. What "going nowhere" requires

The Engineer is an AI agent whose terminal output and file reads leave the VM. The handoff ZIP is sent to the QA Lead, who is also off the VM. So the Director's condition means:

- **Real values are handled only by scripts.** The Engineer never opens, prints, lists the contents of, searches inside, or summarises by reading any raw response, any file in the live folder, or the live database's rows.
- **Scripts print only what section 5 allows.** If a script would print anything else, that is a defect; fix the script before running it again.
- **Nothing real enters the repository, the ZIP, a chat message, a log outside the live folder, or an error message.**

## 3. The three parts and their order

| Part | What | Data |
|---|---|---|
| **A** | The local rehearsal, exactly as the contract and Addendum 01 define it | Invented only |
| **B** | Live read-only discovery against Liberty for one store | Real, in the live folder only |
| **C** | The real pages from Part B fed through our importer, locally | Real, in the live folder and a live database only |

Order: write the Part B request plan first and stop for approval (section 4). While waiting, build the parts of A that do not depend on the feed's shape: schema, roles, isolation, run records. After Part B runs, shape the simulated feed in Part A on what was observed, still with invented data, and mark every feed rule as **observed live** or **assumed**. Then Part C.

If Part B cannot run or fails, finish Part A on assumptions and report Part B as BLOCKED with the reason. Part A's acceptance does not depend on B or C.

## 4. Part B — before any live call

### What the Director provides, by hand

- **A credentials file** at `~/.config/cyph-liberty/liberty.env`, readable by him only, holding five values for **one** of Frank's stores: `LIBERTY_BASE_URL`, `LIBERTY_USERNAME`, `LIBERTY_PASSWORD`, `LIBERTY_CUSTOMER_KEY`, `LIBERTY_NPI`.
- If he has them: Frank's `liberty_client.py` and `liberty_api_endpoints.csv`, placed in `~/Downloads`. These describe the service. If either contains a secret, stop and tell the Director; do not copy it.

Known from the project record, to be confirmed live: HTTP Basic sign-in with the username and password, plus a `Customer` header formed from the NPI and the location key.

### Credential rules

- The Engineer never opens, prints, copies or searches the credentials file. Only the scripts read it.
- The scripts refuse to run if the file is inside the repository or readable by anyone but its owner.
- No credential value appears in output, logs, the request ledger, error text, or a command line.

### Gate B1 — the request plan

Write `REQUEST_PLAN.md`: every request you intend to make, as method, path template, parameter names, purpose and maximum count. No values. Then **stop**. Run no live request until the Director approves the plan in his own words.

### Limits on the live run

- **Read-only.** GET only. A guard in the client refuses every other method, every host but the one in the credentials file, plain HTTP, and any path not in the approved plan. Certificate checking stays on.
- **One store.** One key-and-NPI pair.
- **Sign-in failure stops everything.** These credentials are shared by every pharmacy on Frank's account. On the first 401 or 403, stop. Do not retry, do not vary the request. On a 429, stop.
- **Do not test a wrong key-and-NPI pair.** That is a deliberate failed sign-in. Record location binding as not tested.
- **Budget:** at most 40 requests in total, at least 2 seconds apart, small page sizes, one recent closed week of claims, and one single-row probe of an old date to learn how far history goes.

## 5. Part B — what may leave the live folder

**The live folder** is `~/.cache/cyph-protos/liberty-live/`, private to the Director's user, outside the repository. Raw responses are written there and nowhere else.

A profiling script reads the raw responses and writes `LIBERTY_LIVE_FINDINGS.md`. That report, and anything a script prints, may contain only:

- Field names, their types, how often each is empty, and counts.
- For fields **not** flagged below: masked patterns (every digit shown as 9, every letter as A), length ranges, and for quantity and paid the lowest and highest value.
- For any field whose name suggests a person (patient, name, birth, address, phone, email, member, cardholder, prescriber, customer identifier, and similar): presence, type and empty-rate only. No pattern, no length, no range.
- Paging and filter behaviour: parameter names, page sizes, how the last page is signalled, ordering, whether the same request twice returns the same rows in the same order (by fingerprint), response header names and rate-limit header values.
- A request ledger: time, method, path template, status, size, row count, duration. The host is written as `<liberty-host>`.

**No real value of any claim, drug, date, identifier or person.** Before the report is released, a leak check must show that no text value of four characters or more from the raw responses appears in the report, the ledger or any printed output, field names aside. Include the check and its result.

### Questions Part B answers

Each as: observed, not observed, or not tested, with the evidence allowed above.

1. Does sign-in work for this store?
2. Which field is the claim identifier, and does it carry a refill suffix?
3. Do the five fields the importer needs exist, and under what names and formats?
4. Paging: style, limits, last-page signal, ordering.
5. Date filters: which fields, and whether the ends are inclusive.
6. Is there a last-changed marker on a claim?
7. Do negative quantities or payments occur, and is there a status or reversal field?
8. The format of dates and whether they carry a time zone.
9. How far back history goes.
10. Rate-limit headers.
11. Which fields look like patient information, and whether the service lets a caller leave fields out.

## 6. Part C — real pages through our importer

No further Liberty calls. A local replay feed serves the saved pages from the live folder, on 127.0.0.1, to the importer through a small adapter that maps Liberty's fields to the importer's five. The target is a second database, `cyph_proto_liberty_live`, on the same private server, under the same guard.

Report **numbers only**:

- Rows received, inserted, updated, unchanged, rejected; the identity of L-9 holds or not.
- Rejected rows by reason.
- **Whether store plus claim identifier is unique in real data:** the count of identifiers that occur more than once in the week, and whether refill suffixes separate them. This tests L-1 and L-2 against reality.
- Unknown field names dropped at the door, and their count. Names follow the Addendum 01 limit.
- A second import of the same pages changes nothing.

Nothing from the live database is exported, printed row by row, or placed in the ZIP.

## 7. The handoff

- The ZIP contains Part A complete, plus from B and C only: `REQUEST_PLAN.md`, the scripts, `LIBERTY_LIVE_FINDINGS.md`, the request ledger, the Part C numbers, and the leak check. **No raw response, no credential, no row of real data.**
- The first lines of `00_START_HERE.md` and `FINDINGS.md` become one of: "Real Liberty verification: PARTIAL — one store, read-only, structure only", or "BLOCKED", or "NOT STARTED", whichever is true.
- State plainly: the QA Lead cannot rerun Parts B and C and will not be sent the raw data. Her review of them is of the scripts, the plan, the report and the leak check.

## 8. Afterwards

Provide `scripts/live_cleanup.sh`, which removes the live folder and drops the live database. **Do not run it.** The Director decides when. The credentials file is his and is not touched.

## 9. Recorded as open, not decided here

Whether our agreement with Liberty and with Frank's pharmacies covers this pull is not something this prototype settles. The Director has decided to proceed. It stays on the list in L-20.

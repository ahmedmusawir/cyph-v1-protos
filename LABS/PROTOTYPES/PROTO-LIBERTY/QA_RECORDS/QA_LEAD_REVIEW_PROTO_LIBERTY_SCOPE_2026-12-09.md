# QA Lead Review — PROTO-LIBERTY (#7) scope, local rehearsal

**Date:** 2026-12-09
**Issued by:** the QA Lead
**To:** Director, the Architect, the Engineer
**Reviewed:** the scope statement for #7 of 2026-12-09 (pasted text)
**Result:** **Scope accepted with the changes below.** One Director decision is needed before the build (D-L1). The Engineer should receive this file and include it unchanged in the package under `QA_RECORDS/`.

## 1. What the scope already gets right

- It tests our side of an import, with a simulated feed and two invented pharmacies.
- First import over several pages, replay with no duplicates, a correction, and a failure mid-import are the right four cases.
- After a failure, restart must neither skip nor duplicate, and must not do either silently.
- One store cannot import or read the other's claims.
- Stored results are graded against expected results written independently.
- No real data, no live Liberty call, no credentials, no product database.
- It lists what only approved Liberty access can verify.

## 2. Two things to record before the build

**This rehearsal proves nothing about Liberty.** The plan of 28 November had this prototype proving that the credentials work and learning the record shape, paging, date filters and rate limits. That needs approved access and is not in this scope. Everything the simulated feed does is our assumption. The handoff must say in its first lines: real Liberty verification, NOT STARTED (L-20).

**What we already know from Frank, to shape the assumptions.** Liberty access has five parts: a base address, a username and a password shared by all our stores, and a customer key plus an NPI that belong to one location and must match each other. A customer with two pharmacies has two key-and-NPI pairs. Liberty's own export shows prescription numbers with a refill suffix, such as `2112702-00`, and a patient identifier column that our rule strips on receipt. Use these shapes in the fixtures, with invented values.

## 3. Acceptance criteria changes

### What makes a claim the same claim

- **L-1 — Write the key.** A stored claim is identified by store plus claim identifier. The same identifier in two stores is two different claims, and both must coexist. State the rule in the contract.
- **L-2 — Refills are different claims.** `…-00` and `…-01` are stored separately. An identifier is kept exactly as received: no trimming of leading zeros, no change of case. Record that as an assumption to confirm with real data.
- **L-3 — Field handling, exact.** Drug code stored as text with leading zeros intact. Quantity as an exact decimal, including a fractional quantity. Paid as exact cents. Fill date as a calendar date that cannot shift by a day through a time-zone conversion. One fixture row for each.

### Replay

- **L-4 — A replay changes nothing.** Importing the same feed twice leaves the same rows, the same content fingerprint, no new history entry and no changed "last updated" value. The run is recorded as "seen again, unchanged", not as an update.
- **L-5 — Overlapping date windows.** A second pull whose window overlaps the first adds only what is new. State whether window ends are inclusive, as an assumption.

### Corrections

- **L-6 — The latest values win, and the old ones are kept.** After a correction the stored claim shows the new values. The earlier version is preserved in a history record that names the import run that changed it. Nothing is overwritten without trace. Test a corrected paid amount and, separately, a corrected quantity or drug code.
- **L-7 — An old version must not win later.** Replay an older page after the correction has been imported. The stored claim must still show the corrected values. This needs a rule for telling old from new. State it, and record that whether Liberty supplies a last-changed marker is unknown.
- **L-8 — A claim missing from a later pull is not deleted.** Record how a reversal might appear (a flag, a negative quantity, a vanished claim) as unknown. Build nothing that deletes.

### Bad rows

- **L-9 — Nothing is dropped silently.** A row that cannot be stored (missing identifier, impossible date, non-numeric amount, negative quantity) goes to a rejected list with its reason. Per run and per store: received = inserted + updated + unchanged + rejected. The suite checks that sum.

### Failure and restart

- **L-10 — More than one kind of failure.** (a) The feed fails on a middle page. (b) The importer is killed after a page is stored and before its progress is recorded. (c) The importer is killed partway through a page. (d) A page arrives cut short. For each: after restart the stored claims equal the expected set, each exactly once.
- **L-11 — The feed changes while we are reading it.** A new claim appears between two page requests, so later pages shift. This is the classic way paging skips or repeats a row with no error at all. After the run, and after one further run, nothing is missing or doubled.
- **L-12 — A page is all or nothing.** A page is never left half stored.
- **L-13 — An unfinished import says so.** Every run has a record: store, window, start, end, pages, counts and a status. A run that did not reach the last page is marked incomplete and never as succeeded. State how the importer knows it has reached the last page; that is an assumption about the feed.
- **L-14 — Two imports at once.** Two runs for the same store at the same time end with the expected set. Runs for both stores at the same time do not touch each other.

### Store isolation

- **L-15 — The store comes from our side, never from the payload.** Which store a pull belongs to is fixed by the store's own key-and-NPI pair, held on our side. A page whose rows name a different location is refused whole. Two stores cannot be configured with the same pair.
- **L-16 — Reading is blocked by the database, not by a filter in code.** Acting as store A: zero rows of store B by listing, by direct identifier and by count; update, delete and insert-with-B's-identity all refused; store B's data unchanged afterwards. Then the same from B. Also test the run records, the history and the rejected list, not only the claims.
- **L-17 — Lesson of #4.** Test every write action a store role can attempt, and check the stored data afterwards, not only the error message.

### Patient information

- **L-18 — Unknown fields stop at the door.** The fixtures contain no patient field. One test page carries an extra field with an obviously invented value, standing in for a patient identifier. It must not be stored anywhere: not in the claim, not in any kept copy of the page, not in a log. Only named fields are accepted.

### The simulated feed

- **L-19 — Its rules are assumptions, written down.** Paging style, ordering, how the last page is signalled, how a correction appears, how the key-and-NPI pair is checked. Each marked as an assumption. The feed runs on the local machine only; a control shows a non-local address is refused before any connection. Invented keys and NPIs that cannot be mistaken for real ones. No real base address, username or password anywhere in the package.

### Proof

- **L-21 — Expected results first, by a different method.** For each store and each stage (first import, replay, correction, each failure and restart): the full expected set of claims with field values, the expected history count and the expected run statuses. Made before the importer runs, sharing no code with it. Graded against rows read back from storage.
- **L-22 — Planted defects, at least four.** (1) The key loses the store, so one store's claim overwrites the other's. (2) Progress is recorded before the page is stored, so a failure skips a page. (3) Replay inserts duplicates. (4) The read barrier between stores is removed. Each must fail the suite on named checks. Keep a wrong-expectation control.
- **L-23 — Package standard.** As #4 to #6: guard on every script, no env files, no network, no commit or push; simulated clock; two runs with identical outcome files; offline replay from the ZIP alone; checksums and sidecar; runtime versions; a clean-extraction transcript.

### Honest limits

- **L-20 — What needs approved Liberty access.** The scope's list stands: authentication, location mapping, field meanings, stable identifiers, date filters, pagination, available history, corrections, access limits. Add: rate limits; whether a last-changed marker exists; how reversals appear; the time zone of dates; whether patient fields can be left out at the source; whether our agreement with Liberty covers the pull; how a customer issues a location key. For each item: what we assumed, and the one question that settles it.
- **L-24 — Isolation here is not isolation in the product.** A local database's rules are not the hosted product's rules or its sign-in. Say so.

## 4. Decision for the Director

- **D-L1 — Where the claims are stored for the rehearsal.** "No product database" is clear. Store isolation enforced by the database (L-16), all-or-nothing pages (L-12) and two imports at once (L-14) are database behaviours, and proving them on a different engine would not carry over. **Recommendation:** a new dedicated local PostgreSQL database for this prototype only, under the same isolation waiver and six conditions as #4 and #6, with every script refusing the other prototype databases by name.

## 5. Kept open, outside the prototype's verdict

Everything about real Liberty. The real claim key. How corrections and reversals really arrive. Negative quantities and payments. Whether raw pages may be kept at all. Scheduling of pulls. The other pharmacy systems.

## 6. Exit evidence I will grade

1. Stored claims equal the independent expected set at every stage, for both stores.
2. Replay and overlapping windows: no row added or changed.
3. Correction: new values stored, old version kept, an older page cannot undo it.
4. All four failure kinds and the shifting feed: nothing missing, nothing doubled, unfinished runs marked.
5. The count identity in L-9 holds for every run.
6. Store A cannot read or change anything of store B, and the reverse, across every table.
7. The extra field is stored nowhere.
8. Four planted defects and the wrong-expectation control caught.
9. Two identical runs, offline replay, and my own run from a clean extraction on my own database.

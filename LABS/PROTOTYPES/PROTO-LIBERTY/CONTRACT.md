# CONTRACT — PROTO-LIBERTY (#7), local import rehearsal — v1.0

**Date:** 2026-12-09
**Written by:** the QA Lead, on the Director's instruction
**For:** the Engineer
**Source:** the Director's scope of 2026-12-09 and `QA_LEAD_REVIEW_PROTO_LIBERTY_SCOPE_2026-12-09.md` (SHA-256 `ede05cfff9aa65bd9c0038d59900023fda8e8ea4d492dac01ef52786be86ff0c`). Every acceptance check in that review is carried here. Where the two differ, tell the QA Lead; do not choose.

Include this file and the review, both unchanged, in the package: this file as `CONTRACT.md`, the review under `QA_RECORDS/`. Do not retype either.

## 0. Build hold

**Do not build anything until the Director has written, in his own words, that D-L1 is approved.** If you receive this contract without that approval, reply only with questions and a statement that you are waiting.

## 1. What this is, and what it is not

**This validates our importer.** It rehearses the OwedBook side of a per-store claim import against a simulated feed, with two invented pharmacies and invented claims.

**It verifies nothing about Liberty.** Liberty's credentials, fields, history and feed behaviour still require approved live access. Every behaviour of the simulated feed is our assumption. `00_START_HERE.md` and `FINDINGS.md` must each say in their first lines: **Real Liberty verification: NOT STARTED.**

## 2. Decision D-L1 (pending the Director's approval)

If approved: a new dedicated local PostgreSQL database for this prototype only, `cyph_proto_liberty`, under the same six isolation conditions as #4 and #6:

1. A dedicated local prototype database, and non-superuser roles for everything the suite runs as.
2. Every database script refuses a non-local destination and any database other than `cyph_proto_liberty`.
3. No repository or parent-directory env file is loaded. Do not open the relocated `.env.local`.
4. No gcloud commands.
5. The Director checks that no env file is staged before any commit. You make no commit.
6. Isolation is reassessed before any hosted-service or real-data prototype.

In addition, every script refuses these by name: `cyph_proto_math_vectors`, `cyph_proto_refdata`, `cyph_proto_email`.

## 3. Boundaries

- Module folder: `LABS/PROTOTYPES/PROTO-LIBERTY/` in `~/NEXTJS/CYBER_PHARMA/cyph-v1-protos`. No git add, commit or push.
- No network at run time. No live Liberty call. No real base address, username, password, customer key or NPI anywhere, in code, fixtures, logs or documents.
- No real pharmacy or patient data. No product database. No DEV, QA or production.
- Install nothing without the Director. Use what is on the VM. If something is missing, stop and send one specific request.
- The simulated feed runs on the local machine only.

## 4. Synthetic inputs

Two invented pharmacies. Each has its own invented customer key and invented NPI, which must match each other; neither may be mistakable for a real one. Claims carry: claim identifier, fill date, drug code, quantity, recorded paid amount. Shape the claim identifiers like a prescription number with a refill suffix, for example `2112702-00`, with invented numbers. No patient field exists in the normal fixtures.

## 5. Acceptance criteria

### What makes a claim the same claim

- **L-1.** A stored claim is identified by store plus claim identifier. The same identifier in two stores is two claims and both coexist.
- **L-2.** Refills are different claims: `…-00` and `…-01` are stored separately. An identifier is kept exactly as received: no trimming of leading zeros, no change of case. Record this as an assumption to confirm with real data.
- **L-3.** Drug code stored as text with leading zeros intact. Quantity as an exact decimal, including a fractional quantity. Paid as exact cents. Fill date as a calendar date that cannot shift by a day through a time-zone conversion. One fixture row for each.

### Replay

- **L-4.** Importing the same feed twice leaves the same rows, the same content fingerprint, no new history entry and no changed "last updated" value. The run is recorded as seen again, unchanged.
- **L-5.** A second pull whose date window overlaps the first adds only what is new. State whether window ends are inclusive, as an assumption.

### Corrections

- **L-6.** After a correction the stored claim shows the new values. The earlier version is kept in a history record naming the import run that changed it. Test a corrected paid amount and, separately, a corrected quantity or drug code.
- **L-7.** Replay an older page after the correction has been imported. The stored claim still shows the corrected values. State the rule for telling old from new, and record that whether Liberty supplies a last-changed marker is unknown.
- **L-8.** A claim missing from a later pull is not deleted. Record how a reversal might appear as unknown. Build nothing that deletes.

### Bad rows

- **L-9.** A row that cannot be stored (missing identifier, impossible date, non-numeric amount, negative quantity) goes to a rejected list with its reason. Per run and per store: received = inserted + updated + unchanged + rejected. The suite checks that sum for every run.

### Failure and restart

- **L-10.** Four failures: (a) the feed fails on a middle page; (b) the importer is killed after a page is stored and before its progress is recorded; (c) the importer is killed partway through a page; (d) a page arrives cut short. For each, after restart the stored claims equal the expected set, each exactly once.
- **L-11.** The feed changes while it is being read: a new claim appears between two page requests, so later pages shift. After the run, and after one further run, nothing is missing or doubled.
- **L-12.** A page is all or nothing. It is never left half stored.
- **L-13.** Every run has a record: store, window, start, end, pages, counts, status. A run that did not reach the last page is marked incomplete and never as succeeded. State how the importer knows it reached the last page, as an assumption about the feed.
- **L-14.** Two runs for the same store at the same time end with the expected set. Runs for both stores at the same time do not touch each other. State the number of trials.

### Store isolation

- **L-15.** Which store a pull belongs to is fixed by the store's own key-and-NPI pair, held on our side, never taken from the payload. A page whose rows name a different location is refused whole, with nothing stored from it. Two stores cannot be configured with the same pair.
- **L-16.** Reading is blocked by the database, not by a filter in code. Acting as store A: zero rows of store B by listing, by direct identifier and by count; update, delete and insert with B's identity all refused; B's data unchanged afterwards. Then the same from B. Cover the claims, the history, the run records and the rejected list.
- **L-17.** Test every write action a store role and the importer role can attempt, on every table, and check the stored data afterwards, not only the error message. State which roles can bypass the barrier (an owner or superuser can) and show the suite never runs as one of them.

### Patient information

- **L-18.** Only named fields are accepted. One test page carries an extra field with an obviously invented value, standing in for a patient identifier. It must be stored nowhere: not in the claim, not in any kept copy of the page, not in the rejected list, not in a log or an evidence file. Show the search that proves it.

### The simulated feed

- **L-19.** Its rules are written down as assumptions: paging style, ordering, how the last page is signalled, how a correction appears, how the key-and-NPI pair is checked. A control shows a non-local address is refused before any connection.

### Proof

- **L-21.** Expected results are written before the importer runs, by a method sharing no code with it. For each store and each stage (first import, replay, overlapping window, each correction, each failure and restart, the shifting feed): the full expected set of claims with field values, the expected history count, the expected run statuses and the expected counts of L-9. Graded against rows read back from the database. Say how the "written first" order can be checked.
- **L-22.** Controls, each run on a temporary copy, each failing the suite on named checks judged from stored data: a wrong-expectation control, and four planted defects: (1) the key loses the store, so one store's claim overwrites the other's; (2) progress is recorded before the page is stored, so a failure skips a page; (3) replay inserts duplicates; (4) the read barrier between stores is removed. Real code restored; suite passes again.
- **L-23.** Simulated clock. Two runs from an empty database with identical outcome files. Offline verification from the ZIP alone. Checksums and sidecar. Runtime versions recorded.

### Honest limits

- **L-20.** A section listing what needs approved Liberty access, each with what was assumed and the one question that settles it: authentication; location mapping; field meanings; stable identifiers; date filters; pagination; available history; corrections; access limits; rate limits; whether a last-changed marker exists; how reversals appear; the time zone of dates; whether patient fields can be left out at the source; whether our agreement with Liberty covers the pull; how a customer issues a location key.
- **L-24.** State that isolation in a local database is not isolation in the hosted product or its sign-in.

## 6. Kept open, outside the verdict

Everything about real Liberty. The real claim key. How corrections and reversals really arrive. Negative quantities and payments. Whether raw pages may be kept at all. Scheduling of pulls. The other pharmacy systems.

## 7. Package

`00_START_HERE.md`, `CONTRACT.md` (this file, unchanged), `ENGINEERING_REPORT.md`, `FINDINGS.md`, `FEED_ASSUMPTIONS.md`, `OPEN_DECISIONS.md`, `PHASE_5_TRANSFER.md`, `DEPENDENCIES.md`, `RESTORE_WITHOUT_REPOSITORY.md`, `QA_RECORDS/` (the review, unchanged, with its hash), the importer, the simulated feed, schema and roles, fixtures, expected results, evidence of two runs, control logs, `SHA256SUMS.txt`, `INVENTORY.csv`. Report your own mistakes and corrections. Do not claim closure. Independent QA and closure are the QA Lead's.

## 8. Return

To the Director, in `~/Downloads`:

- `PROTO_LIBERTY_HANDOFF_CANDIDATE_v1_0.zip`
- `PROTO_LIBERTY_HANDOFF_CANDIDATE_v1_0.zip.sha256`
- `PROTO_LIBERTY_HANDOFF_CANDIDATE_v1_0.HANDOFF_VERIFICATION.txt` (clean extraction, newly initialised local server)

and a short chat summary: how isolation is enforced and which roles exist; the rule for old versus new; how each failure is produced; how the expected results were made independently; assertion counts; how each planted defect was caught; what you could not do; anything the Director must decide.

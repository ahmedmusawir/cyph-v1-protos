# CONTRACT — PROTO-LIBERTY (#7) — Addendum 01: answers to the Engineer's questions

**Date:** 2026-12-09
**Issued by:** the QA Lead
**To:** the Engineer; copy to the Director
**Adds to:** `CONTRACT_PROTO_LIBERTY_v1_0.md` (SHA-256 `9fb743c8485556684cfd5b077a330164e587afd14f90dd1b7546d1e22eae9031`), which is unchanged. Where this addendum and the contract differ, this addendum wins.
**Answers:** `PROTO_LIBERTY_ENGINEER_QUESTIONS_2026-12-09.md`, Q1 to Q6. Q7 and D-L1 are the Director's.

Package this file unchanged under `QA_RECORDS/`, with the Engineer's questions file beside it.

**This addendum is not approval of D-L1 and does not lift the build hold.**

## Q1 — telling old from new (L-7): as proposed, with three additions

Yes. The simulated feed carries a last-changed marker on each claim, written down as an assumption. A row is applied only if its marker is newer than the stored one. The stale page is served by the feed on instruction.

Add:

1. **Same marker, same content:** unchanged. No history entry.
2. **Same marker, different content:** not applied. It goes to the rejected list with its own reason. The feed has contradicted itself and we do not guess.
3. **A real change back to the earlier values, with a newer marker:** applied, with a history entry. Test it, so the rule is shown to follow the marker and not the values.

A row with no marker is rejected with a reason. Record in `FEED_ASSUMPTIONS.md` that if Liberty supplies no such marker, this rule cannot be used as built and the product needs another.

## Q2 — the extra field (L-18): as proposed, with one limit

Drop the value, store the row, and record only the field's name and a count on the run record.

Limit: a field name is recorded only if it is plain (letters, digits, underscore, at most 64 characters). Any other name is counted under a fixed label such as "unnamed field". A name can carry a value if a feed is malformed, so do not store arbitrary names. Test one such name.

## Q3 — location mismatch (L-15): as proposed, with four additions

The location is named on each row. Refused rows count as received and rejected, with the reason only. No claim value and no claim identifier from a refused page is kept: those claims may belong to someone else.

Add:

1. **One wrong row refuses the whole page.** Test a page where every row is wrong and a page where only one is.
2. **A row with no location counts as a mismatch.**
3. **The run stops at that page.** It does not go on to later pages, and its progress does not move past the refused page.
4. **The status is its own word,** not the ordinary "incomplete", so a person can tell a refused location from a network failure. It is never "succeeded". State what a restart does: it must not skip the refused page.

## Q4 — roles (L-16, L-17): changed from the proposal

**Readers: as proposed.** One reader role per store, standing in for that store's signed-in users. Grading reads back as each store's own role. No role that can read both stores is created.

**Importer: one importer role for both stores, bound to one store per run by the database.** Not one importer role per store. The product will not have a database role for every pharmacy, so a design that depends on one would not transfer to Phase 5.

Required shape; the mechanism is yours:

1. A run is opened by presenting a key-and-NPI pair. The database resolves the store from its own configuration. The importer never passes a store identifier.
2. Every write is made against the run, not against a store. The store of a row is taken from the run by the database.
3. The importer role has no direct write access to the tables.
4. A run that is closed, refused or incomplete-and-superseded cannot be written to.

Evidence: within a run for store A, every attempt by the importer to write, change or remove a store B row is refused and store B is unchanged afterwards; an attempt to open a run with a mismatched pair, an unknown pair, or store A's key with store B's NPI is refused; the importer cannot change which store a run belongs to.

Record as a limit: an importer holding both pairs can import for both stores. That is its job. What is proven is that it cannot cross stores within a run, and cannot choose the store by assertion.

If this shape turns out materially harder than expected, stop and tell the QA Lead before choosing something else.

## Q5 — edge values (L-9): as proposed

Negative paid is rejected with a reason. Zero quantity is stored. Zero paid is stored.

Record all three, and negative quantity, in `OPEN_DECISIONS.md` as business rules awaiting real data and Frank. Real feeds may carry reversals as negatives.

**What the rejected list keeps:** the claim identifier when the row has one and its location is right, the reason, and the raw text of the named field that failed. Never an unknown field. Nothing at all from a page refused for location (Q3).

## Q6 — kept pages (L-18): as proposed

Keep no copy of any page. Keep only a fingerprint computed over the accepted named fields. Record in `OPEN_DECISIONS.md` that whether raw pages may ever be kept is undecided, and what is lost by not keeping them: a past import cannot be re-examined from our side.

## Your stated readings: all accepted

- L-10 (b) and (c): the importer is killed as a process.
- Invented NPIs fail the NPI check digit.
- The transfer file is named `PHASE_5_TRANSFER.md`.
- Four planted defects is the minimum and is enough.

## Q7 — for the Director

The QA Lead's advice, not a ruling: the same form as #4 and #6 is sound. If the simulated feed is HTTP, it should listen on the literal address 127.0.0.1 only, and the importer should refuse any other address, including a host name.

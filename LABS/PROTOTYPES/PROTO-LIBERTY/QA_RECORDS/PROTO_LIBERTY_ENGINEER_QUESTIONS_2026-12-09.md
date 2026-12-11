# PROTO-LIBERTY (#7): Engineer's questions before the build

**Date:** 2026-12-09
**From:** the Engineer (Claudy)
**To:** the Director and the QA Lead
**Status:** WAITING. Nothing is built: no module folder, no database, no server. The build starts only when the Director writes, in his own words, that D-L1 is approved.

## Inputs verified

| File | SHA-256 | Result |
|---|---|---|
| `CONTRACT_PROTO_LIBERTY_v1_0.md` | `9fb743c8485556684cfd5b077a330164e587afd14f90dd1b7546d1e22eae9031` | matches |
| `QA_LEAD_REVIEW_PROTO_LIBERTY_SCOPE_2026-12-09.md` | `ede05cfff9aa65bd9c0038d59900023fda8e8ea4d492dac01ef52786be86ff0c` | matches |

## Contract against review

No contradiction found. The contract is stricter than the review in five checks:

- **L-9:** the sum is checked "for every run".
- **L-14:** the number of trials must be stated.
- **L-17:** adds the importer role, and the roles that can bypass the barrier.
- **L-18:** adds the rejected list, evidence files, and the search that proves it.
- **L-21:** adds the overlapping window, the shifting feed, the L-9 counts, and how the "written first" order can be checked.

One wording difference: the review says "at least four" planted defects (L-22); the contract says four. I will build four.

## Questions

Each has the answer I will take if the reply is "as proposed".

### Q1. L-7: telling old from new
May the simulated feed carry a last-changed marker on each claim, written down as an assumption? Without one, the importer cannot tell a stale page from a real change back to the old values.

- **Proposed rule:** a row is applied only if its marker is newer than the stored one.
- **Proposed test:** the stale page is served by the feed on instruction. The importer keeps no pages to replay.

### Q2. L-18: the extra field
When a row carries an unknown field, is the value dropped and the row stored, or is the whole row rejected?

- **Proposed:** drop the value, store the row, and record only the field's name and a count on the run record.

### Q3. L-15: location mismatch
Section 4 gives a claim five fields, and none is a location. Where does a page name its location: on the page, on each row, or both?

- After a refused page, what is the run's status?
- How do the refused rows count in the L-9 sum, given "nothing stored from it"?
- **Proposed:** the location is named on each row. The refused rows count as received and rejected, with the reason only and no claim values kept. The run is marked incomplete.

### Q4. L-16 and L-17: roles
Is there one importer role serving both stores, bound to one store per run by the database, or one importer role per store?

- **Proposed:** one importer role per store, so the database itself stops store A's importer writing store B's rows.
- **Proposed:** grading reads back as each store's own role. No role that can read both stores is created.

### Q5. L-9: edge values
Is a negative paid amount rejected or stored? Is a zero quantity rejected or stored?

- **Proposed:** negative paid is rejected with a reason; zero quantity is stored.

### Q6. L-18: kept pages
May I keep no copy of any page at all, only a fingerprint of the accepted fields?

- Section 6 leaves "whether raw pages may be kept at all" open. Keeping none is the safe side.

### Q7. D-L1: its form
If approved, is it the same form as #4 and #6?

- A private throwaway PostgreSQL server under `~/.cache/cyph-protos/liberty/`, on its own loopback port, with no sudo.
- As before, the operating-system user that initialises the server is its superuser. It is used for setup only, and the suite never runs as it.
- The simulated feed is HTTP on 127.0.0.1.

## Readings I will take unless told otherwise

- **L-10 (b) and (c):** the importer is really killed as a process, not stopped by a raised error.
- **Invented NPIs:** they fail the NPI check digit, so they cannot be real ones.
- **`PHASE_5_TRANSFER.md`:** named as the contract writes it, although #5 used `PHASE_6_TRANSFER.md`.

## What I need, and from whom

- **From the Director:** a written statement that D-L1 is approved (or not), and Q7.
- **From the QA Lead:** Q1 to Q6. "As proposed" for any of them is enough.

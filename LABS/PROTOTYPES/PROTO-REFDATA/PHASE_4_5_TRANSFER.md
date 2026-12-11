# PHASE_4_5_TRANSFER — what PROTO-REFDATA hands on

Re-issued after the QA Lead's verdict of 2026-12-07 (ACCEPTED WITH REWORK, NOT CLOSED). Nothing here is a product requirement until the Architect adopts it.

## 1. Patterns shown to work on the tested fixtures

| Pattern | Where | Evidence |
|---|---|---|
| Validate the whole file offline first; accept or reject as a whole; record file-level and row-level reasons | `scripts/validate_release.py` | 8 reject cases |
| Stage, verify the publication date, then publish, as three separate steps | `scripts/pipeline.sh`; `stage_open`, `process_update_check`, `publish_release` | A06–A11 |
| Publish inside one transaction; any error leaves nothing visible | `publish_release` | A13–A17 |
| Published tables are append-only and sealed: the runtime role has SELECT only; triggers refuse UPDATE, DELETE and TRUNCATE even for the owner. **Corrected by RW-1:** the candidate also gave the runtime role INSERT, which let it rewrite past answers | `sql/10_schema.sql` | A30, A31, A32–A36 |
| One function is the only writer of published data: `publish_release`, SECURITY DEFINER, owned by a non-superuser owner role, fixed `search_path`; a commit-time check that each release is complete and audited | `sql/20_functions.sql`, `sql/10_schema.sql` | A37, A38, `release_invariants.csv` |
| Keep calc period, publication date, effective date and retrieval hash as separate fields | `refdata.release` | A28 |
| Keep the raw NDC and the 11-digit text NDC; keep the raw rate string and the exact decimal, tied by a constraint | `refdata.price` | A23, A27 |
| Select the release in force first, then look inside that release only | `refdata.lookup` | F14–F22; control 2 |
| Outcomes as words, never as zero: `MATCH`, `NO_REFERENCE`, `NO_RELEASE_IN_FORCE`; update checks `NEW_RELEASE_LISTED`, `NO_NEW_RELEASE`, `COULD_NOT_CHECK`; loads `STAGE_NEW`, `REJECTED`, `REPLAY_NO_CHANGE`, `HELD_FOR_REVIEW` | functions | expected files |
| A synthetic marker carried on the release and shown on every result that names it | `release.synthetic`, `lookup.marker` | A26 |
| A connection guard with a configurable local endpoint, fixed names and an identity check after login | `scripts/guard.sh` | self-test, identity control |

## 2. What must not be assumed

1. That any lag value is right for Alabama. The lag is an input (RD-1).
2. That a returned price can be compared with a claim's unit price. The unit mapping is open (RD-2).
3. That a FUL may be rounded to five decimals. Midpoints exist in the data; the policy is open (RD-3; QF-1 of the FUL review).
4. That the synthetic AAC and WAC files resemble real ones in layout, units, dates or rules. They do not claim to.
5. That release ids are dense or ordered by validity. They have gaps after failed publications.
6. That a row count shows whether a release changed.
7. That the effective-date rule works for listing dates outside the label month (RD-4).
8. That corrections can be published. They are held (RD-5).
9. That this holds at volume. 114 rows were published.
10. That PostgreSQL versions other than 17.12 behave the same. The QA Lead ran the candidate on 16.15; the RW-1 sealing has run on 17.12 only.
11. That the pipeline retrieves anything. It reads local files only.
12. That "no UPDATE and no DELETE" makes history safe. INSERT alone rewrote past answers (QF-R1). Test every write verb, and test the effect on lookups, not only the refusal.
13. That the sealing protects against the owner role or a superuser. It does not.
14. That a lookup today gives the answer a claim was priced with (QF-R3).
15. That a published release was validated by the database (QF-R4).

## 3. Work remaining before integration

| Work | Owner (proposed) |
|---|---|
| Rule on RD-1, RD-2, RD-3 and RD-11 | Director / Frank / Architect |
| Decide the correction path (RD-5, RD-6) and the effective-date rule for out-of-month listings (RD-4) | Architect / QA Lead |
| Join live retrieval (PROTO-FUL-API patterns) to the load step, with the three update-check outcomes kept apart | Architect, Engineer |
| Test at full release size (about 19,000 rows a month) and across the PostgreSQL version the product uses | Engineer |
| Decide file retention (RD-9) | Architect |
| Real AAC only after D-1 is answered; real WAC only under a licence | Director |

## 4. The QA Lead's findings to carry (verdict of 2026-12-07)

| ID | Finding | For |
|---|---|---|
| QF-R1 | **Sealing.** The runtime role could change what published data returns, by INSERT into `release` and `price`. Fixed in this prototype under RW-1; closed by the QA Lead when verified. Carry the rule: published data has exactly one writer, and every write verb is tested | Phase 4 |
| QF-R2 | **One release per effective date.** `release` is unique on source and effective date, and FUL's effective date is the first of the month after publication. Two FUL publications dated in the same calendar month, or one dated a day late into the next month, would collide and the second could not publish. The 2026 listing had one per month. Phase 4 must define the behavior | Phase 4 |
| QF-R3 | **The lookup answers "as known now".** If a release for an earlier period is loaded late, answers for past dates change from that moment. The pipeline does not record what was known on the day a claim was priced. Phase 5 needs the per-claim record of which release was used | Phase 5 |
| QF-R4 | **Staging is trusted.** Validation runs in Python outside the database, and the same role stages and publishes. The database constraints catch malformed rows, not invented ones. The runtime role can also insert audit and update-check rows directly. Phase 4 must decide which role stages, which publishes, and where validation is enforced | Phase 4 |

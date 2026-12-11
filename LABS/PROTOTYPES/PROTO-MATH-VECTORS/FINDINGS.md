# PROTO-MATH-VECTORS — FINDINGS

Engineering findings from the local runs of 2026-12-01 (evidence: `evidence/PMV-20261201T080019Z-normal`, `evidence/PMV-20261201T080022Z-normal`) and the rework runs of 2026-12-02 (`evidence/PMV-20261202T034327Z-normal`, `evidence/PMV-20261202T034331Z-normal`; section 9). Not a QA verdict.

## 1. Standing statements

- **Prototype-only ruling.** The Director's NUMERIC half-to-even ruling applies to PROTO-MATH-VECTORS only.
- **PHASE-5-ADOPTION.** Adopting NUMERIC half-to-even arithmetic in Phase 5 needs a separate decision. This prototype does not change the Phase 5 contract, which still carries the binary64-fidelity port law.
- **Synthetic vectors are not real-data validation.** Passing these vectors does not replace Heather's and Frank's review of real claims.

## 2. MIDPOINT-INPUT-SHAPES — Phase 4 / Phase 5 (A1)

SUP-MIDPOINT-01 is a synthetic rounding control. It shows the implementation follows the selected rounding mode; it says nothing about current feed rates.

- As Friday reports, published AAC and FUL rates already carry five decimals, so rounding them at five decimals changes nothing.
- A truncated five-decimal WAC per-unit value times 0.96 cannot be an exact five-decimal midpoint: scaled by 100000, its fractional part is a multiple of 1/25, never 1/2.
- Friday reports zero midpoint cases across two million per-unit values. That survey is Friday's. This prototype did not perform it.
- The rounding mode matters only if a future feed supplies rates with more than five decimals. **Phase 4 must verify the precision of the actual feeds.**
- The synthetic control is kept regardless. What it showed here: half-to-even gives rate 0.12344 and 134.08; PostgreSQL's built-in `round(numeric, 5)` gives 0.12345 and 134.09.

## 3. Open business rules — observed, not graded, nothing settled

| Topic | Owner (per ledger / ruling) | What was observed |
|---|---|---|
| U&C fee leg | Frank (asked 26 Oct) | S-01 statute reading: 35.00, owed 5.00. Frank-summary reading: 40.64, owed 10.64. Both recorded; none chosen |
| Negative / zero quantity | Coach | V-14 and the zero-quantity probe are **not priced** by default: status `OPEN_NONPOSITIVE_QTY`, money NULL, so no positive owed is produced silently. Mechanical-formula scenario rows record −14.97 / owed +7.13 (V-14) and 10.64 (zero quantity) |
| Cash override (V-19) | Director / Coach | Not arithmetic. Both behaviours recorded in the fixture row: extracted (blank insurance text demotes a BIN+PCN match to Cash) and proposed (valid match wins). Not implemented, not tested |
| Definition of paid | Director / Coach | V-13 and V-13b grade the signed subtraction with an explicitly supplied operand (9.14; −3.76), both in the subtraction-only rows and, since RW-1, through the full pricing path (`V-13#priced-path`, `V-13b#priced-path`). The operand is supplied in every case. Whether `total_paid + payment` defines that operand is not decided here |
| Tie label | Architect (cosmetic) | Money is settled and graded (V-04 25.64; V-08 35.54). The implementation emits `TIE(AAC=FUL)` and `TIE(GWAC=FUL)` and chooses no label |
| Blank-indicator fallback | Proposed, not ruled | V-10 with no fallback: status `OPEN_BLANK_CLASSIFICATION`, not priced. Proposed claim-flag fallback row: GWAC, 70.64. Historical brand-default row: BWAC, 68.24 |

Related observations, same treatment:

- **V-15 representation.** Status `TAKE_ACTION` is graded and passes. Money is NULL on both NUMERIC paths; the desktop and the float8 legacy formula give 0.00. NULL versus 0 is open (owner: Architect).
- **V-18.** BIN-only match of 004146 is graded and passes in a one-row synthetic probe. Key format (`4146`) and apostrophe normalization are proposals: the contaminated value does not match without the proposed normalizer and matches with it. Neither is ratified.
- **V-09 owed.** The ledger gives `total_paid` 430.00 but no owed figure. Observed 12.64; not graded (QA Lead confirmed).
- **V-02 owed.** Not applicable: two payment fields and no owed figure in the ledger (QA Lead confirmed).
- **S-03.** Informational. Candidate stored rates 0.02977 → 13.31; 0.02978, 0.02979, 0.0298 → 13.32. A displayed two-decimal rate cannot identify the input; no golden rate was invented.

## 4. NUMERIC versus float8 — every observed difference

float8 is diagnostic only and never graded. Signed difference is NUMERIC minus float8; both NUMERIC paths gave the same value in every case.

| Case | NUMERIC | float8 | Difference | float8 trace |
|---|---|---|---|---|
| SUP-DIVERGENCE-01 | 644.67 | 644.66 | +0.01 | 76 × 8.3425 = 634.03; (634.03 + 10.64) × 100 = 64466.99999999999; floor 64466. Matches Friday's confirmed figure |
| SUP-MIDPOINT-01 | 134.08 | 134.07 | +0.01 | rate 0.12344; 1000 × 0.12344 = 123.44; (123.44 + 10.64) × 100 = 13407.999999999998; floor 13407. Not listed in the contract; it is a floor-boundary loss, not a rounding-mode difference (float8 also chose 0.12344) |
| V-10 historical brand-default (ungraded history) | 68.24 | 68.23 | +0.01 | 100 × 0.576 = 57.599999999999994; × 100 after fee = 6823.999999999999; floor 6823. Reproduces ledger erratum E-1 |
| V-15 (representation, not arithmetic) | NULL, owed NULL | 0, owed −45 | n/a | Legacy formula returns 0 when rate is not above 0; the NUMERIC paths return no money with status `TAKE_ACTION` |

All other vectors: zero difference in expected and owed. float8 intermediates that sit off the exact decimal without changing the cent are in each run's `REPORT.md` (for example V-02 base 25.604999999999997, V-17 0.21000000000000002).

The preserved Python script's output (`python_binary64_reference.txt` in each run) agrees with the PostgreSQL float8 column on every original vector it covers, including V-10 Path D 68.23. It does not cover the SUP vectors.

**Rounding implementation caveat.** PostgreSQL has no `round(double precision, n)`. The diagnostic uses `round(x * 100000) / 100000`, which is not the same algorithm as Python's `round(x, 5)`. They agreed on every vector here; that is an observation about these vectors, not a guarantee.

## 5. Other diagnostics (not graded)

- V-16 with the rate left unrounded: 24.34, 21.73, 18.45, against the settled 24.33, 21.72, 18.46. Rounding the rate before multiplying changes the cent, as the ledger states.
- Built-in `round(numeric, 5)` differs from half-to-even on the two even-neighbour ties (±0.123445) and on no other helper control.

## 6. Environment, waiver and repository

| ID | Finding |
|---|---|
| ENV-01 | **Waiver scope.** The run happened on a VM that holds product material, under the Director's waiver of 2026-12-01, which covers PROTO-MATH-VECTORS only and must be reassessed before any hosted-service or real-data prototype. Conditions and how each is met: `CONTRACT.md` Appendix E.6–E.7 |
| ENV-02 | **DEV version not confirmed.** My runs are on PostgreSQL 17.12 only. Environment evidence is incomplete on this one point by the contract's own wording; Friday permitted proceeding. Friday's own reproduction on 16.15 and 17.12 is recorded in section 9 (F-RW-3) |
| ENV-03 | **Repository origin.** Git metadata shows a repository created 2026-11-30 with one GitHub-generated commit, not a fork, no other history; nothing links it to the retired Phase 3 repository. A local clone cannot show whether history was rewritten on GitHub earlier |
| ENV-04 | **Repository is public** and its working tree holds the uncommitted OwedBook import. Outside this module; Director decides. No env file is in the repo root; none was opened |
| ENV-05 | Repository is named `cyph-v1-protos`; the contract says `cyber-pharma-protos`. Used as named; not renamed |

## 7. Exclusions

Manual Override, Medicare/contract-id reference source (V-20), payer classification (V-19), as-of-date reference lookups and effective-dated fee tables are not implemented. No vector in the ledger supplies fill dates or reference versions, so no as-of lookup was exercised. None of this is production-ready code.

## 8. Implementation assumptions for Friday to confirm

- A rate is valid when present and greater than zero (ledger Part 3: "if rate > 0"). Accepted by Friday for this prototype; see F-RW-2.
- Method is graded where the ledger states a single method (V-01, V-02, V-03, V-05, V-06, V-07, V-09, V-21, S-02), not on ties or supplied-rate rows.
- V-20's "no payer-driven arithmetic change" is shown structurally (check `STRUCT-V20`: neither calculation has a payer input). It does not test Medicare classification.

## 9. QA Lead verdict of 2026-12-01 and rework findings (added 2026-12-02)

**Verdict as relayed by the Director:** ARITHMETIC PASS; prototype exit accepted with RW-1 and RW-2 pending. It is not a Gate Q certificate. No verdict document was supplied to this module; the wording is the Director's order. Closure is Friday's decision and is not claimed here.

| ID | Finding |
|---|---|
| F-RW-1 | **An overpaid claim must be tested through the full pricing path.** The original fixtures graded negative owed only in the subtraction-only branch (`V-13b`, `calc_kind = owed_only`). No graded priced row had expected below paid, so a clamp-to-zero on owed inside either priced path would have passed all 65 original assertions. Subtraction-only coverage cannot protect against a priced-path clamp. Shown by MUT-CLAMP-OWED-01: with the clamp planted in both priced paths, every original assertion still passed, `V-13b` (subtraction-only) still returned −3.76, and only the new `V-13b#priced-path` owed failed — on both paths (0 against expected −3.76). Any Phase 5 test set needs at least one overpaid claim priced end to end |
| F-RW-2 | **Valid rate means greater than zero for this prototype.** A present rate of zero or below is treated as absent, following the ledger Part 3 formula ("if rate > 0"). The contract does not state this in words; Phase 5 must state the rule explicitly rather than inherit it from this implementation |
| F-RW-3 | **Independent reproduction by Friday.** Friday, the QA Lead, independently reproduced identical results on PostgreSQL 16.15 and 17.12. That verification is Friday's, not mine: I ran PostgreSQL 17.12 only and have no evidence of my own for 16.15. The DEV version is still not confirmed |
| F-RW-4 | **The guard's identity comparison is now exercised directly.** The original self-test case 3 was refused at login (no password for another database), so the comparison never ran. GUARD-IDENTITY-CONTROL-01 logs in successfully, read-only, to database `postgres` as the runtime role and the unmodified check refuses with exit 3 and "unexpected server identity". Side observation: the runtime role can connect to `postgres` when given a password, because PostgreSQL grants CONNECT on it to PUBLIC by default. The module never does so outside this control; the normal passfile names only the prototype database. Whether to revoke that default is an administrative choice for the Director |

All business rules listed as open in section 3 remain open. RW-1 added supplied operands, not a rule for combining payment fields.

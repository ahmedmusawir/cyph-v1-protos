# Director ruling — PROTO-MATH-VECTORS arithmetic

**Date:** 1 December 2026, Asia/Dhaka
**Ruled by:** Tony (Director)
**Recorded by:** Friday (QA Lead), prototype lab
**Scope:** PROTO-MATH-VECTORS only. This is a prototype ruling. It does not by itself amend the Phase 5 product contract; the prototype's findings carry it forward.

## The ruling, in the Director's words

> Approved for PROTO-MATH-VECTORS:
> Use NUMERIC arithmetic with decimal half-to-even rounding at five decimal places. Preserve the documented WAC truncation and final floor-to-cents steps. Keep float8 for comparison only. Record all differences and leave unresolved business rules open.

## What it means

1. The graded calculation path uses PostgreSQL NUMERIC (exact decimal) arithmetic.
2. The per-unit rate is rounded to five decimal places using decimal half-to-even.
3. The WAC per-unit step keeps its truncation to five decimals, as documented in MATH_SPEC-06.
4. The final step stays floor to cents: `floor((qty × rate + fee) × 100) / 100`.
5. A float8 (binary64) path is kept for comparison only. It is not graded.
6. Every difference between the two paths is recorded.
7. Unresolved business rules stay open. The prototype does not invent a ruling to get a green result.

## What it supersedes

For this prototype, the "binary64 fidelity" item of the August port law (MATH_SPEC-06 §9, adopted by the Findings Report §5 and plan v2.0). The other port-law items stand: five decimals before multiplication, WAC truncation, fee before the floor, no tolerance on the floor.

## Why

Desktop parity is no longer the gate; Frank's rules and Heather's review are. The QA Lead's independent sweep of 400,000 random claims found binary64 and exact decimal disagree by one cent on about 0.1% of claims. In the cases inspected, binary64 was the lower figure where the exact result is a whole cent. Example: quantity 76, rate 8.34250, fee 10.64 gives exactly 644.67; binary64 gives 644.66.

## Effect on the banked vectors

None of the current expected values in the math lab ledger (v1.0, 1 December 2026) changes under this ruling. The QA Lead recomputed V-01 to V-12, V-16, V-17, S-01 and S-02 in exact decimal with half-to-even rounding; all match the ledger to the cent. The only figure that differs between the two arithmetics is the superseded V-10 Path D value (68.24 exact, 68.23 binary64), which is history, not a graded expectation.

## Implementation caution

PostgreSQL's built-in `round(numeric, n)` rounds half away from zero, not half-to-even. The prototype needs its own half-to-even step and at least one exact-midpoint test case that tells the two modes apart.

## Still open (unchanged by this ruling)

- Fee on the usual-and-customary leg (Frank, asked 26 October).
- Negative and zero quantity handling (Coach).
- Cash override of a valid BIN+PCN match (Director/Coach).
- Definition of "paid" as total paid plus later payment (Director/Coach).
- Tie label and the blank-indicator fallback (proposed, not ruled).

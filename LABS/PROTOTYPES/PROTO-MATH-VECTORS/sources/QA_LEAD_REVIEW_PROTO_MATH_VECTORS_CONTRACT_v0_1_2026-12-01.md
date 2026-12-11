# QA Lead review — PROTO-MATH-VECTORS CONTRACT.md v0.1

**Date:** 1 December 2026, Asia/Dhaka
**Reviewer:** Friday (QA Lead)
**Reviewed:** CONTRACT.md v0.1, draft by the Architect, dated 2026-12-01
**Verdict:** ACCEPT WITH CORRECTIONS. Three required changes, one small addition. No second review round needed if they are applied as written.

## Checked and confirmed

- Ledger SHA-256 in §3 matches the supplied ledger: `b3d2763f938f19cddf43d0bf4f60d3d76a420a8a6d6528afe2bfd19d02feeb19`.
- SUP-MIDPOINT-01 derivation is correct: half-to-even gives rate 0.12344 and 134.08; half-away-from-zero gives 0.12345 and 134.09. The three helper companions are correct.
- SUP-DIVERGENCE-01 is correct: exact 644.67; binary64 gives 644.66 (scaled intermediate 64466.99999999999).
- The Director ruling is quoted verbatim and scoped to the prototype.
- The field-by-field grading table in §6 is accepted, including: V-10 not graded, V-13/V-13b graded only as signed subtraction with an explicit paid operand, V-14 and zero quantity observed only, S-01 carrying both readings.
- Exit criteria 1 to 11 are accepted, subject to the corrections below.

## Required corrections

**R1 — Row-wise and set-based paths are missing.** The prototype's agreed question is whether the examples agree with both a row-wise and a set-based database calculation. The draft never mentions it. Add: a per-row function and a set-based query, both NUMERIC, both graded against the same fixture table, plus an assertion that the two agree on every row. Add it to §5, the evidence table in §7, and exit criterion 3 or 4.

**R2 — Environment must match a recorded Director decision.** §1 and §4 describe native PostgreSQL on the Director's local machine, no container, in an "existing prototype repository" under `LABS/PROTOTYPES/PROTO-MATH-VECTORS/`. The environment agreed on 30 November was the fresh Ubuntu VM, a separate `cyber-pharma-protos` repository, and a PostgreSQL container. Either is acceptable to QA. The contract must state the actual machine, repository and module path as facts and cite the Director's decision. In both cases: no product checkouts or product credentials on the machine, and record DEV's PostgreSQL major version next to the tested version with any difference noted.

**R3 — Prove the assertions can fail.** Add one harness self-check: a separate, clearly labeled control run with one deliberately wrong expected value must be reported as FAIL with a non-zero exit. Keep it out of the graded counts.

## Small addition

**A1 — Label SUP-MIDPOINT-01 as a synthetic control and record a finding.** On the input shapes the engine will really see, an exact five-decimal midpoint cannot occur: published AAC and FUL rates carry five decimals already, and a brand WAC rate is a five-decimal number times 0.96, which never ends in an exact half at the sixth decimal (checked across two million per-unit values: zero cases). The rounding mode therefore matters only if a future feed supplies rates with more than five decimals. Put this in FINDINGS.md for Phase 4 and Phase 5.

## Not requested

No extra approval stop before the run. Fixture transcription is reviewed with the evidence, using the source mapping and fixture hashes the contract already requires.

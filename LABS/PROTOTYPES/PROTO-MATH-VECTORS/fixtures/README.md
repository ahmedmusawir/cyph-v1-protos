# Fixtures

| File | Content |
|---|---|
| `cases.csv` | 42 scenario rows covering 28 vectors: inputs, source reference, declared scenario assumption |
| `expect.csv` | 127 field expectations (69 GRADED, 36 OBSERVED, 22 NOT-APPLICABLE): grade mode, settled or reference value, open topic, source |
| `half_even_controls.csv` | 10 controls for the half-to-even primitive |
| `pbm_probe_ref.csv` | One-row synthetic reference for the V-18 BIN-only probe |
| `control/HARNESS-FAIL-CONTROL-01.csv` | The deliberately wrong value for the harness control. Not a fixture; not in the manifest below |
| `FIXTURES_SHA256.txt` | SHA-256 of the four fixture files; checked before every reset and every run |
| `history/2026-12-01_original_submission/` | `cases.csv`, `expect.csv` and manifest exactly as first submitted (40 rows / 123 expectations / 65 GRADED). Not loaded by anything |

## Source reference codes

`L3 V-xx` ledger Part 3 row · `L4` ledger Part 4 correction · `L5` Part 5 · `L6H` Part 6 §H · `L7` Part 7 · `M07 V-xx` MATH_SPEC-07 section · `C5.3`, `C6` CONTRACT v1.0 section · `hand:` worked derivation written in the row.

## Rules followed

- Every number is a decimal string loaded by `\copy` straight into a NUMERIC or text column. Nothing passes through a JSON, JavaScript or Python float.
- No expected value was produced by running the implementation. Ledger values are copied; the two V-16 rounded rates the ledger does not print (0.12322, 0.08689) carry a hand derivation in their row.
- A row with an open business topic is OBSERVED. Where the ledger offers alternatives, each is its own named scenario row (`#suffix`) with a declared assumption, so both paths and the float8 diagnostic use the same assumption.
- `paid_operand` is set only when the ledger's paid amount is unambiguous. V-02 has both `total_paid` and `payment` and no owed figure, so it has none (QA Lead confirmed NOT APPLICABLE). V-09 has a paid amount but no owed figure in the ledger, so its owed is OBSERVED (QA Lead confirmed).
- Inputs the ledger does not print: V-08 package inputs (24.90 / 100 / 1) come from MATH_SPEC-07; the zero-quantity probe inputs are invented and labeled supplemental.

## Grade modes by vector

GRADED fields: V-01..V-09 rates and money (method where the ledger states it; owed where it states it), V-11, V-12, V-13, V-13b, V-13#priced-path, V-13b#priced-path (expected and owed), V-15 status, V-16a/b/c, V-17, V-18 match status, V-21, S-02, SUP-MIDPOINT-01, SUP-DIVERGENCE-01.
OBSERVED only: V-04 and V-08 method labels, V-09 owed, V-10 (all three rows), V-14 (both rows), V-15 money representation, V-18 key and contamination rows, S-01 (both readings), S-03 (four candidate rates), SUP-ZERO-QTY-01 (both rows).
NOT APPLICABLE: V-19, V-20, and owed wherever no paid amount exists.

## Change record

| Date | Change | Authority | Manifest before → after |
|---|---|---|---|
| 2026-12-02 | Added `V-13#priced-path` and `V-13b#priced-path` to `cases.csv` (2 rows) and their `expected` and `owed` expectations to `expect.csv` (4 GRADED rows). No existing row or value was changed; `diff` against `history/` shows additions only. `half_even_controls.csv` and `pbm_probe_ref.csv` are unchanged | QA Lead rework item RW-1 (verdict of 2026-12-01), relayed by the Director | `cases.csv` `e0958236…30bf` → `a6ade0e7…0634`; `expect.csv` `2de5489e…753b` → `43cbff7e…49cd` |

The two rows use the V-02 pricing inputs (qty 90, AAC 0.28450, FUL 0.31000, generic, fee 10.64) and the paid operands the ledger supplies for V-13 (27.10) and V-13b (40.00). Values come from the QA Lead's order and the ledger (expected 36.24; owed 9.14 and −3.76), not from the implementation. The operands are supplied explicitly; the definition of paid stays open. The subtraction-only rows `V-13` and `V-13b` are kept as they were.

The original fixture hashes also remain recorded in `fixture_hashes.txt` of every 2026-12-01 evidence directory.

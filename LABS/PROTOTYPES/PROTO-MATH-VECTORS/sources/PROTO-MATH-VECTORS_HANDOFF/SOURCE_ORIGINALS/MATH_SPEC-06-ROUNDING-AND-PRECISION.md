# MATH_SPEC-06 — ROUNDING AND PRECISION

> **Where and how rounding happens: every instance, at which step, to how many places.**
> Per operator directive #2, each rule states which path it was traced from.
> **Generated:** 2026-08-09

---

## 1. The Headline: Float Arithmetic, No Decimal

**EVIDENCE — `Decimal` is not used in the money path.** A repository-wide search for `from decimal import` / `Decimal(` across `helpers/` and `pharmacybooks.py` returns exactly one hit:

```
helpers/verify_rate_dialog.py:16:from decimal import Decimal
```

That module is a UI dialog. **No pricing, benchmark, or owed-amount calculation uses `Decimal`.**

**EVIDENCE — `requirements.txt`** lists `pandas>=2.2.2,<3.0.0` and (transitively) numpy. Every money value flows through:
- Python `float` — `helpers/sqlite_db_helper.py:342-346`
- `numpy.float64` — `helpers/batch_calculator.py:1097-1114`
- SQLite `REAL` — `helpers/sqlite_db_helper.py:764` (`aac_value REAL`), `:915` (`aca_ful REAL`), `:737` (`wac REAL`)

**INFERENCE** — Every value in this system is IEEE-754 binary64. Cent-exact decimal arithmetic is not available at any layer, which is why the engine uses an explicit `floor(x * 100) / 100` idiom rather than relying on rounding behaviour. That idiom is itself float arithmetic and carries the caveat in §3.3.

---

## 2. The Complete Rounding Inventory

Ordered by position in the calculation pipeline.

| # | Step | Operation | Places | File:line | Path |
|---|---|---|---|---|---|
| 1 | WAC per-unit derivation | `CAST(x * 100000 AS INTEGER) / 100000.0` — **truncation** | 5 | `sqlite_db_helper.py:744` | schema (all) |
| 2 | AAC rate selected | `round(aac_rate, 5)` | 5 | `sqlite_db_helper.py:9789`, `:9813` | B |
| 3 | FUL rate selected | `round(ful_rate, 5)` | 5 | `sqlite_db_helper.py:9811` | B |
| 4 | Best-of-ladder rate | `round(best_rate, 5)` | 5 | `sqlite_db_helper.py:9968` | B |
| 5 | AAC rate (vectorized) | `.round(5)` | 5 | `batch_calculator.py:850` | A |
| 6 | FUL rate (vectorized) | `.round(5)` | 5 | `batch_calculator.py:848` | A |
| 7 | Fallback rate (vectorized) | `.round(5)` | 5 | `batch_calculator.py:1054` | A |
| 8 | Repair rate | `.fillna(0.0).round(5)` | 5 | `sqlite_db_helper.py:11241` | D |
| 9 | Workflow final rate | `.round(5)` | 5 | `medicaid_rate_workflow.py:1374` | E |
| 10 | **expected_paid** | `math.floor((base + fee) * 100) / 100` then `round(_, 2)` | 2 | `sqlite_db_helper.py:345-346` | B, C |
| 11 | **expected_paid** | `(np.floor((base + FIXED_FEE) * 100) / 100).round(2)` | 2 | `batch_calculator.py:1100` | A |
| 12 | **expected_paid** | `(np.floor((qty*rate + 10.64) * 100) / 100).round(2)` | 2 | `sqlite_db_helper.py:11247` | D |
| 13 | **expected_paid** | `np.floor((base + FIXED_FEE) * 100) / 100` — **no round** | — | `medicaid_rate_workflow.py:345` | E |
| 14 | **expected_paid** | `np.floor((base + FIXED_FEE) * 100) / 100` — **no round** | — | `pharmacybooks.py:6443` | F |
| 15 | **expected_paid** | `np.floor((base + FIXED_FEE) * 100) / 100` — **no round** | — | `pharmacybooks.py:7793` | F |
| 16 | **expected_paid** | `np.floor((base + FIXED_FEE) * 100) / 100` — **no round** | — | `pharmacybooks.py:7953` | F |
| 17 | **expected_paid** | `np.floor((base + FIXED_FEE) * 100) / 100` — **no round** | — | `pharmacybooks.py:8869` | F |
| 18 | **expected_paid** | `np.floor((base + FIXED_FEE) * 100) / 100` — **no round** | — | `pharmacybooks.py:13088` | F |
| 19 | new_paid | `(total_paid + payment).round(2)` | 2 | `batch_calculator.py:1106` | A |
| 20 | new_paid | `round(total + payment, 2)` | 2 | `sqlite_db_helper.py:574` | B/C |
| 21 | new_paid | `total_paid + payment` — **no round** | — | `sqlite_db_helper.py:10504` | B |
| 22 | new_paid | `total_paid + payment` — **no round** | — | `pharmacybooks.py:6499`, `:7108` | F |
| 23 | difference | `(new_paid − expected).round(2)` | 2 | `batch_calculator.py:1110` | A |
| 24 | difference | `round(total − expected, 2)` | 2 | `sqlite_db_helper.py:556` | B/C/D |
| 25 | difference | `(total_paid − expected).round(2)` | 2 | `pharmacybooks.py:7797`, `:8871`, `:13090` | F |
| 26 | difference | `total_paid − expected` — **no round** | — | `pharmacybooks.py:7959` | F |
| 27 | new_owed | `np.maximum(difference, 0).round(2)` | 2 | `batch_calculator.py:1114` | A |
| 28 | new_owed | `round(expected − new_paid, 2)` | 2 | `sqlite_db_helper.py:557` | B/C/D |
| 29 | owed (display) | `expected − new_paid` — **no round** | — | `pharmacybooks.py:6500`, `:7110` | F |
| 30 | `_finalize` inputs | `round(expected, 2)`, `round(total, 2)`, `round(new_paid, 2)` | 2 | `sqlite_db_helper.py:549-551` | B/C/D |
| 31 | Rebills total | `round(missed_total, 2)` | 2 | `pharmacybooks.py:13097` | F |
| 32 | ALDOI threshold entry | `round(float(new_value), 2)` | 2 | `pharmacybooks.py:6712` | F |
| 33 | Display formatting | `f"${value:,.2f}"` | 2 | `pharmacybooks.py:7112`, `:6689` | F |

**Thirty-three rounding/truncation operations.** Nine of them are absent where a sibling path has one.

---

## 3. Rule-by-Rule Analysis

### 3.1 Rates — round-half-even to 5 decimals

**EVIDENCE** — `helpers/sqlite_db_helper.py:9968`:
```python
rounded_rate = round(best_rate, 5)
```
**EVIDENCE** — `helpers/batch_calculator.py:850`:
```python
df.loc[use_aac, 'medicaid_rate'] = aac_rate[use_aac].round(5)
```

Python's built-in `round()` and `numpy`/`pandas` `.round()` both implement **banker's rounding** (round-half-to-even), not round-half-up. `round(0.000015, 5)` → `0.00002`; `round(0.000025, 5)` → `0.00002`.

**CLAIM** — `helpers/sqlite_db_helper.py:9657`: *"The per-unit rate is stored with 5 decimal places precision"* and `:10013`: *"medicaid_rate: Stored with 5 decimal places precision"*. Confirmed by EVIDENCE.

**Corroborating repo doc** — `MEDICAID_RATE_5_DECIMAL_IMPLEMENTATION.md` exists at the repo root (CLAIM tier).

**Amplification note:** the rate is multiplied by `qty` before the fee is added. A 5-decimal rounding error of up to 5×10⁻⁶ per unit becomes up to 4.5×10⁻⁴ on a 90-unit fill — still well below a cent, so it cannot by itself change the floored result except when the pre-floor total sits within 0.00045 of a cent boundary.

### 3.2 Money — floor to the cent, then round to 2

The canonical idiom, **EVIDENCE** `helpers/sqlite_db_helper.py:344-346`:
```python
base_amount = qty_value * rate_value
floored_total = math.floor((base_amount + fee_value) * 100) / 100
return round(floored_total, 2)
```

Three operations in sequence:

1. **`× 100`** — shift to integer cents
2. **`math.floor` / `np.floor`** — discard the fraction, **always downward**
3. **`/ 100`** then **`round(_, 2)`** — shift back and clean up float representation

**This always rounds down.** `$118.649` → `$118.64`, never `$118.65`. Applied to every claim, this systematically produces a benchmark at or below the exact value — by up to $0.0099 per claim.

**Why the `round(2)` after the floor:** `np.floor(11845.999...) / 100` can yield `118.44999999999999` in binary64. The trailing `.round(2)` normalises the representation. It is corrective, not a second rounding decision.

**⚠ `math.floor` vs `np.floor` — the same behaviour, different types.** `math.floor` returns a Python `int`; `np.floor` returns a float array. Both truncate toward negative infinity. Consistent for positive values. **For negative values both round *away* from zero** — see §6.

### 3.3 The float-boundary caveat

**INFERENCE** — `floor(x * 100)` is exact only if `x * 100` is exactly representable. It generally is not. For a base+fee total whose true value is exactly a whole cent, binary64 may represent it as fractionally below, and `floor` then drops a full cent.

Worked: a rate of `0.07` and qty `3` gives `0.21000000000000002` in binary64 — above the boundary, harmless here. The opposite case (`0.20999999999999999`) would floor to `0.20`. The engine has no epsilon guard on the floor operation at any of its nine sites.

This is stated as a property of the implementation, not as a defect claim — no instance of it materialising was found in the source.

### 3.4 ⚠ Nine sites floor without the trailing round

| Site | Path | Code |
|---|---|---|
| `medicaid_rate_workflow.py:345` | E | `np.floor((base_amount + FIXED_FEE) * 100) / 100` |
| `pharmacybooks.py:6443` | F | `floored = np.floor((base_amount + FIXED_FEE) * 100) / 100` |
| `pharmacybooks.py:7793` | F | `np.floor((base_amount + FIXED_FEE) * 100) / 100` |
| `pharmacybooks.py:7953` | F | `floored_expected = np.floor((base_amount + FIXED_FEE) * 100) / 100` |
| `pharmacybooks.py:8869` | F | `floored_expected = np.floor((base_amount + FIXED_FEE) * 100) / 100` |
| `pharmacybooks.py:13088` | F | `floored_expected = np.floor((base_amount + FIXED_FEE) * 100) / 100` |

versus the three that do round:

| Site | Path | Code |
|---|---|---|
| `sqlite_db_helper.py:345-346` | B/C | `math.floor(...) / 100` then `round(_, 2)` |
| `batch_calculator.py:1100` | A | `(np.floor(...) / 100).round(2)` |
| `sqlite_db_helper.py:11247` | D | `(np.floor(...) / 100).round(2)` |

**INFERENCE** — The un-rounded results are displayed via `f"${value:,.2f}"` formatting (`pharmacybooks.py:7112`), which rounds for presentation, so the difference is generally invisible on screen. It becomes visible when an un-rounded value is compared against a rounded stored value — e.g. `pharmacybooks.py:7411`'s `df_display['difference'].round(2) != 0` test, where a residual `1.4e-14` would survive `round(2)` as `0.0` and be filtered correctly, but an exact-equality test elsewhere would not.

### 3.5 ⚠ `new_paid` is not always rounded

| Site | Path | Rounded? |
|---|---|---|
| `batch_calculator.py:1106` | A | ✅ `.round(2)` |
| `sqlite_db_helper.py:574` | B/C | ✅ `round(_, 2)` |
| `sqlite_db_helper.py:10504` | B | ❌ `new_paid = total_paid + payment` |
| `pharmacybooks.py:6499` | F | ❌ |
| `pharmacybooks.py:7108` | F | ❌ |

**INFERENCE** — `sqlite_db_helper.py:10504` computes an un-rounded `new_paid` and immediately passes it to `_finalize_medicaid_financials`, which rounds it at `:551` (`new_paid_value = round(float(new_paid or 0.0), 2)`) before use — but the **un-rounded** value is what gets stored at `:10517` (`calculated_record['new_paid'] = new_paid`). The stored column and the value used in the arithmetic can differ in the last bits.

### 3.6 The `_finalize` triple-round

**EVIDENCE** — `helpers/sqlite_db_helper.py:549-557`:
```python
expected_value = round(float(expected_paid or 0.0), 2)
total_value    = round(float(total_paid or 0.0), 2)
new_paid_value = round(float(new_paid or 0.0), 2)
...
difference = round(total_value - expected_value, 2)
new_owed   = round(expected_value - new_paid_value, 2)
```

Inputs are rounded, then the results are rounded again — **double rounding**. Because both operands are already at 2 decimals, their difference is exact to 2 decimals in decimal terms; the outer `round` only cleans the binary representation. No compounding error is introduced here.

**Note the `or 0.0` idiom:** `float(expected_paid or 0.0)`. A value of `0` is falsy, so `0 or 0.0` → `0.0` (harmless). But `float('' or 0.0)` → `0.0` and `float(None or 0.0)` → `0.0` — this is the null-coalescing mechanism, not a rounding one.

---

## 4. Truncation — the WAC Per-Unit Column

**EVIDENCE** — `helpers/sqlite_db_helper.py:739-747`:
```sql
"WAC by Unit" REAL GENERATED ALWAYS AS (
    CASE
        WHEN pkg_size IS NOT NULL
             AND pkg_size_mult IS NOT NULL
             AND pkg_size * pkg_size_mult != 0
        THEN CAST((wac / pkg_size / pkg_size_mult) * 100000 AS INTEGER) / 100000.0
        ELSE NULL
    END
) VIRTUAL
```

```
WAC by Unit = trunc((wac / pkg_size / pkg_size_mult) × 100000) / 100000
```

**Three properties worth recording:**

1. **This is truncation, not rounding.** SQLite's `CAST(x AS INTEGER)` truncates toward zero. `1.234569` → `1.23456`, not `1.23457`. Every other 5-decimal operation in the engine (§3.1) uses banker's rounding. **The WAC path is the only one that truncates.**

2. **It is computed in SQLite, not Python.** It is a `VIRTUAL` generated column — evaluated on every read, never stored. Any port that recomputes WAC-per-unit in application code must reproduce truncation, not rounding.

3. **The guard is `pkg_size * pkg_size_mult != 0`, but the expression divides twice** — `wac / pkg_size / pkg_size_mult`. If exactly one of them is zero the product is zero and the guard fires, so division by zero is prevented. Mathematically `wac/(a*b)` and `wac/a/b` differ in float rounding by at most one ulp.

**The double rounding on the WAC path:**
```
wac / pkg_size / pkg_size_mult      → truncated to 5 dp by SQLite  (step 1)
    → × 0.96 if brand                                              (step 2)
        → round(_, 5) in Python                                    (step 3)
            → × qty, + fee, floor to cent                          (step 4)
```
Four precision operations between the raw WAC and the benchmark. AAC and FUL undergo only steps 3 and 4.

---

## 5. Comparison Tolerances (not rounding, but precision-governed)

| Tolerance | Value | Purpose | File:line |
|---|---|---|---|
| `CURRENCY_EPSILON` | `0.005` | payment-source selection; minimum-owed floor | `pharmacybooks.py:242` |
| `atol` | `0.005` | Path E's non-zero difference test | `medicaid_rate_workflow.py:355` |
| `rel_tol` | `1e-9` | update-detection equality | `sqlite_db_helper.py:432` |
| `abs_tol` | `1e-6` | update-detection equality | `sqlite_db_helper.py:432` |

**EVIDENCE** — `helpers/sqlite_db_helper.py:432`:
```python
return math.isclose(existing_numeric, new_numeric, rel_tol=1e-9, abs_tol=1e-6)
```
**EVIDENCE** — `helpers/medicaid_rate_workflow.py:352-356`:
```python
non_zero_mask = ~np.isclose(medicaid_claims['difference'].fillna(0.0), 0.0, atol=0.005)
```

**⚠ Four different zero/equality tests coexist:**

| Test | Where | Semantics |
|---|---|---|
| `np.isclose(x, 0, atol=0.005)` | `medicaid_rate_workflow.py:355` | within half a cent |
| `round(x, 2) != 0` | `pharmacybooks.py:7411` | exact after rounding |
| `x < 0` | `pharmacybooks.py:8877`, `:13092` | strict, no tolerance |
| `x > CURRENCY_EPSILON` | `pharmacybooks.py:7410` | strictly above half a cent |

**INFERENCE** — A claim underpaid by exactly $0.004 is: *actionable* under none of them; a claim underpaid by $0.006 is actionable under the workflow and the underpaid filter, and under the `< 0` tests. A claim underpaid by exactly $0.00 is excluded by `< 0` but the `round(x,2) != 0` test also excludes it. The tests mostly agree at the extremes and disagree in the half-cent band.

**GAP** — `abs_tol=1e-6` (update detection) is four orders of magnitude finer than `CURRENCY_EPSILON=0.005` (materiality). Nothing reconciles the two scales.

---

## 6. Negative Values

**INFERENCE** — `floor` rounds toward negative infinity, so for a negative base the result moves **away** from zero:
```
floor(-1.234 * 100) / 100 = floor(-123.4) / 100 = -124 / 100 = -1.24
```
i.e. a negative expected_paid is made *more* negative — the opposite of the "always favour downward" effect on positives, in magnitude terms.

**When can the base go negative?** Only via a negative `qty` (doc 02 G-01) or a negative rate. Negative rates are excluded by the `rate > 0` guards at every site (doc 02 R-11). Negative quantities are **not** excluded anywhere. Traced in doc 07 §V-14.

**No `abs()` appears in any money formula.** Searches for `abs(` in the pricing paths return only `pharmacybooks.py:13096`'s `(-df['difference']).sum()`, which negates an already-filtered negative series to report a positive total.

---

## 7. Order of Operations — Why It Matters

The single most important sequencing fact for the port:

```
❌ WRONG:  round(qty × rate, 2) + fee
❌ WRONG:  floor(qty × rate) + fee
✅ RIGHT:  floor((qty × rate + fee) × 100) / 100
```

**EVIDENCE** — `helpers/sqlite_db_helper.py:344-345`:
```python
base_amount = qty_value * rate_value
floored_total = math.floor((base_amount + fee_value) * 100) / 100
```

**The fee is added BEFORE the floor.** The unrounded product `qty × rate` carries its full float precision into the sum; only the total is floored.

Worked difference, qty=30, rate=1.23456, fee=10.64:
- Correct: `30 × 1.23456 = 37.0368`; `37.0368 + 10.64 = 47.6768`; `floor(4767.68)/100 = 47.67`
- Floor-first: `floor(3703.68)/100 = 37.03`; `37.03 + 10.64 = 47.67` — same here
- Round-first: `round(37.0368, 2) = 37.04`; `37.04 + 10.64 = 47.68` — **off by a cent**

All nine implementations in the codebase use the correct order. ✅

**Second sequencing fact:** the **rate** is rounded to 5 decimals *before* being multiplied by qty (§3.1, steps 5–9 precede step 10). A port that carries full precision into the multiplication will drift from the desktop app on large quantities.

---

## 8. Per-Path Rounding Profile

| Path | rate | expected_paid | new_paid | difference | new_owed |
|---|---|---|---|---|---|
| **A** batch | `.round(5)` | floor → `.round(2)` | `.round(2)` | `.round(2)` | `.round(2)` |
| **B** per-record | `round(,5)` | `math.floor` → `round(,2)` | ❌ none at `:10504` | `round(,2)` | `round(,2)` |
| **C** recalc | inherits | via `calculate_expected_paid` | `round(,2)` | `round(,2)` | `round(,2)` |
| **D** repair | `.round(5)` | floor → `.round(2)` | via `_finalize` | `round(,2)` | `round(,2)` |
| **E** workflow | `.round(5)` | floor, **no round** | n/a | ❌ none | n/a |
| **F** display | inherits | floor, **no round** ×5 | ❌ none | mixed | ❌ none |

---

## 9. Specification for the Port

Reproducing the desktop app's arithmetic exactly requires:

1. **Binary64 floats throughout.** Using `Decimal` will produce *different* results from the desktop app at float-boundary cases. Fidelity, not correctness, is the stated success criterion.
2. **Rate: round-half-to-even to 5 decimals**, applied after method selection and before the qty multiplication.
3. **WAC per-unit: truncate toward zero at 5 decimals** — `trunc(x × 100000) / 100000`, NOT round. Then apply ×0.96 for brand. Then apply rule 2.
4. **expected_paid: `floor((qty × rate + fee) × 100) / 100`**, fee added before the floor, then `round(_, 2)`.
5. **Zero-rate short-circuit** before any of the above: `rate > 0` else `0.0`.
6. **new_paid = round(total_paid + payment, 2)** — addition.
7. **difference / new_owed: pick a convention** — the two live conventions are catalogued in doc 02 R-18 and R-19; they cannot both be reproduced.
8. **Materiality: `> 0.005`** for the underpaid filter, `< 0` strict for rebills, `isclose(atol=0.005)` for the workflow.
9. **No epsilon guard on the floor** — the desktop app has none; adding one would diverge.

---

## 10. Findings Register

| ID | Label | Finding |
|---|---|---|
| P-01 | EVIDENCE | No `Decimal` anywhere in the money path; float/numpy/SQLite REAL throughout |
| P-02 | EVIDENCE | `"WAC by Unit"` **truncates** at 5 dp in SQL while every Python rate op **rounds** at 5 dp |
| P-03 | EVIDENCE | Six `expected_paid` sites floor without the trailing `round(2)` |
| P-04 | EVIDENCE | `new_paid` unrounded at `sqlite_db_helper.py:10504` yet stored from that variable at `:10517` |
| P-05 | EVIDENCE | Four different zero/equality tolerances: `0.005` ×2, `1e-6`, exact `< 0` |
| P-06 | EVIDENCE | `atol=0.005` duplicates `CURRENCY_EPSILON` as a bare literal in another module |
| P-07 | INFERENCE | `floor` on negatives moves away from zero; reachable only via negative `qty`, which is unguarded |
| P-08 | INFERENCE | Rate is rounded to 5 dp **before** the qty multiplication — order matters for the port |
| P-09 | EVIDENCE | Fee is added **before** the floor at all nine sites — consistent ✅ |
| P-10 | INFERENCE | No epsilon guard on any `floor` call; float-boundary cent loss is possible in principle |

---

*Related: doc 01 §7 (the three expected_paid variants), doc 03 §4 (precision constants), doc 05 §3.3 (the generated column), doc 07 (worked vectors).*

# MATH_SPEC-07 — TEST VECTORS

> **21 worked examples traced by hand from the code: input claim values → step-by-step calculation → final owed amount.**
> Per operator directive #3, every vector that touches a divergence is traced through **BOTH** paths and both outcomes are shown.
> Every arithmetic result below was computed and verified. Path labels per doc 01 §0.
> **Generated:** 2026-08-09

---

## 0. How To Read These

Each vector gives:
- **Inputs** — the claim fields and the reference rows in play
- **Trace** — each step with the file:line of the code performing it
- **Result** — the stored values
- **Divergence** — where two paths produce different numbers, both are shown

**Constants used** (doc 03): `FIXED_FEE = 10.64` (Paths A/B/D/E/F) or `11.85` (Path C) · brand WAC multiplier `0.96` · rate precision 5 dp · money floored to the cent.

**The canonical money formula** (`helpers/sqlite_db_helper.py:344-346`, `helpers/batch_calculator.py:1097-1102`):
```
expected_paid = floor((qty × medicaid_rate + FIXED_FEE) × 100) / 100     if rate > 0
              = 0.00                                                     otherwise
```

---

## V-01 — AAC hit, BRAND

**Scenario:** Brand drug with an AAC rate. FUL is never consulted (doc 02 R-03).

| Input | Value |
|---|---|
| `ndc` | 00093-7150-56 |
| `date_dispensed` | 2024-03-15 |
| `qty` | 30 |
| `total_paid` | 118.00 |
| `payment` | 0.00 |
| `aac_reference` | `aac_value = 4.15230`, effective 2024-03-13 |
| `wac_reference.generic_indicator` | `"N"` → brand |
| `ful_reference` | `aca_ful = 3.90000` (present, will be ignored) |

**Trace:**
1. AAC lookup — `sqlite_db_helper.py:9740` `COALESCE(aac_effective_date, aac_date) <= '2024-03-15'` → 2024-03-13 row → `4.15230`
2. `aac_rate > 0` → `sqlite_db_helper.py:9748` ✅
3. Generic resolution — `sqlite_db_helper.py:9717-9721`, `"N"` ∉ truthy set → `resolved_generic = False`
4. Brand short-circuit — `sqlite_db_helper.py:9786-9789` → **return `(4.1523, "AAC")`**, FUL query never executed
5. `base = 30 × 4.1523 = 124.56900000000002`
6. `floor((124.56900000000002 + 10.64) × 100)/100 = floor(13520.9)/100 = 135.20`

**Result:** `medicaid_rate = 4.1523` · `medicaid_method = "AAC"` · `expected_paid = 135.20`
`new_paid = 118.00` · Path B `difference = 118.00 − 135.20 = −17.20` · **`new_owed = 135.20 − 118.00 = 17.20`**

*Paths A and B agree on every figure here.*

---

## V-02 — AAC hit, GENERIC, FUL higher than AAC

| Input | Value |
|---|---|
| `qty` | 90 · `total_paid` 22.10 · `payment` 5.00 |
| `aac_value` | 0.28450 |
| `aca_ful` | 0.31000 |
| generic | Yes (`"Y"`) |

**Trace:**
1. AAC = 0.28450, `> 0` ✅
2. Generic → FUL is consulted — `sqlite_db_helper.py:9791-9803` → `ful_rate = 0.31000`
3. `ful_rate <= aac_rate`? `0.31 <= 0.2845` → **False** — `sqlite_db_helper.py:9809`
4. Fall through → `sqlite_db_helper.py:9813` **return `(0.2845, "AAC")`**
5. `base = 90 × 0.2845 = 25.604999999999997`
6. `floor((25.604999999999997 + 10.64) × 100)/100 = floor(3624.4999...)/100 = 36.24`

**Result:** `medicaid_rate = 0.2845` · method `"AAC"` · `expected_paid = 36.24`

**Note on step 6:** the true product is 25.605; binary64 renders it 25.604999999999997, so `× 100` gives 3624.4999… and `floor` yields 3624 → **36.24**. Had the value been exactly 25.605, the result would be identical (`floor(3624.5) = 3624`). The float representation does not change the answer here — but this is precisely the boundary class described in doc 06 §3.3.

*Continued in V-13 for the owed calculation.*

---

## V-03 — AAC hit, GENERIC, FUL LOWER — FUL wins

| Input | Value |
|---|---|
| `qty` | 90 · `total_paid` 25.00 |
| `aac_value` | 0.28450 |
| `aca_ful` | 0.19200 |
| generic | Yes |

**Trace:**
1. AAC = 0.28450 ✅ · generic ✅
2. FUL = 0.19200
3. `0.192 <= 0.2845` → **True** — `sqlite_db_helper.py:9809`; Path A equivalent `batch_calculator.py:845`
4. **return `(0.192, "FUL")`**
5. `base = 90 × 0.192 = 17.28`
6. `floor((17.28 + 10.64) × 100)/100 = floor(2792.0)/100 = 27.92`

**Result:** `medicaid_rate = 0.192` · method **`"FUL"`** · `expected_paid = 27.92`
`difference = 25.00 − 27.92 = −2.92` · `new_owed = 27.92 − 25.00 = 2.92`

*Paths A and B agree.*

---

## V-04 — EXACT TIE, FUL == AAC (generic)

**Purpose:** confirms the `<=` tiebreak.

| Input | Value |
|---|---|
| `qty` | 60 · `aac_value` 0.25000 · `aca_ful` 0.25000 · generic Yes |

**Trace:**
1. `ful_rate <= aac_rate` → `0.25 <= 0.25` → **True**
2. **return `(0.25, "FUL")`** — the rate is identical but the method is recorded as FUL, not AAC
3. `base = 60 × 0.25 = 15.0` · `floor((15.0 + 10.64) × 100)/100 = 25.64`

**Result:** `medicaid_rate = 0.25` · method **`"FUL"`** · `expected_paid = 25.64`

*Paths A (`batch_calculator.py:845`) and B (`sqlite_db_helper.py:9809`) both use `<=` and both label it FUL. Consistent.*

---

## V-05 — AAC MISS → GWAC (generic)

| Input | Value |
|---|---|
| `qty` | 30 · `total_paid` 50.00 |
| `aac_reference` | no row on or before dispense date |
| `wac_reference` | `wac = 148.50`, `pkg_size = 100`, `pkg_size_mult = 1`, `generic_indicator = "Y"` |
| `ful_reference` | no row |

**Trace:**
1. AAC lookup → nothing — `sqlite_db_helper.py:9814-9816`
2. `should_wait_for_aac_data` evaluated and **discarded** (doc 05 §1.4) — no effect
3. WAC per-unit, computed by the SQLite generated column — `sqlite_db_helper.py:744`:
   `trunc((148.50 / 100 / 1) × 100000) / 100000 = trunc(148500.0)/100000 = 1.485`
4. `"Y"` ∈ `{Y, YES, G, GENERIC, 1, TRUE}` → generic — `sqlite_db_helper.py:9934`
5. `wac_rate = 1.485`, method `"GWAC"` — `sqlite_db_helper.py:9938-9940` (no multiplier)
6. `available_rates = [(1.485, "GWAC")]`; FUL absent
7. `min(...)` → `round(1.485, 5) = 1.485` — `sqlite_db_helper.py:9967-9968`
8. `base = 30 × 1.485 = 44.550000000000004`
9. `floor((44.550000000000004 + 10.64) × 100)/100 = floor(5519.000000000001)/100 = 55.19`

**Result:** `medicaid_rate = 1.485` · method `"GWAC"` · `expected_paid = 55.19`
`difference = 50.00 − 55.19 = −5.19` · `new_owed = 5.19`

---

## V-06 — AAC MISS → BWAC (brand, the 0.96 multiplier)

**Purpose:** full four-step precision chain (doc 06 §4).

| Input | Value |
|---|---|
| `qty` | 30 · `total_paid` 800.00 |
| `wac_reference` | `wac = 892.34`, `pkg_size = 30`, `pkg_size_mult = 1`, `generic_indicator = "N"` |

**Trace:**
1. AAC miss
2. Raw quotient: `892.34 / 30 / 1 = 29.744666666666667`
3. SQL truncation — `sqlite_db_helper.py:744`: `trunc(29.744666666666667 × 100000)/100000 = trunc(2974466.666…)/100000` → **`29.74466`** *(note: truncated, not rounded — rounding would give 29.74467)*
4. `"N"` ∉ truthy set → brand — `sqlite_db_helper.py:9943`
5. `wac_rate = 29.74466 × 0.96 = 28.554873599999997` — `sqlite_db_helper.py:9944`
6. `round(28.554873599999997, 5) = 28.55487` — `sqlite_db_helper.py:9968`
7. method `"BWAC"`
8. `base = 30 × 28.55487 = 856.6461`
9. `floor((856.6461 + 10.64) × 100)/100 = floor(86728.61)/100 = 867.28`

**Result:** `medicaid_rate = 28.55487` · method `"BWAC"` · `expected_paid = 867.28`
`difference = 800.00 − 867.28 = −67.28` · `new_owed = 67.28`

**⚠ Port note:** if step 3 rounds instead of truncating, the per-unit becomes 29.74467, the BWAC rate 28.55488, the base 856.6464 and expected_paid still 867.28 — the cent survives here, but the stored `medicaid_rate` differs.

---

## V-07 — AAC MISS → FUL vs GWAC, FUL lower

| Input | Value |
|---|---|
| `qty` | 100 · `total_paid` 26.00 |
| `aca_ful` | 0.18500 |
| `wac_reference` | `wac = 24.90`, `pkg_size = 100`, `mult = 1`, `generic_indicator = "Y"` |

**Trace:**
1. AAC miss
2. WAC per-unit: `trunc((24.90/100/1) × 100000)/100000 = 0.249` → GWAC candidate `(0.249, "GWAC")` — appended **first**, `sqlite_db_helper.py:9948`
3. Generic → FUL eligible — `sqlite_db_helper.py:9960-9962` → candidate `(0.185, "FUL")` appended **second**
4. `min([(0.249,'GWAC'), (0.185,'FUL')], key=item[0])` → `(0.185, 'FUL')`
5. `round(0.185, 5) = 0.185`
6. `base = 100 × 0.185 = 18.5` · `floor((18.5 + 10.64)×100)/100 = 29.14`

**Result:** `medicaid_rate = 0.185` · method `"FUL"` · `expected_paid = 29.14`
`difference = 26.00 − 29.14 = −3.14` · `new_owed = 3.14`

*Path A reaches the same result via `lowest_rate = min(0.185, 0.249)` and the `ful <= wac` tiebreak (`batch_calculator.py:1028-1043`).*

---

## V-08 ⚠ — EXACT TIE, FUL == GWAC — **DIVERGENCE D-03**

**Purpose:** isolates the `min()` first-wins vs explicit-tiebreak difference (doc 01 §6.2).

| Input | Value |
|---|---|
| `qty` | 100 |
| `aca_ful` | 0.24900 |
| WAC per-unit | 0.24900 (`wac = 24.90`, `pkg_size = 100`, `mult = 1`), generic `"Y"` |

**Path B trace** (`sqlite_db_helper.py:9948`, `:9962`, `:9967`):
```
available_rates = [(0.249, "GWAC"),   ← appended first, line 9948
                   (0.249, "FUL")]     ← appended second, line 9962
min(..., key=lambda item: item[0])  →  Python min returns the FIRST minimum
                                    →  (0.249, "GWAC")
```

**Path A trace** (`batch_calculator.py:1031-1037`):
```
where(ful.notna() & wac.notna(),
      where(ful <= wac, 'FUL', wac_method), ...)
0.249 <= 0.249  →  True  →  'FUL'
```

| | Path A (import) | Path B (per-record) |
|---|---|---|
| `medicaid_rate` | **0.249** | **0.249** |
| `medicaid_method` | **`"FUL"`** | **`"GWAC"`** |
| `expected_paid` | 35.54 | 35.54 |

`base = 100 × 0.249 = 24.9` · `floor((24.9 + 10.64)×100)/100 = 35.54`

**The dollar figure is identical; the method label is not.** This matters because Path E selects its formula from the method string (`medicaid_rate_workflow.py:340`, `.str.contains('WAC')`) — see V-11. A claim labelled `GWAC` by Path B and later processed by Path E loses its quantity multiplier; the same claim labelled `FUL` by Path A does not.

---

## V-09 — BRAND, AAC MISS, FUL present but EXCLUDED

**Purpose:** confirms FUL is dropped for brands even when it would win.

| Input | Value |
|---|---|
| `qty` | 60 · `total_paid` 430.00 |
| `aca_ful` | 5.00000 (lower than the WAC-derived rate) |
| `wac_reference` | `wac = 450.00`, `pkg_size = 60`, `mult = 1`, `generic_indicator = "N"` |

**Trace:**
1. AAC miss
2. WAC per-unit: `trunc((450.00/60/1) × 100000)/100000 = 7.5`
3. Brand → `wac_rate = 7.5 × 0.96 = 7.2`, method `"BWAC"` — candidate appended
4. FUL check — `sqlite_db_helper.py:9957-9959`: `resolved_generic_fallback is False` → **`[FUL SKIPPED] Brand drug detected`**. The 5.00000 FUL is **not** appended.
5. `available_rates = [(7.2, "BWAC")]` → `min` → `(7.2, "BWAC")`
6. `base = 60 × 7.2 = 432.0` · `floor((432.0 + 10.64)×100)/100 = 442.64`

**Result:** `medicaid_rate = 7.2` · method `"BWAC"` · `expected_paid = 442.64`

**Had FUL been eligible**, the rate would have been 5.00 and `expected_paid = floor((300 + 10.64)×100)/100 = 310.64` — a **$132.00 difference**. The brand exclusion is not a rounding-scale rule.

*Path A reaches the same outcome via `fallback_claims.loc[is_brand, 'ful_rate'] = np.nan` (`batch_calculator.py:1022-1024`).*

---

## V-10 ⚠ — BLANK WAC INDICATOR — **DIVERGENCE D-02**

| Input | Value |
|---|---|
| `qty` | 100 |
| `wac_reference` | `wac = 60.00`, `pkg_size = 100`, `mult = 1`, **`generic_indicator = ""`** (blank) |
| claim `drug_is_generic` | **True** |
| AAC / FUL | absent |

WAC per-unit: `trunc((60.00/100/1) × 100000)/100000 = 0.6`

**Path A** (`batch_calculator.py:990-995`) — `has_indicator = False` → fall back to the claim flag → **generic**:
```
wac_rate = 0.6          method = "GWAC"
base = 100 × 0.6 = 60.0
expected_paid = floor((60.0 + 10.64) × 100)/100 = 70.64
```

**Path D** (`sqlite_db_helper.py:11192-11194`) — no `has_indicator` guard; `""` ∉ truthy set → **brand**:
```
wac_rate = 0.6 × 0.96 = 0.576       method = "BWAC"
base = 100 × 0.576 = 57.6
expected_paid = floor((57.6 + 10.64) × 100)/100 = 68.24
```

*(computed: `floor(6824.000000000001)/100` → 68.24)*

| | Path A / Path B | Path D (Medicaid repair) |
|---|---|---|
| method | `GWAC` | `BWAC` |
| rate | 0.6 | 0.576 |
| `expected_paid` | **70.64** | **68.24** |
| Δ | — | **−$2.40** |

A generic drug loses 4% of its benchmark by passing through the Medicaid batch repair.

---

## V-11 ⚠⚠ — QUANTITY MULTIPLIER SKIPPED — **DIVERGENCE D-04**

**The largest arithmetic divergence in the engine.** Doc 02 R-14.

| Input | Value |
|---|---|
| `qty` | 90 |
| `medicaid_rate` | 1.20000 |
| `medicaid_method` | `"GWAC"` |
| `total_paid` | 100.00 |

**Every path except E** — `sqlite_db_helper.py:344`, `batch_calculator.py:1097`, `sqlite_db_helper.py:11247`, `pharmacybooks.py:6442`/`7790`/`7952`/`8868`/`13087`:
```
base = 90 × 1.2 = 108.0
expected_paid = floor((108.0 + 10.64) × 100)/100 = floor(11864.0)/100 = 118.64
difference = 100.00 − 118.64 = −18.64
new_owed   = 118.64 − 100.00 = 18.64
```

**Path E** — `medicaid_rate_workflow.py:340-347`:
```
wac_mask = "GWAC".upper().contains("WAC")  →  True
base = medicaid_rate = 1.2          ← qty is DISCARDED
expected_paid = floor((1.2 + 10.64) × 100)/100 = floor(1184.0)/100 = 11.84
difference = 100.00 − 11.84 = +88.16     ← reads as a large OVERPAYMENT
```

| | All other paths | Path E |
|---|---|---|
| `expected_paid` | **118.64** | **11.84** |
| `difference` | −18.64 (underpaid) | +88.16 (overpaid) |
| Ratio | — | **10.0×** |

**The sign of the finding inverts.** Under Path E this claim is not merely mispriced — it is classified as the opposite kind of exception. At qty=90 the ratio is ~10×; at qty=30 it would be ~3.4×; the divergence scales with quantity.

**Note:** the same claim labelled `"FUL"` or `"AAC"` takes the `qty_component` branch in Path E and agrees with everyone else. Only WAC-method claims diverge — which is why V-08's method-label divergence has money consequences.

---

## V-12 ⚠⚠ — THE TWO DISPENSING FEES — **DIVERGENCE R-15**

**Same claim, before and after a manual field edit.**

| Input | Value |
|---|---|
| `qty` | 90 · `medicaid_rate` 0.28450 · method `"AAC"` · `total_paid` 22.10 · `payment` 0.00 |

**At import — Path A** (`batch_calculator.py:80`, `:1100`), fee = **10.64**:
```
base = 90 × 0.2845 = 25.604999999999997
expected_paid = floor((25.604999999999997 + 10.64) × 100)/100 = 36.24
new_owed (Path B convention) = 36.24 − 22.10 = 14.14
```

**After the operator edits any field on this claim — Path C** (`pharmacybooks.py:1576` → `sqlite_db_helper.py:3662`), fee = **11.85**:
```
base = 90 × 0.2845 = 25.604999999999997
expected_paid = floor((25.604999999999997 + 11.85) × 100)/100 = floor(3745.4999...)/100 = 37.45
new_owed = 37.45 − 22.10 = 15.35
```

| | Import (A) | After edit (C) | Δ |
|---|---|---|---|
| `expected_paid` | **36.24** | **37.45** | **+1.21** |
| `new_owed` | 14.14 | 15.35 | +1.21 |

**No input changed.** The claim was touched, and its owed amount rose by exactly the fee difference. Across a book of 1,000 edited claims this is $1,210 of movement with no underlying cause.

---

## V-13 ⚠⚠ — THE OWED SIGN INVERSION — **DIVERGENCE R-19**

**Purpose:** the same underpaid claim under both conventions. Doc 02 R-18/R-19.

| Input | Value |
|---|---|
| `expected_paid` | 36.24 (from V-02) |
| `total_paid` | 22.10 |
| `payment` | 5.00 |

`new_paid = round(22.10 + 5.00, 2) = 27.10` — both paths agree (R-17)

**Path A** — `batch_calculator.py:1110`, `:1114`:
```
difference = round(27.10 − 36.24, 2) = −9.14
new_owed   = round(max(−9.14, 0), 2) =  0.00     ← clamped away
```

**Paths B / C / D** — `sqlite_db_helper.py:556-557`:
```
difference = round(22.10 − 36.24, 2) = −14.14    ← uses total_paid, EXCLUDES the payment
new_owed   = round(36.24 − 27.10, 2) =   9.14    ← positive, correct for "still owed"
```

**Path F display** — `pharmacybooks.py:7110`: `current_owed = 36.24 − 27.10 = 9.14` ✅ matches B/C/D

| | Path A (import) | Paths B/C/D/F |
|---|---|---|
| `difference` | **−9.14** | **−14.14** |
| `new_owed` | **0.00** | **9.14** |

**Two failures at once:**
1. `difference` differs by exactly the payment amount ($5.00) because Path A uses `new_paid` and the others use `total_paid`.
2. `new_owed` is **$0.00 under Path A** for a claim that is genuinely owed $9.14. Path A's `max(new_paid − expected, 0)` is positive only when the pharmacy was **overpaid** — the inverse of what the column name means and of what every other path stores.

**Which value is on disk depends on which code last wrote the row.**

---

## V-13b — The same divergence on an OVERPAID claim

| Input | `expected_paid` 36.24 · `total_paid` 40.00 · `payment` 0.00 |

`new_paid = 40.00`

| | Path A | Paths B/C/D |
|---|---|---|
| `difference` | `40.00 − 36.24 = +3.76` | `40.00 − 36.24 = +3.76` ✅ agree |
| `new_owed` | `max(3.76, 0) = **+3.76**` | `36.24 − 40.00 = **−3.76**` |

With no payment recorded, `difference` agrees. `new_owed` is exactly sign-inverted. **The two conventions agree on `difference` only when `payment == 0`.**

---

## V-14 — NEGATIVE QUANTITY (the reversal proxy) — **GAP G-01/G-02**

**There is no reversal handling in this codebase** (doc 02 G-02). The nearest reachable behaviour is a negative `qty`, which nothing guards against.

| Input | `qty` = **−90** · `medicaid_rate` 0.28450 · method `"AAC"` · `total_paid` −22.10 |

**Trace:**
1. `pd.to_numeric(qty).fillna(0)` — `batch_calculator.py:1079` — passes `−90` through unchanged
2. `base = −90 × 0.2845 = −25.604999999999997`
3. `rate > 0` guard — `batch_calculator.py:1099` — the **rate** is 0.2845, so the guard **passes**. The negative base is not caught.
4. `floor((−25.604999999999997 + 10.64) × 100)/100 = floor(−1496.4999…)/100 = −1497/100 = **−14.97**`

**Result:** `expected_paid = −14.97`

**Two observations:**
- `floor` on a negative moves **away** from zero (doc 06 §6): the exact value is −14.965, and the result is −14.97, not −14.96.
- `difference = −22.10 − (−14.97) = −7.13` → reads as underpaid → `new_owed = −14.97 − (−22.10) = 7.13`. **A reversal, entered as a negative-quantity claim, generates a positive owed amount of $7.13.**

**GAP** — Whether reversals are entered this way, filtered upstream, or simply never occur could not be determined from the source. Doc 08 Q-19.

---

## V-15 — ZERO RATE / TAKE ACTION

| Input | `qty` 100 · `medicaid_rate` 0.0 · method `"Take Action"` · `total_paid` 45.00 |

**Path B/C/D** — `sqlite_db_helper.py:322-333`, `:547-554`:
1. `_method_indicates_take_action("Take Action")` → `"take action".startswith("take action")` → **True**
2. `_should_suppress_expected` → `(True, 0.0)`
3. `_finalize_medicaid_financials` → **`return 0.0, 0.0, 0.0`**

**Path A** — `batch_calculator.py:1098-1102`, `:1116-1118`:
1. `rate > 0`? `0.0 > 0` → False → `expected_paid = 0.0`
2. `difference = round(45.00 − 0.0, 2) = 45.00`
3. `new_owed = max(45.00, 0) = 45.00`
4. **Zero-rate clamp** at `:1116-1118` → `difference = 0.0`, `new_owed = 0.0`

**Result — both paths: `expected_paid = 0.00` · `difference = 0.00` · `new_owed = 0.00`** ✅

*The clamp at `batch_calculator.py:1116-1118` is what makes Path A agree; without it this claim would report a $45.00 overpayment.*

---

## V-16 — FIVE-DECIMAL ROUNDING CHANGES THE CENT

**Purpose:** demonstrates that rate precision is not cosmetic (doc 06 §3.1, §7).

| Input | `qty` 90 · raw computed rate **0.1522224** (7 dp, e.g. from a WAC division) |

**With the rate rounded to 5 dp first** (what the code does — `batch_calculator.py:850`):
```
round(0.1522224, 5) = 0.15222
base = 90 × 0.15222 = 13.6998
expected_paid = floor((13.6998 + 10.64) × 100)/100 = floor(2433.98)/100 = 24.33
```

**Carrying full precision into the multiplication** (what a naive port would do):
```
base = 90 × 0.1522224 = 13.700016
expected_paid = floor((13.700016 + 10.64) × 100)/100 = floor(2434.0016)/100 = 24.34
```

| | Code behaviour | Naive port | Δ |
|---|---|---|---|
| `expected_paid` | **24.33** | **24.34** | **$0.01** |

**Two further verified instances:** raw `0.1232246` → 21.72 (code) vs 21.73 (full precision); raw `0.086888` → 18.46 (code) vs 18.45 (full precision) — note the error goes in **both** directions.

**Port requirement:** round the rate to 5 decimals **before** multiplying by quantity.

---

## V-17 — FLOOR BOUNDARY, BINARY REPRESENTATION

**Purpose:** documents the float-boundary class from doc 06 §3.3.

| Input | `qty` 3 · `medicaid_rate` 0.07 |

```
3 × 0.07 = 0.21000000000000002        ← binary64, ABOVE the true 0.21
(0.21000000000000002 + 10.64) × 100 = 1085.0000000000002
floor(1085.0000000000002) = 1085
expected_paid = 10.85
```

**Result: `expected_paid = 10.85`** — correct here, because the representation error lands *above* the boundary.

Had the product rendered as `0.20999999999999999`, the sum would be `1084.9999…`, `floor` would give `1084`, and the result would be **10.84** — a cent lost. **No site in the engine guards against this** (nine `floor` calls, zero epsilons). A port that adds a tolerance will diverge from the desktop app.

---

## V-18 — BIN 004146 → pbm_key

**Purpose:** the exact key strings for the flagship BIN (doc 04 §5).

| Input | `bin = "004146"` · `pcn = ""` · `payer_type = "Medicaid"` |

**Normalisation** — `helpers/pbm_utils.py:104-108`: `"004146"`.isdigit() → True → `lstrip('0')` → **`"4146"`**

**Path A key** — `batch_calculator.py:466-479` → `generate_pbm_key_string(bin_value="4146", pcn_value="", group_value="", network_id_value="", match_type="pbm")`
→ `helpers/payer_type_matcher.py:373-401`, empty values omitted, `sort_keys=True`:
```json
{"bin": "4146", "match_type": "pbm"}
```

**Backfill migration key** — `pbm_key_backfill_migration.py:175-177`, hardcoded `bin_norm == '4146'` branch — **identical output**.

**pbm_info side** — `helpers/pbm_utils.py:196`: `build_pbm_key('004146', matching_type=1)` → **`"4146"`** (a bare hyphen-free string, not JSON).

**Other key forms verified:**
| Case | Output |
|---|---|
| BIN+PCN match | `{"bin": "610279", "match_type": "pbm", "pcn": "1234"}` |
| Cash | `{"match_type": "cash"}` |
| No match | `{"match_type": "none"}` |
| Medicare | `{"bin": "610097", "contract_id": "h1234", "match_type": "medicare", "pcn": "9999"}` |

**⚠ Contamination case** — `bin = "'004146"` (Excel apostrophe, doc 04 §6.2): `"'004146".isdigit()` → **False** → the zero-strip is skipped → normalised value stays **`"'004146"`** → never equals `"4146"` → **no PBM match**, `payer_type = ''`, claim lands in no dollar tab.

---

## V-19 — CASH DETECTION OVERRIDES A GOOD PBM MATCH

| Input | `bin = "610279"` · `pcn = "1234"` · `insurance_description = ""` (blank) |

**Trace:**
1. **Step 2** PBM matching — `batch_calculator.py:437-461` — BIN+PCN match found → `payer_type = "Commercial"`, `match = "BIN+PCN"`
2. **Step 4** cash detection — `batch_calculator.py:551`, `:565`:
   ```
   insurance_blank = True
   cash_mask = contains_cash | missing_identifiers | insurance_blank  →  True
   ```
3. `batch_calculator.py:592-595` — **overwrite**: `payer_type = "Cash"`, `match = "Cash"`, `pbm_name = ""`, `pbm_key = {"match_type": "cash"}`

**Result:** a claim with a valid BIN, a valid PCN and a successful PBM match is reclassified as Cash **solely because the insurance description field is empty**. It then appears in no Commercial, Federal or Medicaid total (`pharmacybooks.py:7071`, `:7117`, `:13079`) and is never pursued.

*Note: `"nan"`, `"none"` and `"null"` are normalised to blank first (`batch_calculator.py:546`), so those literal strings trigger this too.*

---

## V-20 — MEDICARE OVERRIDES PBM, AND TRICARE BECOMES FEDERAL

| Input | `bin = "610097"` · `pcn = "9999"` · `contract_id = "H1234"` |
| Medicare list row | matching BIN+PCN+contract_id, `payer_type = "Tricare"` |
| PBM table row | same BIN, `payer_type = "Commercial"` |

**Trace:**
1. **Step 2** PBM → `payer_type = "Commercial"`
2. **Step 3** Medicare, stage 1 (BIN+PCN+contract_id) — `batch_calculator.py:649-654` → matched
3. `batch_calculator.py:677`: `.replace(['Medicare','Tricare'], 'Federal')` → **`payer_type = "Federal"`**
4. Key rewritten — `batch_calculator.py:718-739`: existing JSON parsed, `match_type` set to `"medicare"`, empties dropped, re-serialised →
   ```json
   {"bin": "610097", "contract_id": "h1234", "match_type": "medicare", "pcn": "9999"}
   ```
5. `pbm_name` defaulted — `:762`: `.replace('', 'Medicare')`

**Result:** `payer_type = "Federal"` · claim moves from the Commercial tab to the Federal tab. **No money value changes** — only tab membership and therefore which export it reaches.

---

## V-21 ⚠ — GENERIC RESOLUTION DISAGREEMENT — **DIVERGENCE D-01**

**Purpose:** isolates the AAC-present generic-source split (doc 01 §3.3, doc 02 R-05).

| Input | Value |
|---|---|
| `qty` | 90 |
| claim `drug_is_generic` | **True** |
| `wac_reference.generic_indicator` | **`"N"`** (brand) |
| `aac_value` | 0.28450 |
| `aca_ful` | 0.19200 |

**Path B** — `sqlite_db_helper.py:9731`, `:9786-9789`. `_resolve_generic_indicator` reads the WAC table → `"N"` → `False` → **brand**:
```
Brand short-circuit  →  return (0.2845, "AAC")
base = 90 × 0.2845 = 25.604999999999997
expected_paid = 36.24
```

**Path A** — `batch_calculator.py:838-845`. `is_generic_flag` reads only `drug_is_generic` → **True** → generic:
```
use_ful_with_aac = has_aac & has_ful & True & (0.192 <= 0.2845)  →  True
rate = 0.192, method = "FUL"
base = 90 × 0.192 = 17.28
expected_paid = 27.92
```

| | Path A (import) | Path B (per-record) | Δ |
|---|---|---|---|
| method | `FUL` | `AAC` | — |
| rate | 0.192 | 0.2845 | — |
| `expected_paid` | **27.92** | **36.24** | **$8.32** |
| `new_owed` (total_paid = 25.00) | 2.92 | 11.24 | **$8.32** |

The same claim, the same reference data, the same day — priced $8.32 apart depending on which code path ran. **This divergence only appears when AAC is present**; in the no-AAC fallback both paths consult the WAC indicator (`batch_calculator.py:985-996`) and agree.

---

## 22. Coverage Against the Briefing

| Required case | Vector |
|---|---|
| AAC-hit brand | V-01 |
| AAC-hit generic | V-02, V-03, V-04 |
| AAC-miss WAC-derived | V-05 (GWAC), V-06 (BWAC), V-09 |
| FUL case | V-03, V-04, V-07, V-08 |
| BIN 004146 case | V-18 |
| Zero-quantity / reversal | V-14 (negative qty), V-15 (zero rate) |
| Every doc-02 branch that changes the outcome | V-08 (D-03), V-10 (D-02), V-11 (D-04), V-12 (R-15), V-13/V-13b (R-18/R-19), V-21 (D-01), V-19 (R-20), V-20 (R-21) |
| Precision behaviour | V-16, V-17, V-06 |

---

## 23. Divergence Impact Summary

| Vector | Divergence | Magnitude on the worked example |
|---|---|---|
| V-11 | Path E drops `qty` for WAC methods | **10.0×** — $118.64 vs $11.84, sign of the finding inverts |
| V-21 | Generic source differs when AAC present | **$8.32** on one 90-unit claim |
| V-10 | Blank WAC indicator → brand in Path D | **$2.40** (4% of the benchmark) |
| V-13 | `new_owed` sign inverted | **$9.14 vs $0.00** — the entire owed amount disappears |
| V-12 | Fee 10.64 vs 11.85 | **$1.21** per claim, on edit |
| V-16 | Rate rounding order | **$0.01** per claim, both directions |
| V-08 | Tie method label | $0.00 directly — but feeds V-11 |

---

*Related: doc 01 (methods), doc 02 (branch rules), doc 03 (constants), doc 06 (precision), doc 08 (questions).*

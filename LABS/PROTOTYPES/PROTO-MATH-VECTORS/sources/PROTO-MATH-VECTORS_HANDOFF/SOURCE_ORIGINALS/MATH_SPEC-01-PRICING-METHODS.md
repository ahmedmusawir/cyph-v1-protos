# MATH_SPEC-01 — PRICING METHODS

> **Mission:** MATH_SPEC extraction, pharmacybooks-desktop
> **Scope:** Every pricing method that produces a benchmark (per-unit) rate, its formula, inputs, preference order, and when it applies vs. is skipped.
> **Doctrine:** EVIDENCE / INFERENCE / CLAIM / GAP / QUESTION. No synthesis. No recommendations.
> **Generated:** 2026-08-09

---

## 0. Read This First — There Are Six Execution Paths, Not One

Per operator directive #2, every formula below states **which path it was traced from**. The engine has six distinct implementations of "price a claim." They do not all agree.

| Path | Label used in this document | Location | Entered from |
|---|---|---|---|
| **A** | VECTORIZED-BATCH | `helpers/batch_calculator.py` — `BatchCalculator.calculate_batch` (:103) | File import (`helpers/data_importer.py:886`), API sync (`helpers/api_db_helper.py:1945`), batch prepare (`helpers/sqlite_db_helper.py:9045`) |
| **B** | PER-RECORD-SQL | `helpers/sqlite_db_helper.py` — `calculate_medicaid_rate` (:~9628) + `calculate_user_data_columns` (:9983) | Per-record calculation / cache miss |
| **C** | SCRIPT-RECALC | `helpers/sqlite_db_helper.py` — `recalculate_script_fields` (:3643) | Manual field edit (`pharmacybooks.py:1576`) |
| **D** | MEDICAID-REPAIR | `helpers/sqlite_db_helper.py` (:~11100–11267) | Medicaid batch repair |
| **E** | WORKFLOW | `helpers/medicaid_rate_workflow.py` (:330–350) | Medicaid portal workflow claim identification |
| **F** | DISPLAY-RECOMPUTE | `pharmacybooks.py` (:6443, :7793, :7953, :8869, :13088) | Dashboard tab rendering, opportunity badges |

**EVIDENCE** — Path A entry point, `helpers/data_importer.py:886`:
```python
calculated_df = self.batch_calculator.calculate_batch(records_df, verbose=False)
```

---

## 1. The Method Vocabulary

**EVIDENCE** — `helpers/sqlite_db_helper.py:9664-9666` documents the return contract of `calculate_medicaid_rate`:
```
Returns:
    Tuple of (per_unit_rate, method_name) where:
    - per_unit_rate: Rate rounded to 5 decimal places
    - method_name: "AAC", "FUL", "GWAC", "BWAC", or "Take Action"
```

Five methods are documented there. **Two more are assigned elsewhere in the same file and are absent from that list:**

| Method | Meaning | Where assigned | Documented at 9666? |
|---|---|---|---|
| `AAC` | Actual Acquisition Cost — direct lookup | `sqlite_db_helper.py:9789`, `:9813`; `batch_calculator.py:851` | ✅ |
| `FUL` | Federal Upper Limit | `sqlite_db_helper.py:9811`, `:9962`; `batch_calculator.py:849`, `:1035` | ✅ |
| `GWAC` | Generic WAC (per-unit, no multiplier) | `sqlite_db_helper.py:9940`, `:11214`; `batch_calculator.py:1008` | ✅ |
| `BWAC` | Brand WAC (per-unit × 0.96) | `sqlite_db_helper.py:9945`, `:11214`; `batch_calculator.py:1008` | ✅ |
| `Take Action` | No rate obtainable — suppresses all money output | `sqlite_db_helper.py:9977`, `:9981`, `:11235` | ✅ |
| **`Manual Override`** | Operator hand-edited the rate; preserved verbatim | `sqlite_db_helper.py:10386` | ❌ **GAP** |
| **`Legacy`** | Enhanced calc found nothing but a pre-existing `medicaid_rate` value was present | `sqlite_db_helper.py:10398` | ❌ **GAP** |

**GAP** — `Manual Override` and `Legacy` are live method values written to `medicaid_record['medicaid_method']` but are NOT listed in the method contract at `sqlite_db_helper.py:9666`. A consumer written against that docstring would not handle them.

**EVIDENCE** — `helpers/sqlite_db_helper.py:10383-10398`:
```python
if medicaid_rate_manually_edited and existing_medicaid_rate > 0:
    medicaid_rate_value = existing_medicaid_rate
    medicaid_method = "Manual Override"
else:
    medicaid_rate_value, medicaid_method = self.calculate_medicaid_rate(calculated_record)
    if medicaid_rate_value == 0.0 and calculated_record.get('medicaid_rate'):
        medicaid_rate_value = float(calculated_record.get('medicaid_rate', 0) or 0)
        medicaid_method = "Legacy"
```

**GAP** — Path A (VECTORIZED-BATCH) never assigns `Manual Override` or `Legacy`. `batch_calculator.py:801-802` initialises `medicaid_method = ''` and only ever writes `'AAC'`, `'FUL'`, `'GWAC'`, `'BWAC'`. **A manually-overridden rate is not protected on the import path** — see doc 02 §7.

**GAP** — A method named `"Portal"` exists only inside commented-out code (`sqlite_db_helper.py:9779`, `:9855`). It is not reachable. Portal scraping is documented as disabled at `sqlite_db_helper.py:9641-9643`.

---

## 2. Method 1 — AAC (Actual Acquisition Cost)

### 2.1 Formula

**EVIDENCE** — There is no arithmetic. AAC is a **direct per-unit lookup**, used as-is:

Path B, `helpers/sqlite_db_helper.py:9748-9749`, `:9789`:
```python
if result and result[0] is not None and result[0] > 0:
    aac_rate = float(result[0])
    ...
    return round(aac_rate, 5), "AAC"
```

Path A, `helpers/batch_calculator.py:850-851`:
```python
df.loc[use_aac, 'medicaid_rate'] = aac_rate[use_aac].round(5)
df.loc[use_aac, 'medicaid_method'] = 'AAC'
```

```
medicaid_rate = round(aac_value, 5)
```

### 2.2 Inputs

| Input | Source | Path A | Path B |
|---|---|---|---|
| `ndc` | claim | ✅ | ✅ |
| `date_dispensed` | claim | ✅ | ✅ |
| `aac_value` | `aac_reference` table | ✅ (via merge) | ✅ (via SQL) |
| `aac_effective_date` / `aac_date` | `aac_reference` table | ✅ | ✅ |

### 2.3 Selection rule (which AAC row)

**EVIDENCE** — Path B, `helpers/sqlite_db_helper.py:9734-9746`:
```sql
SELECT aac_value,
       COALESCE(aac_effective_date, aac_date) AS effective_marker
FROM aac_reference
WHERE ndc = ?
  AND DATE(COALESCE(aac_effective_date, aac_date)) <= DATE(?)
ORDER BY DATE(COALESCE(aac_effective_date, aac_date)) DESC,
         DATE(aac_date) DESC
LIMIT 1
```

**EVIDENCE** — Path A, `helpers/reference_data_manager.py:519-526`:
```python
result_df = pd.merge_asof(
    result_df,
    aac_for_merge[['ndc','effective_marker','aac_value','aac_date']].sort_values(['ndc','effective_marker']),
    left_on=date_column, right_on='effective_marker',
    by=ndc_column, direction='backward',
)
```
with `effective_marker = aac_effective_date.fillna(aac_date)` (`reference_data_manager.py:290`).

**INFERENCE** — Both paths implement the same intent: the most recent AAC row whose effective marker is on or before the dispense date. Full point-in-time analysis is in doc 05.

### 2.4 When AAC applies / is skipped

- **Applies** when a row is found and `aac_value > 0`.
- **Skipped** when no row satisfies the date predicate, or the value is NULL/≤ 0 → falls to §5 (fallback ladder).
- **AAC is beaten by FUL** only under the generic-and-lower condition in §6.

**EVIDENCE** — the `> 0` guard, `sqlite_db_helper.py:9748`: `if result and result[0] is not None and result[0] > 0:`
**EVIDENCE** — Path A equivalent, `batch_calculator.py:843`: `has_aac = aac_rate > 0`

---

## 3. Method 2 — FUL (Federal Upper Limit)

### 3.1 Formula

**EVIDENCE** — Direct lookup of `aca_ful`, no arithmetic. Path B, `sqlite_db_helper.py:9793-9803`:
```sql
SELECT aca_ful FROM ful_reference
WHERE ndc = ? AND ful_date <= ?
ORDER BY ful_date DESC
LIMIT 1
```
```python
ful_rate = float(ful_result[0])
```

```
medicaid_rate = round(aca_ful, 5)
```

### 3.2 The brand exclusion — FUL is *never* used for brand drugs

This rule appears in all paths that reach FUL.

**EVIDENCE** — Path B, AAC-present branch, `sqlite_db_helper.py:9786-9789`:
```python
if resolved_generic is False:
    print(f"[MEDICAID CALC] [FUL SKIPPED] Brand drug detected; ignoring FUL")
    print(f"[MEDICAID CALC] [BEST RATE] Using AAC {aac_rate}")
    return round(aac_rate, 5), "AAC"
```

**EVIDENCE** — Path B, fallback branch, `sqlite_db_helper.py:9957-9962`:
```python
if ful_rate is not None and ful_rate > 0:
    if resolved_generic_fallback is False:
        print(f"[MEDICAID CALC] [FUL SKIPPED] Brand drug detected; ignoring FUL")
    else:
        available_rates.append((ful_rate, "FUL"))
```

**EVIDENCE** — Path A, AAC-present branch, `batch_calculator.py:845`:
```python
use_ful_with_aac = has_aac & has_ful & is_generic_flag & (df['ful_rate'] <= aac_rate)
```

**EVIDENCE** — Path A, fallback branch, `batch_calculator.py:1022-1024`:
```python
is_brand = ~fallback_claims['is_generic_effective'].fillna(False)
if 'ful_rate' in fallback_claims.columns:
    fallback_claims.loc[is_brand, 'ful_rate'] = np.nan
```

**Note the asymmetry:** in Path B the brand check *returns AAC immediately* without even querying FUL; in Path A the FUL rate is computed for every claim and then discarded via the `is_generic_flag` conjunct. Same outcome, different cost.

### 3.3 Tri-state generic resolution

**EVIDENCE** — Path B resolves generic status from the **WAC reference table**, not the claim, `sqlite_db_helper.py:9679-9723`:
```python
def _resolve_generic_indicator(conn, ndc_value, dispense_date) -> Optional[bool]:
    """Return True if generic, False if brand, None if unknown."""
    wac_row = conn.execute("""
        SELECT effective_date AS wac_date, generic_indicator
        FROM wac_reference
        WHERE ndc = ? AND effective_date IS NOT NULL AND effective_date != ''
          AND DATE(effective_date) <= DATE(?)
        ORDER BY DATE(effective_date) DESC LIMIT 1
    """, (ndc_value, dispense_date)).fetchone()
    if not wac_row:
        # second query: same NDC, ANY effective_date, nulls last
        ...
    indicator_token = str(wac_row[1] or '').strip().upper()
    if not indicator_token:
        return None
    return indicator_token in {"Y", "YES", "G", "GENERIC", "1", "TRUE"}
```
then `sqlite_db_helper.py:9731-9733`:
```python
resolved_generic = _resolve_generic_indicator(conn, ndc, date_dispensed)
if resolved_generic is None:
    resolved_generic = bool(record.get('drug_is_generic', 0))
```

**Precedence: WAC reference `generic_indicator` first; claim's `drug_is_generic` only as tiebreak when the indicator is missing or blank.**

**EVIDENCE — DIVERGENCE** — Path A's AAC-present branch uses **only the claim flag**, never the WAC indicator. `batch_calculator.py:838-842`:
```python
is_generic_flag = (
    df['drug_is_generic']
    if 'drug_is_generic' in df.columns
    else pd.Series(False, index=df.index)
).astype(bool)
```

**⚠ DIVERGENCE D-01 (AAC-present generic resolution).** For a claim that has AAC *and* FUL, Path B decides brand-vs-generic from `wac_reference.generic_indicator` (falling back to the claim flag); Path A decides purely from `drug_is_generic` on the claim. Where the claim flag and the WAC indicator disagree, the two paths select different methods and different rates. See doc 02 §3 and doc 08 Q-04.

**Note** — Path A *does* consult the WAC indicator, but only inside the **fallback** branch (`batch_calculator.py:985-996`), never in the AAC-present branch. This makes the divergence conditional on AAC presence.

### 3.4 When FUL applies / is skipped

| Situation | FUL used? | Evidence |
|---|---|---|
| Brand drug (any path, any branch) | ❌ never | §3.2 |
| Generic, AAC present, `ful <= aac` | ✅ FUL wins | `batch_calculator.py:845`; `sqlite_db_helper.py:9808-9811` |
| Generic, AAC present, `ful > aac` | ❌ AAC wins | `sqlite_db_helper.py:9812-9813` |
| Generic, no AAC | ✅ enters the min() ladder vs WAC | §5 |
| `aca_ful` NULL or ≤ 0 | ❌ | `sqlite_db_helper.py:9802`; `batch_calculator.py:844` |

---

## 4. Methods 3 & 4 — GWAC and BWAC (WAC-derived)

### 4.1 Formulas

**EVIDENCE** — Path B, `helpers/sqlite_db_helper.py:9937-9947`:
```python
if wac_by_unit is not None and wac_by_unit > 0:
    if is_generic:
        wac_rate = wac_by_unit
        wac_method = "GWAC"
    else:
        wac_rate = wac_by_unit * 0.96
        wac_method = "BWAC"
```

**EVIDENCE** — Path A, `helpers/batch_calculator.py:998-1009`:
```python
wac_values = pd.to_numeric(merged_wac['wac_by_unit'], errors='coerce')
calculated_wac = np.where(
    wac_values > 0,
    np.where(is_generic, wac_values, wac_values * 0.96),
    np.nan
)
wac_method = np.where(
    np.isnan(calculated_wac), '',
    np.where(is_generic, 'GWAC', 'BWAC')
)
```

**EVIDENCE** — Path D, `helpers/sqlite_db_helper.py:11201-11216`: identical structure, `* 0.96`, `'GWAC'`/`'BWAC'`.

```
GWAC:  medicaid_rate = round(wac_by_unit, 5)              # generic — no multiplier
BWAC:  medicaid_rate = round(wac_by_unit * 0.96, 5)       # brand — 4% haircut
```

**CLAIM** — `helpers/sqlite_db_helper.py:9647` describes this as *"brand WAC-4%, generic WAC+0%"*. **EVIDENCE** confirms: 0.96 is a 4% reduction. Claim and code agree. The multiplier constant is catalogued in doc 03 §3.

### 4.2 Inputs

| Input | Source column |
|---|---|
| `wac_by_unit` | `wac_reference."WAC by Unit"` — note the quoted, space-bearing column name (`sqlite_db_helper.py:9894`, `reference_data_manager.py:342`) |
| `generic_indicator` | `wac_reference.generic_indicator` |
| `effective_date` | `wac_reference.effective_date`, aliased `wac_date` |

### 4.3 The generic-indicator truthy set

**EVIDENCE** — identical literal set in three places:
- `helpers/sqlite_db_helper.py:9721` → `{"Y", "YES", "G", "GENERIC", "1", "TRUE"}`
- `helpers/sqlite_db_helper.py:9934` → `{"Y", "YES", "G", "GENERIC", "1", "TRUE"}`
- `helpers/sqlite_db_helper.py:11193` → `generic_truthy_values = {"Y", "YES", "G", "GENERIC", "1", "TRUE"}`
- `helpers/batch_calculator.py:986` → `generic_truthy_values = {"Y", "YES", "G", "GENERIC", "1", "TRUE"}`

Comparison is on `.strip().upper()`. **Anything not in this set — including `"N"`, `"B"`, `"BRAND"`, and any unrecognised token — is treated as BRAND and receives the 0.96 multiplier.** There is no brand-truthy set; brand is the default branch.

### 4.4 Where the two paths differ on unknown indicators

**EVIDENCE — DIVERGENCE** — Path A distinguishes "indicator present but not generic" from "indicator absent", `batch_calculator.py:990-995`:
```python
has_indicator = indicator_tokens.fillna('').str.len() > 0
is_generic = np.where(
    has_indicator.to_numpy(),
    is_generic_ref.to_numpy(),
    claim_generic.reindex(merged_wac.index).fillna(False).to_numpy()
)
```
Path D does **not**, `sqlite_db_helper.py:11192-11194`:
```python
indicator_tokens = fallback_df['wac_generic_indicator'].astype(str).str.strip().str.upper()
fallback_df['is_generic_wac'] = indicator_tokens.isin(generic_truthy_values)
```

**⚠ DIVERGENCE D-02 (blank WAC indicator).** With a blank `generic_indicator`, Path A falls back to the claim's `drug_is_generic`; Path D treats it as brand and applies × 0.96. Path B falls back to the claim flag (`sqlite_db_helper.py:9954-9955`), matching A. **Path D is the odd one out.** See doc 08 Q-05.

---

## 5. Method 5 — "Take Action" (the null method)

### 5.1 Assignment

**EVIDENCE** — Path B, `helpers/sqlite_db_helper.py:9675-9677` (missing inputs):
```python
if not ndc or not date_dispensed:
    return 0.0, "Take Action"
```
`:9976-9977` (no rate from any source):
```python
print(f"[MEDICAID CALC] [NO RATE FOUND] ... marking as 'Take Action'")
return 0.0, "Take Action"
```
`:9979-9981` (**any exception**):
```python
except Exception as e:
    print(f"[MEDICAID CALC] Error calculating medicaid rate: {e}")
    return 0.0, "Take Action"
```

**EVIDENCE** — Path D, `helpers/sqlite_db_helper.py:11232-11236`: assigns `'Take Action'` when neither FUL nor WAC produced a rate.

**GAP — Path A never assigns `Take Action`.** `batch_calculator.py:1031-1043` has no such branch; a claim with no AAC, no FUL and no WAC retains `medicaid_method = ''` (initialised at `:802`) and `medicaid_rate = 0.0` (`:801`).

### 5.2 Effect on money — total suppression

**EVIDENCE** — `helpers/sqlite_db_helper.py:316-333`:
```python
@staticmethod
def _method_indicates_take_action(medicaid_method) -> bool:
    token = (medicaid_method or '').strip().lower()
    return token.startswith('take action')

@staticmethod
def _should_suppress_expected(medicaid_method, medicaid_rate):
    rate_value = SQLiteDatabaseHelper._coerce_optional_float(medicaid_rate)
    if SQLiteDatabaseHelper._method_indicates_take_action(medicaid_method):
        return True, rate_value
    if rate_value is None:
        return True, rate_value
    if rate_value <= 0:
        return True, rate_value
    return False, rate_value
```

**EVIDENCE** — `helpers/sqlite_db_helper.py:553-554`:
```python
if suppress_expected:
    return 0.0, 0.0, 0.0     # expected_paid, difference, new_owed
```

Suppression triggers on **any of**: method string starts with `"take action"` (case-insensitive, `.startswith` — so `"Take Action - portal"` also suppresses), rate un-coercible to float, or rate ≤ 0.

**INFERENCE** — Because matching is `.startswith('take action')` on the lowercased string, a method value of `"Take Actions"` or `"take action pending"` would also suppress. No enumeration is enforced.

### 5.3 Startup repair

**EVIDENCE** — `helpers/sqlite_db_helper.py:314`: `self._repair_take_action_expected_paid()` runs in `__init__`. Log text at `:532-534`: *"Cleared expected_paid for {affected} script(s) awaiting Medicaid rates"*. Every application start rewrites stored `expected_paid` for Take Action rows.

---

## 6. Preference Order — The Complete Ladder

### 6.1 Branch 1 — AAC present (`aac_value > 0`)

**Path B** (`sqlite_db_helper.py:9748-9813`):
```
1. resolve generic (WAC indicator → claim flag)
2. if BRAND          → AAC.                         [return, FUL never queried]
3. look up FUL
4. if FUL exists and FUL <= AAC   → FUL
5. otherwise                      → AAC
```

**Path A** (`batch_calculator.py:843-851`):
```
use_ful_with_aac = has_aac AND has_ful AND is_generic(claim flag) AND (ful <= aac)   → FUL
use_aac          = has_aac AND NOT use_ful_with_aac                                  → AAC
```

**Tie behaviour:** `ful <= aac` in both paths — on an exact tie **FUL wins** and the method label is `FUL`, though the rate is identical. Consistent across A and B.

### 6.2 Branch 2 — AAC absent

**Path B** (`sqlite_db_helper.py:9861-9977`) — builds a candidate list, then takes the arithmetic minimum:
```python
available_rates = []
# WAC appended FIRST (line 9948)
if wac_by_unit > 0:  available_rates.append((wac_rate, wac_method))   # GWAC or BWAC
# FUL appended SECOND (line 9962), generics only
if ful_rate > 0 and not brand: available_rates.append((ful_rate, "FUL"))

if available_rates:
    best_rate, best_method = min(available_rates, key=lambda item: item[0])
    return round(best_rate, 5), best_method
return 0.0, "Take Action"
```

**Path A** (`batch_calculator.py:1028-1043`) — column-wise minimum with an explicit FUL-preferring tiebreak:
```python
lowest_rate = min(ful_rate, wac_rate)
lowest_method = where(both present,
                       where(ful <= wac, 'FUL', wac_method),
                       where(ful present, 'FUL', wac_method))
```

**⚠ DIVERGENCE D-03 (exact FUL/WAC tie in the no-AAC branch).**
Python's `min()` returns the **first** minimal element. `available_rates` receives WAC at `:9948` before FUL at `:9962`. Therefore when `FUL == WAC` exactly:

| Path | Rate | Method label |
|---|---|---|
| A (`batch_calculator.py:1034`) | same | **`FUL`** |
| B (`sqlite_db_helper.py:9967`) | same | **`GWAC`** or **`BWAC`** |

The dollar amount is identical; the recorded method differs. Because method drives downstream behaviour in Path E (§7), this is not purely cosmetic. See doc 08 Q-06.

### 6.3 Consolidated preference table

| # | Condition | Method chosen | Rate |
|---|---|---|---|
| 1 | Rate manually edited & > 0 (Path B only) | `Manual Override` | preserved value |
| 2 | AAC > 0, brand | `AAC` | `round(aac,5)` |
| 3 | AAC > 0, generic, FUL > 0, FUL ≤ AAC | `FUL` | `round(ful,5)` |
| 4 | AAC > 0, generic, otherwise | `AAC` | `round(aac,5)` |
| 5 | No AAC, generic, FUL & WAC both present | lower of the two (tie → §6.2) | `round(min,5)` |
| 6 | No AAC, brand, WAC present | `GWAC`/`BWAC` | `round(wac_by_unit × mult, 5)` |
| 7 | No AAC, only FUL (generic) | `FUL` | `round(ful,5)` |
| 8 | Nothing found, but a stored rate exists (Path B) | `Legacy` | stored value |
| 9 | Nothing found | `Take Action` (A: `''`) | `0.0` |

---

## 7. The Benchmark Rate Is Not the Money — `expected_paid`

The per-unit rate above feeds a second formula. **Three mutually incompatible variants exist.**

### 7.1 Variant 1 — standard (Paths A, B, C, D, F)

**EVIDENCE** — `helpers/sqlite_db_helper.py:342-346`:
```python
qty_value = float(qty or 0.0)
fee_value = float(fixed_fee or 0.0)
base_amount = qty_value * rate_value
floored_total = math.floor((base_amount + fee_value) * 100) / 100
return round(floored_total, 2)
```
**EVIDENCE** — `helpers/batch_calculator.py:1097-1102`:
```python
base_amount = df['qty'] * df['medicaid_rate']
df['expected_paid'] = np.where(
    df['medicaid_rate'] > 0,
    (np.floor((base_amount + FIXED_FEE) * 100) / 100).round(2),
    0.0
)
```

```
expected_paid = floor((qty × medicaid_rate + FIXED_FEE) × 100) / 100     if rate > 0
              = 0.0                                                      otherwise
```

### 7.2 Variant 2 — WAC methods skip the quantity multiplier (Path E only)

**EVIDENCE** — `helpers/medicaid_rate_workflow.py:334-347`:
```python
method_series = medicaid_claims.get('medicaid_method', '').fillna('').astype(str)
wac_mask = method_series.str.upper().str.contains('WAC')

qty_component = medicaid_claims['qty'] * medicaid_claims['medicaid_rate']
base_amount = np.where(wac_mask, medicaid_claims['medicaid_rate'], qty_component)

medicaid_claims['expected_paid'] = np.where(
    medicaid_claims['medicaid_rate'] > 0,
    np.floor((base_amount + FIXED_FEE) * 100) / 100,
    0.0
)
```

```
expected_paid = floor((medicaid_rate + FIXED_FEE) × 100) / 100          if method contains "WAC"
              = floor((qty × medicaid_rate + FIXED_FEE) × 100) / 100    otherwise
```

**⚠ DIVERGENCE D-04 — the largest arithmetic divergence in the engine.** For a GWAC/BWAC claim, Path E omits `qty` entirely. On a 90-unit fill this is not a rounding difference; it is a ~90× difference in the benchmark. Every other path multiplies by qty.

**CLAIM corroborating Variant 2** — `helpers/sqlite_db_helper.py:3648`:
```
- expected_paid: (qty * medicaid_rate + FIXED_FEE) rounded to 2 decimals (GWAC/BWAC skip the qty multiplier)
```
**EVIDENCE contradicting that same docstring** — the function it documents, `recalculate_script_fields`, calls `calculate_expected_paid` (`:3683`), which **always** multiplies by qty (`:344`). The docstring describes Path E's behaviour but sits on Path C's function.

**CLAIM contradicting Variant 2** — `helpers/sqlite_db_helper.py:10014`:
```
- expected_paid: Calculated as qty * medicaid_rate + 10.64 for all methods, then floored to nearest $0.01
```
*"for all methods"* — explicitly denies the WAC exception.

**Three-way conflict.** Two docstrings in the same file contradict each other, and the code splits between them by path. This is doc 08's headline question (Q-01).

### 7.3 Variant 3 — Take Action / non-positive rate suppression

Paths B/C/D route through `_should_suppress_expected`, returning `(0.0, 0.0, 0.0)`. Path A has no method-based suppression — only the numeric guard `medicaid_rate > 0` (`batch_calculator.py:1099`) and the zero-rate clamp at `:1116-1118`.

**INFERENCE** — For a claim whose method is `Take Action`, rate is by construction `0.0`, so both mechanisms produce `expected_paid = 0.0`. The divergence would only surface if a `Take Action` method were ever paired with a positive rate.

---

## 8. Cross-Path Formula Matrix

| Aspect | A VECTORIZED-BATCH | B PER-RECORD-SQL | C SCRIPT-RECALC | D MEDICAID-REPAIR | E WORKFLOW | F DISPLAY |
|---|---|---|---|---|---|---|
| Rate rounding | `.round(5)` | `round(...,5)` | inherits stored | `.round(5)` | inherits stored | inherits stored |
| Fee constant | **10.64** | **10.64** | **11.85** | **10.64** (literal) | **10.64** | **10.64** |
| `qty` multiplier | always | always | always | always | **skipped when method contains "WAC"** | always |
| Floor then round | `floor` → `.round(2)` | `floor` → `round(,2)` | via `calculate_expected_paid` | `floor` → `.round(2)` | `floor`, **no round** | `floor`, **no round** (6443, 7793, 7953) |
| Assigns `Take Action` | ❌ | ✅ | n/a | ✅ | ❌ | ❌ |
| Honours `Manual Override` | ❌ | ✅ | n/a | ❌ | ❌ | ❌ |
| Generic source (AAC branch) | claim flag only | WAC ref → claim flag | n/a | n/a | n/a | n/a |
| Blank WAC indicator | → claim flag | → claim flag | n/a | → **brand** | n/a | n/a |

Fee-constant detail is in doc 03 §2. Rounding detail is in doc 06.

---

## 9. Method Value Reference for the Web Port

Values that can appear in `user_data.medicaid_method`:

```
"AAC"              "FUL"              "GWAC"             "BWAC"
"Take Action"      "Manual Override"  "Legacy"           ""   (Path A, no rate found)
```

**GAP** — No enum, no constant module, no CHECK constraint enforces this set. The strings are literals scattered across `sqlite_db_helper.py`, `batch_calculator.py` and `medicaid_rate_workflow.py`. Compare `helpers/matching_type_constants.py`, which *does* centralise the matching-type vocabulary — no equivalent exists for methods.

**QUESTION** — Path E's `wac_mask` uses `.str.contains('WAC')` on the uppercased method (`medicaid_rate_workflow.py:340`). This matches `GWAC` and `BWAC` — and would also match any future method containing the substring "WAC". Recorded as a matching rule, not a defect.

---

## 10. Summary of Findings in This Document

| ID | Label | Finding |
|---|---|---|
| D-01 | EVIDENCE | AAC-present generic resolution differs: Path B uses WAC ref indicator → claim flag; Path A uses claim flag only |
| D-02 | EVIDENCE | Blank WAC `generic_indicator`: Paths A/B → claim flag; Path D → brand (×0.96) |
| D-03 | EVIDENCE | Exact FUL/WAC tie in no-AAC branch: Path A labels `FUL`, Path B labels `GWAC`/`BWAC` |
| D-04 | EVIDENCE | Path E omits the `qty` multiplier for WAC methods; all other paths apply it |
| — | GAP | `Manual Override` and `Legacy` are live method values absent from the documented contract at `:9666` |
| — | GAP | Path A never assigns `Take Action`; leaves `medicaid_method = ''` |
| — | GAP | Path A does not honour `medicaid_rate_manually_edited` |
| — | GAP | `"Portal"` method exists only in commented-out code |
| — | CLAIM vs EVIDENCE | `sqlite_db_helper.py:3648` and `:10014` make contradictory claims about the qty multiplier for WAC methods |

---

*Related: doc 02 (branch conditions), doc 03 (constants), doc 05 (point-in-time), doc 06 (rounding), doc 07 (worked vectors), doc 08 (questions for Frank).*

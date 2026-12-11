# MATH_SPEC-03 — CONSTANTS AND CONFIG

> **Every hardcoded constant that affects money.** Value + line citation + what it does.
> Per operator directive #2, each constant states which execution path consumes it.
> Path legend in doc 01 §0 / doc 02 §0.
> **Generated:** 2026-08-09

---

## 1. Summary Table

| Constant | Value(s) | Consumed by | Section |
|---|---|---|---|
| Dispensing fee | **10.64** and **11.85** ⚠⚠ | A, B, C, D, E, F | §2 |
| Brand WAC multiplier | 0.96 | A, B, D, E | §3 |
| Generic WAC multiplier | 1 (implicit) | A, B, D, E | §3 |
| Rate precision | 5 decimals | A, B, D, E | §4 |
| Currency precision | 2 decimals, floor-then-round | all | §4 |
| `CURRENCY_EPSILON` | 0.005 | F | §5 |
| `atol` in Path E zero-test | 0.005 | E | §5 |
| `ALDOI_MIN_OWED_DEFAULT` | 0.0 | F | §5 |
| Generic-indicator truthy set | `{Y, YES, G, GENERIC, 1, TRUE}` | A, B, D, E | §6 |
| Medicaid review BIN default | `"4146"` | review query | §7 |
| Hardcoded BIN exceptions | `4146`, `610279`, `610494`, `3858` + PCN `9999` | backfill migration | §7 |
| Cash-blank tokens | `nan`, `none`, `null` | A | §8 |
| Payer-type normalisation | `Medicare`,`Tricare` → `Federal` | A | §8 |
| Numeric compare tolerances | `rel_tol=1e-9`, `abs_tol=1e-6` | update detection | §9 |
| Reference file defaults | 3 paths | reference load | §10 |

---

## 2. ⚠⚠ The Dispensing Fee — Two Live Values

This is the single most consequential constant in the engine, and it does not have one value.

### 2.1 Complete inventory of every fee site

| # | File:line | Form | Value | Path | Live? |
|---|---|---|---|---|---|
| 1 | `pharmacybooks.py:236` | `FIXED_FEE = 10.64` | **10.64** | F (and passed into B) | ✅ |
| 2 | `helpers/batch_calculator.py:80` | `FIXED_FEE = 10.64  # Fixed dispensing fee for Medicaid` | **10.64** | A | ✅ |
| 3 | `helpers/medicaid_rate_workflow.py:83` | `FIXED_FEE = 10.64` | **10.64** | E | ✅ |
| 4 | `helpers/sqlite_db_helper.py:3662` | `FIXED_FEE = 11.85` (function-local) | **11.85** ⚠ | C | ✅ |
| 5 | `helpers/sqlite_db_helper.py:567` | `fixed_fee: float = 11.85` (default param) | **11.85** ⚠ | — | ❌ latent |
| 6 | `helpers/sqlite_db_helper.py:9084` | `calculate_expected_paid(qty, rate, method, 10.64)` | **10.64** | B | ✅ |
| 7 | `helpers/sqlite_db_helper.py:9180` | `calculate_expected_paid(qty, rate, method, 10.64)` | **10.64** | B | ✅ |
| 8 | `helpers/sqlite_db_helper.py:10420` | `fixed_fee = 10.64  # As defined in pharmacybooks.py` | **10.64** | B | ✅ |
| 9 | `helpers/sqlite_db_helper.py:11247` | `... + 10.64) * 100) / 100` (inline literal) | **10.64** | D | ✅ |

**Nine sites. Three declared module constants. Four inline literals. Two values.**

### 2.2 The false comment

**EVIDENCE** — `helpers/sqlite_db_helper.py:3661-3662`:
```python
# FIXED_FEE constant (same as in pharmacybooks.py)
FIXED_FEE = 11.85
```
**EVIDENCE** — `pharmacybooks.py:236`:
```python
FIXED_FEE = 10.64
```

The comment asserts parity that does not hold. The values differ by **$1.21**.

By contrast, site #8 carries the same style of comment and is accurate:
**EVIDENCE** — `helpers/sqlite_db_helper.py:10420`: `fixed_fee = 10.64  # As defined in pharmacybooks.py` ✅

### 2.3 What triggers the 11.85 path

**EVIDENCE** — `helpers/sqlite_db_helper.py:3643`, `:3662`, `:3683`:
```python
def recalculate_script_fields(self, script: str) -> bool:
    ...
    FIXED_FEE = 11.85
    ...
    expected_paid = self.calculate_expected_paid(qty, medicaid_rate, medicaid_method, FIXED_FEE)
```

**EVIDENCE — the sole caller** — `pharmacybooks.py:1576`, inside `EditFieldDialog` (class declared at `pharmacybooks.py:1465`):
```python
recalc_success = self.db.recalculate_script_fields(self.script)
```

**INFERENCE** — Editing any field on a claim via the edit dialog re-prices that claim at 11.85. Every other route — import, per-record calculation, Medicaid repair, workflow, dashboard display — uses 10.64. The stored `expected_paid` for a given claim therefore depends on whether a human has edited it since import. Worked in doc 07 §V-12.

### 2.4 The latent default

**EVIDENCE** — `helpers/sqlite_db_helper.py:560-567`:
```python
def calculate_medicaid_financials(self, qty, medicaid_rate, medicaid_method,
                                  total_paid, payment, fixed_fee: float = 11.85) -> Dict[str, float]:
```
**EVIDENCE — both live callers pass 10.64 explicitly** — `pharmacybooks.py:2143` and `:2330`, `fixed_fee=FIXED_FEE`.

**INFERENCE** — The default is currently unreached. Any future caller omitting the argument silently gets 11.85.

### 2.5 Documented values

**CLAIM** — `helpers/sqlite_db_helper.py:9658`: *"the calculation: qty \* rate + 10.64 (fixed dispensing fee)"*
**CLAIM** — `helpers/sqlite_db_helper.py:10014`: *"expected_paid: Calculated as qty \* medicaid_rate + 10.64 for all methods"*
**CLAIM** — `helpers/medicaid_rate_workflow.py:82`: *"Standard Alabama Medicaid dispensing fee applied to expected paid calculations"* (annotating 10.64)

**All three prose descriptions in the codebase name 10.64. None mentions 11.85.** This is the only asymmetry available in the code itself; it is not sufficient to determine intent. Deferred to doc 08 Q-01.

---

## 3. WAC Multipliers

### 3.1 Brand — 0.96

**EVIDENCE — four independent sites, all identical:**

| File:line | Path | Code |
|---|---|---|
| `helpers/batch_calculator.py:1001` | A | `np.where(is_generic, wac_values, wac_values * 0.96)` |
| `helpers/sqlite_db_helper.py:9944` | B | `wac_rate = wac_by_unit * 0.96` |
| `helpers/sqlite_db_helper.py:11206` | D | `fallback_df['wac_by_unit_value'] * 0.96` |
| `helpers/medicaid_rate_workflow.py:1238` | E | `np.where(is_generic, wac_values, wac_values * 0.96)` |

**Function:** reduces the brand per-unit WAC by 4% before it competes with FUL in the lowest-rate ladder.

**CLAIM** — `helpers/sqlite_db_helper.py:9647`: *"brand WAC-4%, generic WAC+0%"* — consistent with the code.

**Note:** the multiplier is written as `0.96` in all four places, never as `1 - 0.04`, and there is no named constant. It is a bare literal repeated four times.

### 3.2 Generic — 1 (implicit)

**EVIDENCE** — `helpers/sqlite_db_helper.py:9938-9939`:
```python
if is_generic:
    wac_rate = wac_by_unit
```
No multiplication. The generic case is the identity branch, so there is no literal to cite.

---

## 4. Precision Constants

### 4.1 Rate precision — 5 decimal places

**EVIDENCE:**

| File:line | Path | Code |
|---|---|---|
| `helpers/batch_calculator.py:848` | A | `df.loc[use_ful_with_aac, 'medicaid_rate'] = ...ful_rate.round(5)` |
| `helpers/batch_calculator.py:850` | A | `aac_rate[use_aac].round(5)` |
| `helpers/batch_calculator.py:1054` | A | `fallback_claims.loc[...,'lowest_rate'].round(5)` |
| `helpers/sqlite_db_helper.py:9789`, `:9811`, `:9813` | B | `round(aac_rate, 5)` / `round(ful_rate, 5)` |
| `helpers/sqlite_db_helper.py:9968` | B | `rounded_rate = round(best_rate, 5)` |
| `helpers/sqlite_db_helper.py:11241` | D | `fallback_df['lowest_rate'].fillna(0.0).round(5)` |
| `helpers/medicaid_rate_workflow.py:1374` | E | `claims_to_update['final_rate'].round(5).values` |

**CLAIM** — `helpers/sqlite_db_helper.py:9657-9658`: *"The per-unit rate is stored with 5 decimal places precision"*
**CLAIM** — `helpers/sqlite_db_helper.py:10013`: *"medicaid_rate: Stored with 5 decimal places precision"*

Claim and evidence agree. Full rounding analysis in doc 06.

### 4.2 Currency precision — floor to cent, then round to 2

**The multiplier/divisor pair `* 100` … `/ 100` is the flooring mechanism.**

**EVIDENCE** — `helpers/sqlite_db_helper.py:345`:
```python
floored_total = math.floor((base_amount + fee_value) * 100) / 100
```
Six further `np.floor((... ) * 100) / 100` sites: `batch_calculator.py:1100`; `sqlite_db_helper.py:11247`; `medicaid_rate_workflow.py:345`; `pharmacybooks.py:6443`, `:7793`, `:7953`, `:8869`, `:13088`.

**Note:** the constant `100` here is not a money constant per se — it is the mechanism that makes `floor` operate at cent granularity. It is recorded because changing it changes the rounding unit.

---

## 5. Threshold Constants

### 5.1 `CURRENCY_EPSILON = 0.005`

**EVIDENCE** — `pharmacybooks.py:242`:
```python
CURRENCY_EPSILON = 0.005
```

**Function — three distinct uses:**

1. **Payment-source selection.** `pharmacybooks.py:6459`:
   ```python
   fallback_payment = np.where(check_payment > CURRENCY_EPSILON, check_payment, legacy_payment)
   ```
   A check-payment sum above half a cent supersedes the stored `payment` column.

2. **Payment-source labelling.** `pharmacybooks.py:6461-6463`, `:6474-6475`, `:6486-6489` — assigns `'check'`, `'legacy'`, `'check+legacy'`, `'none'`.

3. **Minimum owed floor.** `pharmacybooks.py:6740-6742`:
   ```python
   if threshold <= 0:
       return CURRENCY_EPSILON
   return max(CURRENCY_EPSILON, threshold)
   ```
   and `pharmacybooks.py:7408`: `owed_cutoff = max(CURRENCY_EPSILON, min_owed_threshold)`

**Money impact:** claims owed ≤ $0.005 never appear in the Underpaid filter or the ALDOI export, regardless of the configured minimum.

### 5.2 Path E tolerance — `atol=0.005`

**EVIDENCE** — `helpers/medicaid_rate_workflow.py:352-356`:
```python
non_zero_mask = ~np.isclose(
    medicaid_claims['difference'].fillna(0.0),
    0.0,
    atol=0.005
)
```

Numerically equal to `CURRENCY_EPSILON` but declared independently as a bare literal in a different module. **GAP** — no shared constant; the two would drift if either were changed.

### 5.3 `ALDOI_MIN_OWED_DEFAULT = 0.0`

**EVIDENCE** — `pharmacybooks.py:241`:
```python
ALDOI_MIN_OWED_DEFAULT = 0.0
```

**Function** — default minimum owed for ALDOI exports and the Underpaid filter, used when neither a session override nor a stored profile value is present.

**EVIDENCE — the resolution chain** — `pharmacybooks.py:6670-6686`:
```python
base_value = self._aldoi_min_owed_override                # 1. session override
if base_value is None:
    raw_value = profile.get('aldoi_min_owed')             # 2. persisted profile
    ...
if base_value is None:
    base_value = ALDOI_MIN_OWED_DEFAULT                   # 3. constant
return max(0.0, float(base_value))
```

**This is configurable, not hardcoded** — persisted via `self.db.update_aldoi_min_owed(persisted_value)` (`pharmacybooks.py:6720`) and set through a dialog (`:6699-6705`, `minvalue=0.0`). Values are rounded to 2 decimals on entry (`:6712`).

**Money impact:** raises the inclusion floor for the Underpaid filter and ALDOI exports. Does not change any calculated amount.

---

## 6. The Generic-Indicator Truthy Set

**EVIDENCE — four independent copies of the same literal set:**

| File:line | Path | Declaration |
|---|---|---|
| `helpers/sqlite_db_helper.py:9721` | B | `return indicator_token in {"Y", "YES", "G", "GENERIC", "1", "TRUE"}` |
| `helpers/sqlite_db_helper.py:9934` | B | `is_generic = indicator_token in {"Y", "YES", "G", "GENERIC", "1", "TRUE"}` |
| `helpers/sqlite_db_helper.py:11193` | D | `generic_truthy_values = {"Y", "YES", "G", "GENERIC", "1", "TRUE"}` |
| `helpers/batch_calculator.py:986` | A | `generic_truthy_values = {"Y", "YES", "G", "GENERIC", "1", "TRUE"}` |

Comparison is always against `.strip().upper()`.

**Money impact — direct.** Membership decides GWAC (×1) vs BWAC (×0.96) and whether FUL is eligible at all. A drug whose indicator is not in this set loses 4% of its WAC benchmark and forfeits FUL.

**GAP** — No brand-truthy set exists. `"N"`, `"B"`, `"BRAND"` and any unrecognised or misspelled token are all handled by the same `else`. There is no way to distinguish "known brand" from "unknown".

**GAP** — Four copies, no shared constant, in three files. `helpers/matching_type_constants.py` demonstrates the project does centralise vocabularies elsewhere; this one is not centralised.

---

## 7. BIN Constants

### 7.1 Medicaid review default BIN — `"4146"`

**EVIDENCE** — `helpers/sqlite_db_helper.py:2532-2537`:
```python
def iter_medicaid_rate_review(
    self, start_date: str, end_date: str, *,
    normalized_bin: str = "4146",
    ...
```
**EVIDENCE — the docstring** — `:2548`: *"normalized_bin: Normalized BIN to filter on (defaults to Medicaid BIN 4146)."*

Stored in normalised form (leading zeros stripped) — see doc 04 §2.

**Money impact — indirect but real.** This BIN determines which claims enter the Medicaid Rate Review surface, i.e. which claims a human ever sees and corrects.

### 7.2 Hardcoded BIN exceptions in the backfill migration

**EVIDENCE** — `helpers/pbm_key_backfill_migration.py:174-176`:
```python
# Special case: BIN 004146 (BIN only)
if bin_norm == '4146':
    match_type = 'pbm' if payer_type and payer_type != 'Action Needed' else 'none'
    return generate_pbm_key_string(bin_value=bin_norm, match_type=match_type)
```
**EVIDENCE** — `helpers/pbm_key_backfill_migration.py:178-179`:
```python
# Special case: BINs 610279/610494/003858 with PCN 9999 (3-part)
if (bin_norm == '610279' or bin_norm == '610494' or bin_norm == '3858') and pcn_norm == '9999':
```

**Four hardcoded BIN literals and one hardcoded PCN literal.** Full treatment in doc 04 §5.

**CLAIM CONTRADICTED** — `helpers/pbm_utils.py:21`: *"All rules are configurable via matching_type (no hardcoded BIN exceptions)"* and `:180`: *"No hardcoded BIN exceptions; all special cases use matching_type"*. The migration module contains exactly the hardcoded exceptions those docstrings deny.

### 7.3 BIN display padding — 6 digits

**EVIDENCE** — `helpers/payer_type_matcher.py` `normalize_bin_format`:
```python
# Pad to 6 digits
return bin_str.zfill(6)
```
with the docstring *"This is different from key generation which strips leading zeros."*

**Two opposing normalisations coexist by design:** strip zeros for matching, pad to 6 for storage/display. Doc 04 §2.

---

## 8. Classification Constants

### 8.1 Blank-equivalent tokens

**EVIDENCE** — `helpers/batch_calculator.py:546` (cash detection):
```python
return series.apply(lambda value: '' if value.lower() in {'nan', 'none', 'null'} else value)
```
**EVIDENCE** — `helpers/batch_calculator.py:364` (PBM matching) — a **narrower** set:
```python
return series.apply(lambda value: '' if value.strip().lower() == 'nan' else value)
```
**EVIDENCE** — `helpers/sqlite_db_helper.py:399` (value comparison):
```python
if lowered in {'none', 'null', 'nan'}:
    return None
```

**GAP** — Three sites, three different blank-token sets: `{nan, none, null}`, `{nan}`, `{none, null, nan}`. A field literally containing `"none"` is blank for cash detection but not for PBM matching.

**Money impact:** cash detection triggers when BIN/PCN/group/network are *all* blank (doc 02 R-20). A BIN of `"none"` counts as blank there but as a real value during PBM matching.

### 8.2 Cash trigger substring

**EVIDENCE** — `helpers/batch_calculator.py:550`: `contains_cash = insurance_lower.str.contains('cash', na=False)`

**Substring, not equality.** Any insurance description containing "cash" anywhere classifies the claim as Cash and removes it from every dollar tab.

### 8.3 Payer-type normalisation

**EVIDENCE** — `helpers/batch_calculator.py:677`:
```python
medicare_payer = medicare_payer.replace(['Medicare', 'Tricare'], 'Federal')
```
**EVIDENCE** — default when Medicare matched but payer_type null, `:676`: `.fillna('Medicare')` (then rewritten to `Federal`).
**EVIDENCE** — default pbm_name, `:762`: `.replace('', 'Medicare')`

**EVIDENCE — the Federal tab filter** — `pharmacybooks.py:7117`:
```python
visible = df[df['payer_type_lower'].isin(['tricare', 'medicare', 'federal'])]
```
Accepts all three despite the normalisation, i.e. tolerates rows written before normalisation existed.

### 8.4 Unmatched payer type

**CLAIM** — `helpers/sqlite_db_helper.py:9996`: *"If no match, set payer_type to 'Action Needed'"*
**EVIDENCE — Path A sets blank, not 'Action Needed'** — `helpers/batch_calculator.py:392`, `:503`:
```python
user_df['payer_type'] = ''
...
user_df['payer_type'] = user_df['payer_type'].fillna('')
```
and the summary metric counts blanks as unmatched, `:516`:
```python
logger.info(f"... Unmatched (blank payer_type): {total_records - pbm_matched}")
```

**EVIDENCE — `'Action Needed'` is nonetheless tested for** — `helpers/sqlite_db_helper.py:10454`, `helpers/pbm_key_backfill_migration.py:175`, `:180`:
```python
match_type = 'pbm' if payer_type and payer_type != 'Action Needed' else 'none'
```

**GAP / QUESTION** — two unmatched sentinels coexist: blank string (Path A) and the literal `'Action Needed'` (Path B docstring and the backfill logic). Doc 08 Q-09.

### 8.5 PBM match labels

**EVIDENCE** — `helpers/batch_calculator.py:416-426`, keyed by a bitmask (PCN=1, group=2, network=4):
```python
MATCH_LABELS = {
    0: 'BIN', 1: 'BIN+PCN', 2: 'BIN+Group', 3: 'BIN+PCN+Group',
    4: 'BIN+Network ID', 5: 'BIN+PCN+Network ID',
    6: 'BIN+Group+Network ID', 7: 'BIN+PCN+Group+Network ID',
}
```
Display/audit only — no money effect. Note the ordering differs from `helpers/matching_type_constants.py` (§11).

---

## 9. Numeric Comparison Tolerances

**EVIDENCE** — `helpers/sqlite_db_helper.py:432`:
```python
return math.isclose(existing_numeric, new_numeric, rel_tol=1e-9, abs_tol=1e-6)
```

**Function** — decides whether an incoming import value differs from the stored value, i.e. whether a row is rewritten. Applies to columns in `self._numeric_columns_for_compare`.

**Money impact — indirect.** A recalculated amount differing by less than $0.000001 is treated as unchanged and not persisted.

**Note the scale mismatch:** `abs_tol=1e-6` is four orders of magnitude finer than `CURRENCY_EPSILON = 0.005`. Different tolerances govern "did this change?" and "is this materially non-zero?".

---

## 10. Reference-Data File Constants

**EVIDENCE** — `pharmacybooks.py:231-234`:
```python
INCLUSION_LIST_DIR = get_inclusion_lists_dir(BASE_DIR)
DEFAULT_AAC = os.path.join(INCLUSION_LIST_DIR, "inclusion_AAClist.xlsx")
DEFAULT_WAC = os.path.join(INCLUSION_LIST_DIR, "inclusion_WACMckFullLoad.csv")
DEFAULT_PBM = os.path.join(INCLUSION_LIST_DIR, "pbm_info", "pbm_info.csv")
```

**GAP** — There is no `DEFAULT_FUL` constant alongside these three. FUL files are located via `helpers/ful_reference_manager.py` (`get_ful_local_folder` at `:95`, `is_valid_ful_filename` at `:110`) rather than a module-level default path. The asymmetry is noted, not explained.

**Money impact — the reference tables these files populate are the source of every benchmark rate.** Point-in-time behaviour is doc 05.

---

## 11. Matching-Type Constants (the one centralised vocabulary)

**EVIDENCE** — `helpers/matching_type_constants.py:20-28`:
```python
MATCHING_TYPE_BIN = 1
MATCHING_TYPE_BIN_PCN = 2
MATCHING_TYPE_BIN_GROUP = 3
MATCHING_TYPE_BIN_NETWORK_ID = 4
MATCHING_TYPE_BIN_PCN_NETWORK_ID = 5
MATCHING_TYPE_BIN_PCN_GROUP = 6
MATCHING_TYPE_BIN_GROUP_NETWORK_ID = 7
MATCHING_TYPE_BIN_PCN_GROUP_NETWORK_ID = 8
```
**EVIDENCE** — `:31`: `DEFAULT_MATCHING_TYPE = MATCHING_TYPE_BIN_PCN`

Bidirectional string maps at `:34-53`. Consumed by `helpers/pbm_utils.py:225-294`. Full semantics in doc 04 §4.

**Money impact — indirect:** matching type decides which PBM row a claim binds to, hence its payer type, hence which tab and export it appears in.

**Note the collision risk:** `MATCHING_TYPE_*` integers 0–8 and `batch_calculator.py`'s `MATCH_LABELS` bitmask keys 0–7 are different numbering schemes over overlapping concepts. `MATCHING_TYPE_BIN_GROUP = 3` but bitmask `3 = 'BIN+PCN+Group'`. They are never converted into one another in the code read; recorded as a hazard for the port.

---

## 12. Constants NOT Found

Per operator directive, the following were searched for and are absent:

| Expected | Status |
|---|---|
| State-specific fee table | **GAP** — one fee (well, two), no state dimension. Alabama is assumed throughout (`ALDOI_EMAIL_ADDRESS`, `al_medicaid_*` modules). |
| Tiered / volume-based dispensing fees | **GAP** — NOT FOUND |
| Separate brand vs generic dispensing fee | **GAP** — NOT FOUND. The single fee is added regardless of method. |
| Professional / dispensing fee by payer type | **GAP** — NOT FOUND |
| Copay or patient-pay offset in the benchmark | **GAP** — NOT FOUND in any `expected_paid` formula |
| Days-supply constant | **GAP** — NOT FOUND |
| `Decimal` precision context | **GAP** — NOT FOUND in the money path. `from decimal import Decimal` appears once, in `helpers/verify_rate_dialog.py:16` (UI only). See doc 06 §1. |
| Configuration file for any money constant | **GAP** — `config.ini.template` was not found to contain fee or multiplier settings; all money constants are Python literals. |

---

## 13. Change-Impact Ranking

For the web port, ranked by blast radius:

| Rank | Constant | Sites | If wrong |
|---|---|---|---|
| 1 | Dispensing fee | 9 | Every claim's expected_paid; already inconsistent by $1.21 |
| 2 | 0.96 brand multiplier | 4 | Every brand WAC-priced claim; 4% of the benchmark |
| 3 | Generic truthy set | 4 | Flips GWAC↔BWAC and FUL eligibility |
| 4 | Rate precision (5) | 7 | Sub-cent drift, amplified by qty |
| 5 | Floor-to-cent mechanism | 8 | Up to $0.01 per claim, always downward |
| 6 | `CURRENCY_EPSILON` | 3 | Which claims are pursued |
| 7 | BIN `"4146"` | 1 | Which claims reach human review |

---

*Related: doc 01 (methods), doc 02 (branches), doc 04 (PBM matching), doc 06 (rounding), doc 07 (worked vectors), doc 08 (questions).*

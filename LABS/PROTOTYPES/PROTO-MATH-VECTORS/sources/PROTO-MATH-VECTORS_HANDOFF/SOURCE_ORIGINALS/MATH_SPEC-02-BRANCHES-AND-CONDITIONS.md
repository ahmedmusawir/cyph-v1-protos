# MATH_SPEC-02 — BRANCHES AND CONDITIONS

> **Every conditional that changes the money outcome, written as plain-English rules.**
> Path labels (A–F) are defined in doc 01 §0 and repeated in §0 below.
> Per operator directive #2, every rule states which path it was traced from.
> **Generated:** 2026-08-09

---

## 0. Path Legend

| Path | Location |
|---|---|
| **A** VECTORIZED-BATCH | `helpers/batch_calculator.py` |
| **B** PER-RECORD-SQL | `helpers/sqlite_db_helper.py` `calculate_medicaid_rate` / `calculate_user_data_columns` |
| **C** SCRIPT-RECALC | `helpers/sqlite_db_helper.py:3643` `recalculate_script_fields` |
| **D** MEDICAID-REPAIR | `helpers/sqlite_db_helper.py:~11100–11267` |
| **E** WORKFLOW | `helpers/medicaid_rate_workflow.py:330–350` |
| **F** DISPLAY-RECOMPUTE | `pharmacybooks.py` |

---

## 1. Rate-Selection Branches

### R-01 — Manual override wins over everything (Path B only)

**Rule:** If the claim is flagged as having a manually edited Medicaid rate **and** the stored rate is greater than zero, keep the stored rate and label the method `Manual Override`. Do not recalculate.

**EVIDENCE** — `helpers/sqlite_db_helper.py:10383-10389`:
```python
if medicaid_rate_manually_edited and existing_medicaid_rate > 0:
    medicaid_rate_value = existing_medicaid_rate
    medicaid_method = "Manual Override"
```

**Both conditions are required.** A manual flag with a zero rate falls through to automatic calculation.

**GAP** — Path A has no equivalent. A re-import through `BatchCalculator` overwrites manually-edited rates without consulting the flag.

---

### R-02 — Missing NDC or dispense date ⇒ Take Action

**Rule:** If either the NDC or the dispense date is blank, stop immediately: rate 0.0, method `Take Action`.

**EVIDENCE** — `helpers/sqlite_db_helper.py:9675-9677`:
```python
if not ndc or not date_dispensed:
    return 0.0, "Take Action"
```

**GAP** — Path A performs no such validation. It does fail hard on a *missing NDC column* (`batch_calculator.py:157-163`, `ValueError`), but a per-row blank NDC or blank date is not checked; the merge simply finds nothing and the claim ends with rate 0.0 and method `''`.

---

### R-03 — AAC present and drug is brand ⇒ use AAC, never look at FUL

**Rule:** For a brand drug with an AAC rate, use AAC. FUL is not consulted at all.

**EVIDENCE (Path B)** — `helpers/sqlite_db_helper.py:9786-9789`:
```python
if resolved_generic is False:
    print(f"[MEDICAID CALC] [FUL SKIPPED] Brand drug detected; ignoring FUL")
    return round(aac_rate, 5), "AAC"
```
Note `is False`, not falsy — an *unknown* (`None`) generic status does **not** take this branch. But `None` is replaced by the claim flag one step earlier (`:9731-9733`), so by this point the value is always a real boolean.

**EVIDENCE (Path A)** — `helpers/batch_calculator.py:845-846`: brand-ness enters as the `is_generic_flag` conjunct; FUL is computed for all rows and then simply not selected.

---

### R-04 — AAC present, generic, FUL ≤ AAC ⇒ use FUL

**Rule:** For a generic with both AAC and FUL, take the lower. On an exact tie, FUL wins.

**EVIDENCE (Path B)** — `helpers/sqlite_db_helper.py:9808-9813`:
```python
if ful_rate is not None and ful_rate > 0:
    if ful_rate <= aac_rate:
        return round(ful_rate, 5), "FUL"
return round(aac_rate, 5), "AAC"
```

**EVIDENCE (Path A)** — `helpers/batch_calculator.py:845-851`:
```python
use_ful_with_aac = has_aac & has_ful & is_generic_flag & (df['ful_rate'] <= aac_rate)
use_aac = has_aac & ~use_ful_with_aac
```

Consistent across A and B.

---

### R-05 — Generic determination differs by path ⚠

**Rule (Path B):** Generic status comes from `wac_reference.generic_indicator` for the NDC, restricted to rows effective on or before the dispense date, most recent first. If no row, retry without the date filter (nulls last). If the indicator is blank or no row exists at all, fall back to the claim's `drug_is_generic`.

**EVIDENCE** — `helpers/sqlite_db_helper.py:9679-9723` (the `_resolve_generic_indicator` closure) and `:9731-9733`.

**Rule (Path A, AAC-present branch):** Generic status comes **only** from the claim's `drug_is_generic` column. Absent that column, every claim is treated as brand.

**EVIDENCE** — `helpers/batch_calculator.py:838-842`:
```python
is_generic_flag = (
    df['drug_is_generic'] if 'drug_is_generic' in df.columns
    else pd.Series(False, index=df.index)
).astype(bool)
```

**Rule (Path A, fallback branch):** Generic status comes from the WAC indicator when present, else the claim flag — matching Path B.

**EVIDENCE** — `helpers/batch_calculator.py:985-996`.

**⚠ Money impact:** a claim whose `drug_is_generic` says generic but whose WAC indicator says brand (or vice versa) receives a different method and rate depending on whether it was priced on import (A) or per-record (B) — *but only when AAC is present*.

---

### R-06 — No AAC ⇒ candidate ladder, lowest rate wins

**Rule:** Gather FUL (generics only) and WAC (GWAC or BWAC) and take the numerically lowest. If neither exists: Path B/D → `Take Action`; Path A → no method, rate 0.

**EVIDENCE (Path B)** — `helpers/sqlite_db_helper.py:9966-9977`:
```python
if available_rates:
    best_rate, best_method = min(available_rates, key=lambda item: item[0])
    return round(best_rate, 5), best_method
return 0.0, "Take Action"
```

**EVIDENCE (Path A)** — `helpers/batch_calculator.py:1028-1043`, `lowest_rate = min(ful_rate, wac_rate)` with an explicit FUL-preferring tiebreak.

**⚠ Tie divergence (D-03):** Path B appends WAC before FUL (`:9948` then `:9962`), and `min()` keeps the first minimum, so an exact tie labels the row `GWAC`/`BWAC`. Path A labels it `FUL`. Same money, different method string — and method drives Path E's formula selection (R-14).

---

### R-07 — WAC branch: generic ⇒ ×1, brand ⇒ ×0.96

**Rule:** If the WAC generic indicator is one of `Y`, `YES`, `G`, `GENERIC`, `1`, `TRUE` (after strip + uppercase), the per-unit WAC is used unchanged and the method is `GWAC`. Anything else is brand: the per-unit WAC is multiplied by 0.96 and the method is `BWAC`.

**EVIDENCE** — `helpers/sqlite_db_helper.py:9937-9947`; `helpers/batch_calculator.py:998-1009`; `helpers/sqlite_db_helper.py:11201-11216`.

**There is no brand-truthy set.** Brand is the `else` branch. An indicator of `"N"`, `"B"`, `"BRAND"`, `"XYZ"` or any typo all produce BWAC.

---

### R-08 — Blank WAC indicator behaves differently in Path D ⚠

**Rule (Paths A, B):** A blank/missing indicator falls back to the claim's `drug_is_generic`.
**Rule (Path D):** A blank indicator is simply not in the truthy set, so the row is treated as brand and takes ×0.96.

**EVIDENCE (A)** — `helpers/batch_calculator.py:990-995` (`has_indicator` guard).
**EVIDENCE (B)** — `helpers/sqlite_db_helper.py:9954-9955`:
```python
if resolved_generic_fallback is None:
    resolved_generic_fallback = bool(record.get('drug_is_generic', 0))
```
**EVIDENCE (D)** — `helpers/sqlite_db_helper.py:11192-11194` — no `has_indicator` guard:
```python
indicator_tokens = fallback_df['wac_generic_indicator'].astype(str).str.strip().str.upper()
fallback_df['is_generic_wac'] = indicator_tokens.isin(generic_truthy_values)
```

**⚠ Money impact:** a generic drug with a blank WAC indicator is priced at full WAC by Paths A/B and at 96% of WAC by Path D — a 4% reduction applied to a drug that should not receive it.

---

### R-09 — WAC row must be positive

**Rule:** A WAC candidate is only produced when `wac_by_unit > 0`. NULL, zero and negative values yield no WAC candidate.

**EVIDENCE** — `helpers/sqlite_db_helper.py:9937`: `if wac_by_unit is not None and wac_by_unit > 0:`
**EVIDENCE** — `helpers/batch_calculator.py:999-1003`: `np.where(wac_values > 0, ..., np.nan)`

Same guard for FUL: `sqlite_db_helper.py:9802`, `:9880`; `batch_calculator.py:844`. Same for AAC: `:9748`; `:843`.

**INFERENCE** — Because every reference source requires a strictly positive value, a legitimately-zero reference price is indistinguishable from a missing one. Both route to the next method in the ladder.

---

### R-10 — Any exception during rate calculation ⇒ Take Action

**Rule:** If anything throws while pricing a claim, the claim silently becomes `Take Action` with rate 0.

**EVIDENCE** — `helpers/sqlite_db_helper.py:9979-9981`:
```python
except Exception as e:
    print(f"[MEDICAID CALC] Error calculating medicaid rate: {e}")
    return 0.0, "Take Action"
```

**EVIDENCE — a second, broader swallow** — `helpers/sqlite_db_helper.py:10520-10529`, in `calculate_user_data_columns`:
```python
except Exception as e:
    print(f"[CALC COLUMNS] Error calculating columns for record: {e}")
    calculated_record.update({
        'payment': 0, 'expected_paid': 0, 'difference': 0,
        'new_paid': calculated_record.get('total_paid', 0),
        'new_owed': 0, 'medicaid_rate': 0.0, ...
    })
```

A failure anywhere in column calculation zeroes the money fields and continues. The error is printed to stdout, not raised.

**EVIDENCE — Path A swallows FUL and WAC errors separately** — `batch_calculator.py:832-833` (FUL precompute), `:923-925` (FUL fallback), `:944-949` (WAC retrieval). Each logs and continues with `NaN`, so a reference-load failure silently degrades every claim in the batch to the next method down the ladder rather than failing the import.

---

## 2. Money-Formula Branches

### R-11 — Rate must be positive for expected_paid to be non-zero

**Rule:** If `medicaid_rate <= 0`, `expected_paid` is 0.00 — the dispensing fee is **not** paid out on its own.

**EVIDENCE** — `helpers/batch_calculator.py:1098-1102`:
```python
df['expected_paid'] = np.where(df['medicaid_rate'] > 0, (np.floor(...)/100).round(2), 0.0)
```
**EVIDENCE** — `helpers/sqlite_db_helper.py:330-331` (`_should_suppress_expected`): `if rate_value <= 0: return True, rate_value`
**EVIDENCE** — `pharmacybooks.py:7955`, `:8870`, `:13089`, `:6444` — same `np.where(rate > 0, floored, 0.0)` guard in the display layer.

Consistent across all six paths.

---

### R-12 — Zero-rate rows have difference and owed forced to zero

**Rule:** Where the rate is not positive, `difference` and `new_owed` are overwritten with 0.0 *after* being computed.

**EVIDENCE** — `helpers/batch_calculator.py:1116-1118`:
```python
zero_rate_mask = df['medicaid_rate'] <= 0
if zero_rate_mask.any():
    df.loc[zero_rate_mask, ['difference', 'new_owed']] = 0.0
```
**EVIDENCE** — `pharmacybooks.py:7958-7960` and `:8871-8873` clamp `difference` only (not `new_owed`, which is not computed there).

**INFERENCE** — Without this clamp, a zero-rate claim would show `difference = paid − 0 = paid`, i.e. the full payment would read as an overpayment. The clamp exists to suppress that.

---

### R-13 — Take Action suppresses expected, difference and owed together

**Rule:** If the method starts with `"take action"` (case-insensitive) **or** the rate is un-coercible **or** the rate is ≤ 0, then expected_paid, difference and new_owed are all 0.00.

**EVIDENCE** — `helpers/sqlite_db_helper.py:547-554`:
```python
suppress_expected, _ = SQLiteDatabaseHelper._should_suppress_expected(medicaid_method, medicaid_rate)
...
if suppress_expected:
    return 0.0, 0.0, 0.0
```
**EVIDENCE** — the `.startswith` test, `:317-319`:
```python
token = (medicaid_method or '').strip().lower()
return token.startswith('take action')
```

**Applies to Paths B, C, D** (all route through `_finalize_medicaid_financials`). **Path A has no method-based suppression** — only the numeric guard R-11/R-12.

---

### R-14 — Path E drops the quantity multiplier for WAC methods ⚠⚠

**Rule (Path E only):** If the method string contains `"WAC"` (uppercased), the benchmark base is the per-unit rate **alone**, not quantity × rate.

**EVIDENCE** — `helpers/medicaid_rate_workflow.py:340-347`:
```python
wac_mask = method_series.str.upper().str.contains('WAC')
qty_component = medicaid_claims['qty'] * medicaid_claims['medicaid_rate']
base_amount = np.where(wac_mask, medicaid_claims['medicaid_rate'], qty_component)
medicaid_claims['expected_paid'] = np.where(
    medicaid_claims['medicaid_rate'] > 0,
    np.floor((base_amount + FIXED_FEE) * 100) / 100,
    0.0
)
```

**All other paths always multiply by qty** — `sqlite_db_helper.py:344`, `batch_calculator.py:1097`, `sqlite_db_helper.py:11247`, `pharmacybooks.py:6442`/`7790`/`7952`/`8868`/`13087`.

**⚠⚠ Money impact:** for a GWAC claim of 90 units at $1.20/unit, Path E computes `floor((1.20 + 10.64)×100)/100 = $11.84`; every other path computes `floor((108.00 + 10.64)×100)/100 = $118.64`. Worked in doc 07 §V-11.

Doc 01 §7.2 records the two contradicting docstrings.

---

### R-15 — Two dispensing fees are live ⚠⚠

**Rule:** The fee added to the benchmark is **10.64** on Paths A, B, D, E, F and **11.85** on Path C.

**EVIDENCE — 10.64:** `pharmacybooks.py:236`; `helpers/batch_calculator.py:80`; `helpers/medicaid_rate_workflow.py:83`; `helpers/sqlite_db_helper.py:9084`, `:9180`, `:10420`, `:11247`.
**EVIDENCE — 11.85:** `helpers/sqlite_db_helper.py:3662` (inside `recalculate_script_fields`), `:567` (default parameter of `calculate_medicaid_financials`).

**Trigger for Path C:** `pharmacybooks.py:1576`, inside `EditFieldDialog`:
```python
recalc_success = self.db.recalculate_script_fields(self.script)
```

**⚠⚠ Money impact:** editing any field on a claim through the edit dialog re-prices that claim with a fee $1.21 higher than the fee used at import. Full inventory and the false comment in doc 03 §2.

---

### R-16 — The 11.85 default parameter is currently unreached

**Rule:** `calculate_medicaid_financials` defaults `fixed_fee` to 11.85, but both live callers pass 10.64 explicitly.

**EVIDENCE** — `helpers/sqlite_db_helper.py:560-567`:
```python
def calculate_medicaid_financials(self, qty, medicaid_rate, medicaid_method,
                                  total_paid, payment, fixed_fee: float = 11.85) -> Dict[str, float]:
```
**EVIDENCE — callers** — `pharmacybooks.py:2143` and `:2330`, both `fixed_fee=FIXED_FEE` (= 10.64).

**INFERENCE** — The default is latent: any future caller that omits the argument silently switches that claim to the 11.85 fee. It is not currently exercised.

---

### R-17 — new_paid: addition, in every path

**Rule:** `new_paid = total_paid + payment`.

**EVIDENCE** — `helpers/batch_calculator.py:1106`: `df['new_paid'] = (df['total_paid'] + df['payment']).round(2)`
**EVIDENCE** — `helpers/sqlite_db_helper.py:574`: `new_paid = round(total_value + payment_value, 2)`
**EVIDENCE** — `helpers/sqlite_db_helper.py:10504`: `new_paid = total_paid + payment`
**EVIDENCE** — `pharmacybooks.py:6499`: `df_prepared['new_paid'] = df_prepared['total_paid'] + df_prepared['payment']`
**EVIDENCE** — `pharmacybooks.py:7108`: `visible_copy['new_paid'] = visible_copy['total_paid'] + visible_copy['latest_payment']`

**CLAIM CONTRADICTED** — `helpers/batch_calculator.py:1067` documents `new_paid = total_paid - payment` (subtraction). The code four lines of context away uses addition. The docstring is wrong; five independent code sites agree on addition. See doc 08 Q-02.

---

### R-18 — difference: two different formulas ⚠

**Rule (Path A):** `difference = new_paid − expected_paid` — i.e. payments **are** included.
**EVIDENCE** — `helpers/batch_calculator.py:1110`:
```python
df['difference'] = (df['new_paid'] - df['expected_paid']).round(2)
```

**Rule (Paths B, C, D):** `difference = total_paid − expected_paid` — i.e. payments are **excluded**.
**EVIDENCE** — `helpers/sqlite_db_helper.py:556`:
```python
difference = round(total_value - expected_value, 2)
```

**Rule (Path F, most tabs):** `difference = total_paid − expected_paid`, matching B/C/D.
**EVIDENCE** — `pharmacybooks.py:7797`, `:7959`, `:8871`, `:13090`.

**⚠ Money impact:** once a check payment is recorded against a claim, Path A's `difference` moves and the other paths' does not. The two disagree by exactly the payment amount. Both are signed the same way (paid minus expected), so both are negative when underpaid.

**CLAIM CONTRADICTED** — `helpers/batch_calculator.py:1068` documents `difference = expected_paid - new_paid`, the **opposite sign** to the code at `:1110`.

---

### R-19 — new_owed: the sign is inverted between paths ⚠⚠

**Rule (Path A):** `new_owed = max(new_paid − expected_paid, 0)`.
**EVIDENCE** — `helpers/batch_calculator.py:1114`:
```python
df['new_owed'] = np.maximum(df['difference'], 0).round(2)
```
where `difference = new_paid − expected_paid` (R-18). Positive when the pharmacy was paid **more** than expected.

**Rule (Paths B, C, D):** `new_owed = expected_paid − new_paid`, unclamped.
**EVIDENCE** — `helpers/sqlite_db_helper.py:557`:
```python
new_owed = round(expected_value - new_paid_value, 2)
```
Positive when the pharmacy was paid **less** than expected.

**Rule (Path F):** `owed = expected_paid − new_paid`, matching B/C/D.
**EVIDENCE** — `pharmacybooks.py:6500`: `df_prepared['owed'] = df_prepared['expected_paid'] - df_prepared['new_paid']`
**EVIDENCE** — `pharmacybooks.py:7110`: `current_owed = (visible_copy['expected_paid'] - visible_copy['new_paid'])`
**EVIDENCE** — `pharmacybooks.py:7081`: `original_owed = (visible_copy['expected_paid'] - visible_copy['total_paid'])`

**⚠⚠ These are opposite quantities under the same column name.** For an underpaid claim (the entire premise of the application), Path B/C/D/F yield a positive `new_owed`; Path A yields `0` — because `max(negative, 0) = 0`. For an overpaid claim, Path A yields a positive `new_owed` and the others yield a negative one.

**INFERENCE** — Since `BatchCalculator` runs on import (`data_importer.py:886`) and `_finalize_medicaid_financials` runs on per-record calculation and recalc, the stored value of `new_owed` depends on which code last touched the row. Worked in doc 07 §V-13.

**CLAIM CONTRADICTED** — `helpers/batch_calculator.py:1069` documents `new_owed = difference (if positive)` and `:1068` documents `difference = expected_paid - new_paid`. Taken together the docstring describes the Path B/C/D convention, while the code implements the inverse.

---

## 3. Payer-Classification Branches (they gate which money rules apply)

### R-20 — Cash detection, three independent triggers

**Rule:** A claim is Cash if **any** of: the insurance description contains `"cash"` (case-insensitive); **or** BIN, PCN, group and network_id are all blank; **or** the insurance description is blank.

**EVIDENCE** — `helpers/batch_calculator.py:548-565`:
```python
insurance_lower = insurance_series.str.lower()
contains_cash = insurance_lower.str.contains('cash', na=False)
insurance_blank = insurance_series == ''
missing_identifiers = (bin_series == '') & (pcn_series == '') & (group_series == '') & (network_series == '')
cash_mask = contains_cash | missing_identifiers | insurance_blank
```

Placeholder strings `"nan"`, `"none"`, `"null"` are normalised to blank first (`:546`).

**Effect:** `payer_type = 'Cash'`, `match = 'Cash'`, `pbm_name = ''`, `pbm_key = {"match_type":"cash"}` (`:592-595`).

**Order matters:** cash detection is Step 4, after PBM (Step 2) and Medicare (Step 3) matching (`batch_calculator.py:207-219`). Cash therefore **overwrites** any PBM or Medicare payer_type already assigned.

**Money impact:** the dashboard tabs filter on `payer_type` (`pharmacybooks.py:7071`, `:7117`, `:13079`). A claim classified Cash appears in no Commercial, Federal or Medicaid total.

---

### R-21 — Medicare match overrides PBM match

**Rule:** After PBM matching, a Medicare-list hit replaces `payer_type`, and the values `Medicare` and `Tricare` are both rewritten to `Federal`.

**EVIDENCE** — `helpers/batch_calculator.py:673-678`:
```python
medicare_matched = result_df['payer_type_medicare'].notna()
if medicare_matched.any():
    medicare_payer = result_df.loc[medicare_matched, 'payer_type_medicare'].fillna('Medicare')
    medicare_payer = medicare_payer.replace(['Medicare', 'Tricare'], 'Federal')
    result_df.loc[medicare_matched, 'payer_type'] = medicare_payer
```

**Two-stage match:** first on BIN+PCN+contract_id (`:649-654`); unmatched rows retry on BIN+PCN only, de-duplicated (`:660-667`).

**CLAIM CONTRADICTED** — `helpers/sqlite_db_helper.py:9997` states the payer-type strategy is *"NO Medicare list matching, NO normalization logic"*. Path A performs exactly that matching and normalisation. The docstring describes Path B's simplified strategy; Path A did not adopt it.

---

### R-22 — PBM match is most-specific-wins

**Rule:** PBM rows are scored by how many of PCN, group and network_id they populate (0–3). Rows are applied in descending specificity; a claim is only overwritten by a strictly more specific rule.

**EVIDENCE** — `helpers/batch_calculator.py:405-414`, `:437-461`:
```python
pbm_df['specificity'] = pcn_flag + group_flag + network_flag
sorted_pbm = pbm_df.sort_values(['specificity','row_order'], ascending=[False, True])
for _, pbm_row in sorted_pbm.iterrows():
    mask = (user_df['_bin_norm'] == bin_key) & (user_df['_match_specificity'] < spec)
    if pbm_row['_pcn_norm']:     mask &= user_df['_pcn_norm'] == pbm_row['_pcn_norm']
    if pbm_row['_group_norm']:   mask &= user_df['_group_norm'] == pbm_row['_group_norm']
    if pbm_row['_network_norm']: mask &= user_df['_network_norm'] == pbm_row['_network_norm']
```

Rows with a blank normalised BIN are dropped before matching (`:388`). Full detail in doc 04.

---

### R-23 — Payer type is not a money input, but it is a money *filter*

**INFERENCE** — No formula in any path reads `payer_type`. It determines which dashboard tab and which export a claim lands in, and Path E filters to `payer_type == 'medicaid'` before pricing.

**EVIDENCE** — `helpers/medicaid_rate_workflow.py:324`:
```python
medicaid_claims = df[df['payer_type'].fillna('').astype(str).str.lower().str.strip() == 'medicaid'].copy()
```
**EVIDENCE** — `pharmacybooks.py:13079`: `df = df[df['payer_type_lower'] == 'medicaid'].copy()`

---

## 4. Payment-Source Branches

### R-24 — Three payment-source modes

**EVIDENCE** — `pharmacybooks.py:6410-6417`, `_prepare_dashboard_tab_dataframe(payment_source=...)`. Unknown values raise (`:6495`).

| Mode | Payment used | Evidence |
|---|---|---|
| `'db'` | check-payment sum if `> 0.005`, else the stored `payment` column | `pharmacybooks.py:6459` |
| `'row'` | the stored `payment` column only | `pharmacybooks.py:6467-6472` |
| `'row_and_db'` | stored `payment` **plus** check-payment sum | `pharmacybooks.py:6483` |

**EVIDENCE** — `'db'` selection, `pharmacybooks.py:6459`:
```python
fallback_payment = np.where(check_payment > CURRENCY_EPSILON, check_payment, legacy_payment)
```

**⚠ Note the asymmetry:** `'db'` treats the two sources as alternatives (either/or); `'row_and_db'` treats them as additive. A claim carrying both a legacy `payment` value and check payments produces different `new_paid` under the two modes. Which mode applies is decided per dashboard tab at the call site.

---

### R-25 — override_difference_with_owed flips the difference column's meaning

**Rule:** When `override_difference_with_owed=True`, the displayed `difference` is replaced by `owed` (= `expected_paid − new_paid`) — inverting its sign relative to the stored value.

**EVIDENCE** — `pharmacybooks.py:6500-6504`:
```python
df_prepared['owed'] = df_prepared['expected_paid'] - df_prepared['new_paid']
if 'difference' in df_prepared.columns and not override_difference_with_owed:
    df_prepared['difference'] = pd.to_numeric(df_prepared['difference'], errors='coerce').fillna(0.0)
else:
    df_prepared['difference'] = df_prepared['owed']
```

**Call sites** — `pharmacybooks.py:7404-7405` uses `False`; `:8281-8282`, `:8351-8352`, `:8429-8430` use `True`.

**INFERENCE** — Different dashboard tabs therefore display a column labelled "difference" that carries opposite signs. Whether this is intentional presentation or an inconsistency is doc 08 Q-08.

---

### R-26 — Underpaid filter uses a threshold, not zero

**Rule:** The Commercial "Underpaid" filter keeps rows where `owed > max(0.005, ALDOI minimum)`. Any other non-`All` filter keeps rows where `round(difference, 2) != 0`.

**EVIDENCE** — `pharmacybooks.py:7407-7412`:
```python
min_owed_threshold = self._get_aldoi_min_owed_threshold()
owed_cutoff = max(CURRENCY_EPSILON, min_owed_threshold)
if flt == 'Underpaid':
    df_display = df_display[df_display['owed'] > owed_cutoff]
elif flt != 'All':
    df_display = df_display[df_display['difference'].round(2) != 0]
```

**EVIDENCE** — the threshold floor, `pharmacybooks.py:6732-6742`:
```python
if threshold <= 0:
    return CURRENCY_EPSILON
return max(CURRENCY_EPSILON, threshold)
```

So even with the ALDOI minimum set to 0, claims owed a half-cent or less are excluded.

---

### R-27 — Medicaid rebills and opportunity badges keep only negative differences

**Rule:** Both summaries keep only rows where `difference < 0` (underpaid) and report the sum of the absolute value.

**EVIDENCE** — `pharmacybooks.py:8877`: `df = df[df['difference'] < 0].copy()`
**EVIDENCE** — `pharmacybooks.py:13092-13097`:
```python
df = df[df['difference'] < 0].copy()
...
missed_total = float((-df['difference']).sum())
return len(df), round(missed_total, 2)
```

Strict `< 0` — a claim underpaid by exactly zero is excluded, and there is no epsilon here (unlike R-26).

---

### R-28 — Path E's non-zero test uses a half-cent tolerance

**EVIDENCE** — `helpers/medicaid_rate_workflow.py:352-357`:
```python
non_zero_mask = ~np.isclose(medicaid_claims['difference'].fillna(0.0), 0.0, atol=0.005)
claims_needing_action = medicaid_claims[non_zero_mask].copy()
```

Path E tolerates ±$0.005; `pharmacybooks.py:7411` uses exact `round(...,2) != 0`; `pharmacybooks.py:8877` uses exact `< 0`. Three different zero-tests across the engine.

---

## 5. The Cases the Briefing Asked About That Do Not Exist

Operator directive named brand-vs-generic, missing reference rows, zero/negative quantities, reversals and partial fills. The first two are covered above. The remaining three:

### G-01 — Negative quantities: NOT FOUND

**GAP** — No path tests the sign of `qty`. Searches for `qty < 0`, `abs(qty)` and negative-quantity handling across `helpers/` and `pharmacybooks.py` return nothing.

**EVIDENCE of the coercion that does exist** — `helpers/batch_calculator.py:1078-1079`:
```python
qty_source = df['qty'] if 'qty' in df.columns else pd.Series(0.0, index=df.index)
df['qty'] = pd.to_numeric(qty_source, errors='coerce').fillna(0)
```
Non-numeric becomes 0; a negative number passes through unchanged.

**INFERENCE** — A negative qty flows straight into `qty × medicaid_rate`, producing a negative base. Since the rate is still positive, R-11's `rate > 0` guard does **not** fire, so `expected_paid` becomes `floor((negative + 10.64)×100)/100` — possibly negative. Traced in doc 07 §V-14.

### G-02 — Reversals: NOT FOUND

**GAP** — No occurrence of `reversal`, `reversed`, or any equivalent concept in `helpers/` or `pharmacybooks.py`. There is no reversal flag, no reversal branch, and no netting of a reversed claim against its original.

### G-03 — Partial fills: NOT FOUND

**GAP** — No occurrence of `partial fill` or `partial_fill` anywhere in the codebase. No branch distinguishes a partial fill from a complete one; `qty` is taken at face value.

### G-04 — Days supply: NOT FOUND

**GAP** — No formula in any path reads a days-supply field. Quantity is the only volume input.

---

## 6. Branch Inventory — Quick Reference

| ID | Rule | Paths | Money impact |
|---|---|---|---|
| R-01 | Manual override preserved | B only | rate |
| R-02 | Missing NDC/date ⇒ Take Action | B only | total suppression |
| R-03 | Brand + AAC ⇒ AAC, skip FUL | A, B | method + rate |
| R-04 | Generic + AAC + FUL ≤ AAC ⇒ FUL | A, B | rate |
| R-05 | Generic source differs ⚠ | A vs B | method + rate |
| R-06 | No AAC ⇒ lowest of FUL/WAC | A, B, D | rate |
| R-07 | GWAC ×1 / BWAC ×0.96 | A, B, D | rate |
| R-08 | Blank indicator ⇒ brand in D ⚠ | D vs A/B | 4% of rate |
| R-09 | Reference values must be > 0 | all | method selection |
| R-10 | Exceptions ⇒ Take Action / zeroes | B | total suppression |
| R-11 | rate > 0 required for expected | all | expected |
| R-12 | Zero-rate clamps difference/owed | A, F | difference, owed |
| R-13 | Take Action suppresses all three | B, C, D | all |
| R-14 | WAC skips qty multiplier ⚠⚠ | E only | orders of magnitude |
| R-15 | Fee 10.64 vs 11.85 ⚠⚠ | C vs rest | $1.21 |
| R-16 | 11.85 default unreached | — | latent |
| R-17 | new_paid = total + payment | all | new_paid |
| R-18 | difference base differs ⚠ | A vs B/C/D/F | payment amount |
| R-19 | new_owed sign inverted ⚠⚠ | A vs B/C/D/F | sign |
| R-20 | Cash: 3 triggers, overwrites | A | tab membership |
| R-21 | Medicare overrides PBM | A | tab membership |
| R-22 | PBM most-specific-wins | A | tab membership |
| R-24 | 3 payment-source modes | F | new_paid |
| R-25 | override_difference_with_owed | F | sign of displayed difference |
| R-26 | Underpaid threshold ≥ 0.005 | F | row inclusion |
| R-27 | Rebills keep difference < 0 | F | row inclusion |
| R-28 | Path E tolerance ±0.005 | E | row inclusion |
| G-01…G-04 | Negative qty / reversals / partial fills / days supply | **none** | **NOT FOUND** |

---

*Related: doc 01 (methods), doc 03 (constants), doc 06 (rounding), doc 07 (worked vectors), doc 08 (questions).*

# MATH_SPEC-04 — PBM MATCHING

> **Complete matching logic: normalization steps, key generation, the BIN 004146 case, and every other BIN/PCN-specific exception found anywhere in the repo — including the `tools/` diagnostic scripts.**
> Per operator directive #4, `tools/` and all 004146-referencing files are in scope.
> **Generated:** 2026-08-09

---

## 0. First — The Briefing's Function Name

**GAP** — The briefing specifies *"the complete `derive_pbm_key` logic"*. **`derive_pbm_key` does not exist anywhere in this repository.** Searched across all 344 `.py` files: zero occurrences.

The functions that actually generate PBM keys are:

| Function | File:line | Output format | Used for |
|---|---|---|---|
| `build_pbm_key` | `helpers/pbm_utils.py:168` | hyphen string — `"610279-123"` | **pbm_info** reference keys |
| `build_pbm_key` | `helpers/payer_type_matcher.py:185` | hyphen string | deprecated (`:218`) |
| `generate_pbm_key_string` | `helpers/payer_type_matcher.py:343` | **JSON** — `{"bin":"610279","match_type":"pbm","pcn":"123"}` | **user_data** claim keys |
| `generate_pbm_key_for_record` | `helpers/pbm_key_backfill_migration.py:146` | JSON (wraps the above) | legacy backfill |
| `_build_pbm_key` (closure) | `helpers/batch_calculator.py:466` | JSON (wraps `generate_pbm_key_string`) | import path |
| `_build_pbm_key` (closure) | `helpers/sqlite_db_helper.py:4785` | — | internal |
| `generate_pbm_key` | `tools/preview_match_keys.py:77` | hyphen string | diagnostic only |
| `build_pbm_key` | `tools/backfill_pbm_key_and_check_004146.py:19` | own reimplementation | diagnostic only |

**⚠ Two incompatible key formats coexist under one column name.** `pbm_info.pbm_key` holds hyphen-delimited strings; `user_data.pbm_key` holds JSON documents. They are never compared to each other.

---

## 1. Two Entirely Different Matching Algorithms

This is the structural headline of this document.

| | **ALGORITHM 1 — Field Comparison** | **ALGORITHM 2 — Key Equality** |
|---|---|---|
| Location | `helpers/batch_calculator.py:310-526` (`_match_pbm_vectorized`) | `helpers/payer_type_matcher.py:~540-605` (`get_payer_type_and_pbm_key_for_record`) |
| Path | A (import) | B (per-record) |
| Mechanism | Compare normalised BIN/PCN/group/network **field by field** | Build a candidate key, test **string equality** against `pbm_info.pbm_key` |
| Uses `matching_type`? | ❌ **No** | ✅ Yes — required |
| Uses `pbm_info.pbm_key`? | ❌ **No** | ✅ Yes — it *is* the match test |
| Rule selection | most-specific-wins, computed from populated fields | first `pbm_info` row whose stored key equals the candidate |
| Unmatched result | `payer_type = ''` | `('', '', <json key>, 'none')` |

**EVIDENCE — Algorithm 1 never reads `matching_type`.** `helpers/batch_calculator.py:397-414` selects only `pbm_name`, `email`, `payer_type` and derives specificity from which of `_pcn_norm` / `_group_norm` / `_network_norm` are non-empty. The `matching_type` column is loaded into the DataFrame (`reference_data_manager.py:397`) and never referenced.

**EVIDENCE — Algorithm 2 requires it.** `helpers/payer_type_matcher.py:568-571`:
```python
matching_type = pbm_entry.get('matching_type')
# Skip entries with invalid/missing matching_type - no default fallback
if matching_type is None:
    continue
```

**⚠ Consequence:** a `pbm_info` row with a NULL `matching_type` is **invisible** to Algorithm 2 and **fully active** in Algorithm 1. The same claim can match a PBM on import and fail to match on per-record recalculation.

---

## 2. Normalization — Four Different Functions, Two Opposite Directions

### 2.1 The canonical strip-zeros normalizers

**`normalize_bin`** — **EVIDENCE** `helpers/pbm_utils.py:61-110`:
```python
def normalize_bin(bin_value: str) -> str:
    if not bin_value:
        return ''
    value = ''.join(
        ch for ch in str(bin_value).strip()
        if unicodedata.category(ch)[0] not in {'C', 'Z'}      # drop control + separator chars
    )
    if not value:
        return ''
    value = value.lower()
    if value.isdigit():
        value = value.lstrip('0')
        if not value:
            value = '0'
    return value
```

Steps, in order:
1. Cast to `str`, `.strip()`
2. **Remove every Unicode control (`C*`) and separator (`Z*`) character** — this is the invisible-character defence
3. Lowercase
4. If the remainder is all digits, strip leading zeros; if that empties it, keep a single `"0"`

`'004146' → '4146'` · `'0004146' → '4146'` · `'000' → '0'` · `'' → ''` · `None → ''`

**Critical:** the zero-strip is guarded by `value.isdigit()`. An alphanumeric BIN keeps its leading zeros. A BIN contaminated with a non-digit character (see §6.1) fails `isdigit()` and therefore **retains its leading zeros** — `"'004146"` would not normalise to `4146`.

**`normalize_component`** — **EVIDENCE** `helpers/pbm_utils.py:113-165`. Same algorithm, applied to PCN / group / network_id, with the control/separator strip performed twice (`:141-144` and `:153-156`).

**`normalize_key_component`** — **EVIDENCE** `helpers/payer_type_matcher.py` (docstring: *"canonical normalization function used for all pbm_key generation"*). Same four steps: trim → lowercase → strip leading zeros → remove internal whitespace.

**`strip_leading_zeros`** — **EVIDENCE** `helpers/payer_type_matcher.py:139-177`, marked **DEPRECATED** at `:141-142` but still called live at `helpers/batch_calculator.py:474-477`, `:729-731`, and `:285`.

Its zero-strip is **not** guarded by `isdigit()`:
```python
value = str(value).strip()
value = value.lstrip('0')
if not value or not value.isdigit():
    return '0' if value == '' else value
return value
```

**⚠ DIVERGENCE M-01.** For an alphanumeric identifier beginning with zero — e.g. `"0ABC"`:
- `normalize_bin` / `normalize_component`: `isdigit()` is False → **`"0abc"`** (zeros preserved)
- `strip_leading_zeros`: unconditional `lstrip('0')` → **`"ABC"`** (zeros stripped, and **no lowercasing** — it never lowercases)

Path A uses `normalize_bin`/`normalize_component` for **matching** (`batch_calculator.py:372-375`) and `strip_leading_zeros` for **key generation** (`:474-477`). The same claim is normalised two different ways within one function.

### 2.2 The opposite direction — zero-padding

**`normalize_bin_format`** — **EVIDENCE** `helpers/payer_type_matcher.py`:
```python
bin_str = re.sub(r'\D', '', bin_str)   # digits only
...
# Pad to 6 digits
return bin_str.zfill(6)
```
Docstring: *"This is different from key generation which strips leading zeros."*

**`tools/bin_normalizer.py:normalize_bin`** — **EVIDENCE** `tools/bin_normalizer.py:19-31`:
```python
def normalize_bin(s, width=6):
    """
    Examples:
      normalize_bin("4146") -> "004146"
      normalize_bin("004146") -> "004146"
      normalize_bin("'004146") -> "004146"
    """
    d = digits_only(s)
    if not d:
        return None
    return d.zfill(width)
```

**⚠⚠ NAME COLLISION M-02.** Two functions named `normalize_bin` exist in this repository and they do **exactly opposite** things:

| | `helpers/pbm_utils.py:61` | `tools/bin_normalizer.py:19` |
|---|---|---|
| `"004146"` → | `"4146"` | `"004146"` |
| `"4146"` → | `"4146"` | `"004146"` |
| `"'004146"` → | `"'004146"` (isdigit fails) | `"004146"` |
| empty → | `""` | `None` |

The `tools/` version also strips **all** non-digits via regex, which the `helpers/` version does not. Importing the wrong one silently inverts every key in the system.

### 2.3 Where each form is stored

**EVIDENCE — raw BIN preserved, normalized_bin derived** — `helpers/data_importer.py:508-521`:
```python
# Keep the raw imported BIN as-is (preserve leading zeros)
df_clean['bin'] = df_clean['bin'].astype(str).str.strip()
df_clean['bin'] = df_clean['bin'].replace(['nan', 'NaN', 'None'], '')

# Compute normalized_bin: digits only, then strip leading zeros
def compute_normalized(x):
    d = digits_only(x)
    if not d:
        return ''
    # strip leading zeros: repo tests expect '004146' -> '4146'
    s = d.lstrip('0')
    return s if s != '' else '0'
df_clean['normalized_bin'] = df_clean['bin'].apply(compute_normalized)
```
This is a **fifth** normalization implementation — inline, digits-only-then-strip. Note it applies `digits_only` first, so it *does* survive apostrophe contamination where `normalize_bin` does not.

**EVIDENCE — Path A recomputes `normalized_bin` yet again** — `helpers/batch_calculator.py:283-286`:
```python
if 'bin' in result_df.columns:
    from .payer_type_matcher import strip_leading_zeros
    result_df['normalized_bin'] = result_df['bin'].fillna('').astype(str).apply(strip_leading_zeros)
```
Using the deprecated `strip_leading_zeros` — **not** the `digits_only`-first version used at import. Sixth implementation.

**EVIDENCE — pbm_info BIN is zero-padded to 6** — `helpers/pbm_file_loader.py:554-557` (comment: *"ensure 6-digit format with leading zeros"*).

**EVIDENCE — the lookup accommodates both** — `helpers/payer_type_matcher.py` `find_pbm_info_by_bin`:
```python
bin_norm = normalize_bin(bin_value)
bin_padded = bin_norm.zfill(6)
cursor = conn.execute("""
    SELECT pbm_name, payer_type, matching_type, pcn, network_id, group_field, pbm_key
    FROM pbm_info WHERE bin = ? OR bin = ?
""", (bin_norm, bin_padded))
```

**Summary of BIN forms in flight:** raw (`user_data.bin`), stripped (`user_data.normalized_bin`, computed six different ways), padded-6 (`pbm_info.bin`), and stripped again inside keys.

---

## 3. Algorithm 1 — Field Comparison (Path A, the import path)

### 3.1 Preparation

**EVIDENCE** — `helpers/batch_calculator.py:356-364`:
```python
def _prepare_series(frame, column) -> pd.Series:
    if column in frame.columns:
        series = frame[column]
    else:
        series = pd.Series('', index=frame.index, dtype=object)
    series = series.fillna('').astype(str)
    return series.apply(lambda value: '' if value.strip().lower() == 'nan' else value)
```
Only the literal `"nan"` is blanked here — **not** `"none"` or `"null"`, which *are* blanked in cash detection (`:546`). See doc 03 §8.1.

**EVIDENCE** — normalisation applied to both sides, `:372-386`:
```python
user_df['_bin_norm']     = user_bin_raw.apply(normalize_bin)
user_df['_pcn_norm']     = user_pcn_raw.apply(normalize_component)
user_df['_group_norm']   = user_group_raw.apply(normalize_component)
user_df['_network_norm'] = user_network_raw.apply(normalize_component)
```
Claim side reads `group_field`; PBM side reads `group` (`:380`) — renamed during load at `reference_data_manager.py:412-414`.

**EVIDENCE — PBM rows without a BIN are dropped** — `:388`: `pbm_df = pbm_df[pbm_df['_bin_norm'] != '']`

### 3.2 Specificity scoring

**EVIDENCE** — `helpers/batch_calculator.py:402-414`:
```python
pbm_df['pcn_flag']     = pbm_df['_pcn_norm'] != ''
pbm_df['group_flag']   = pbm_df['_group_norm'] != ''
pbm_df['network_flag'] = pbm_df['_network_norm'] != ''
pbm_df['specificity']  = pcn_flag + group_flag + network_flag        # 0..3

pcn_weight     = pbm_df['pcn_flag'].astype(int)          # 1
group_weight   = pbm_df['group_flag'].astype(int) * 2    # 2
network_weight = pbm_df['network_flag'].astype(int) * 4  # 4
pbm_df['match_mask'] = pcn_weight + group_weight + network_weight    # 0..7
pbm_df['row_order']  = np.arange(len(pbm_df))
```

Two separate scores: `specificity` (a count, drives precedence) and `match_mask` (a bitmask, drives the display label at `:416-426`).

### 3.3 Application loop

**EVIDENCE** — `helpers/batch_calculator.py:437-461`:
```python
sorted_pbm = pbm_df.sort_values(['specificity', 'row_order'], ascending=[False, True])

for _, pbm_row in sorted_pbm.iterrows():
    bin_key = pbm_row['_bin_norm']
    if not bin_key:
        continue
    spec = int(pbm_row['specificity'])
    mask = (user_df['_bin_norm'] == bin_key) & (user_df['_match_specificity'] < spec)
    if pbm_row['_pcn_norm']:     mask &= user_df['_pcn_norm']     == pbm_row['_pcn_norm']
    if pbm_row['_group_norm']:   mask &= user_df['_group_norm']   == pbm_row['_group_norm']
    if pbm_row['_network_norm']: mask &= user_df['_network_norm'] == pbm_row['_network_norm']
    if not mask.any():
        continue
    user_df.loc[mask, 'payer_type']          = pbm_row['payer_type']
    user_df.loc[mask, 'pbm_name']            = pbm_row['pbm_name']
    user_df.loc[mask, 'email']               = pbm_row['email']
    user_df.loc[mask, 'match']               = pbm_row['match_label']
    user_df.loc[mask, '_match_specificity']  = spec
```

Rules in plain English:

1. **BIN must match exactly** (after normalisation). BIN is mandatory.
2. **A blank field in the PBM row is a wildcard.** Only populated fields constrain the match.
3. **More specific wins.** `_match_specificity` starts at `-1` (`:435`); a row only overwrites a claim when its specificity is strictly greater than what already claimed it.
4. **Equal specificity: first row in file order wins.** `< spec` is strict, so a later row of the same specificity cannot displace an earlier one. `row_order` is the original `pbm_info` sequence.

**Note:** this is `.iterrows()` over the PBM table inside a module whose header (`batch_calculator.py:10`) declares *"NO .iterrows() or .itertuples() loops"*. The loop is over reference rows, not claims — recorded as a CLAIM/EVIDENCE mismatch on the module docstring, with no money effect.

### 3.4 Key generation (JSON)

**EVIDENCE** — `helpers/batch_calculator.py:466-490`:
```python
def _build_pbm_key(bin_val, pcn_val, group_val, network_val, payer_val):
    payer_clean = payer_val.strip().lower()
    if payer_clean == 'cash':
        return generate_pbm_key_string(match_type='cash')
    if not bin_val:
        return generate_pbm_key_string(match_type='none')
    match_type = 'pbm' if payer_clean else 'none'
    return generate_pbm_key_string(
        bin_value=strip_leading_zeros(bin_val) if bin_val else '',
        pcn_value=strip_leading_zeros(pcn_val) if pcn_val else '',
        group_value=strip_leading_zeros(group_val) if group_val else '',
        network_id_value=strip_leading_zeros(network_val) if network_val else '',
        match_type=match_type
    )
```

**The generated key records all four raw fields regardless of which ones actually matched.** It is a transparency artefact, not the match criterion — confirmed by the comment at `:463`: *"Generate pbm_key for transparency/debugging"*.

**EVIDENCE — the JSON serialiser** — `helpers/payer_type_matcher.py:343-401`: keys inserted only when truthy, values `.strip().lower()`, output `json.dumps(key_data, sort_keys=True)`.

Examples from the docstring (`:367-371`):
```
'{"match_type":"pbm","bin":"610279","pcn":"1234"}'
'{"match_type":"medicare","bin":"610097","pcn":"9999","contract_id":"h1234"}'
'{"match_type":"cash"}'
'{"match_type":"none"}'
```
(Actual output is `sort_keys=True`, so `bin` precedes `match_type`.)

---

## 4. Algorithm 2 — Key Equality (Path B)

### 4.1 The mechanism

**EVIDENCE** — `helpers/payer_type_matcher.py:554-596`:
```python
bin_norm     = normalize_key_component(bin_value)
pcn_norm     = normalize_key_component(pcn_value)
group_norm   = normalize_key_component(group_value)
network_norm = normalize_key_component(network_id_value)

pbm_entries = find_pbm_info_by_bin(db_helper, bin_norm)
from .pbm_utils import build_pbm_key

for pbm_entry in pbm_entries:
    matching_type = pbm_entry.get('matching_type')
    if matching_type is None:
        continue
    expected_pbm_key = pbm_entry.get('pbm_key', '')
    candidate_key = build_pbm_key(bin_norm, pcn_norm, network_norm, group_norm, matching_type)
    if candidate_key and candidate_key == expected_pbm_key:
        ...
        return (pbm_entry['payer_type'], pbm_entry['pbm_name'], pbm_key, 'pbm')

return ('', '', pbm_key, 'none')
```

Note the positional argument order — `build_pbm_key(bin, pcn, network_id, group, matching_type)` per `pbm_utils.py:168-169`. The call passes `network_norm` third and `group_norm` fourth. **Correct.**

### 4.2 `matching_type` semantics

**EVIDENCE** — `helpers/pbm_utils.py:225-294`. Accepts an integer 1–8 or the equivalent string (`:227-248`); an unrecognised string sets `matching_type = None`, falling through to legacy behaviour (`:246-248`).

| Type | Key format | Fallback chain if fields missing |
|---|---|---|
| 1 BIN | `bin` | — |
| 2 BIN+PCN | `bin-pcn` | → `bin` |
| 3 BIN+GROUP | `bin-group` | → `bin` |
| 4 BIN+NETWORK ID | `bin-network` | → `bin` |
| 5 BIN+PCN+NETWORK ID | `bin-pcn-network` | → `bin-pcn` → `bin` |
| 6 BIN+PCN+GROUP | `bin-pcn-group` | → `bin-pcn` → `bin` |
| 7 BIN+GROUP+NETWORK ID | `bin-group-network` | → `bin-group` → `bin-network` → `bin` |
| 8 BIN+PCN+GROUP+NETWORK ID | `bin-pcn-group-network` | → `bin-pcn-group` → `bin-pcn-network` → `bin-pcn` → `bin` |
| *unspecified* | `bin-pcn` if PCN present, else `bin` | `helpers/pbm_utils.py:296-302` |

**Note type 7's asymmetry:** it is the only type that falls back to a *network-only* second component (`:282-283`). Types 5, 6 and 8 all collapse toward PCN.

**EVIDENCE** — `DEFAULT_MATCHING_TYPE = MATCHING_TYPE_BIN_PCN` (`helpers/matching_type_constants.py:31`) — declared, but **not applied** in Algorithm 2, which skips NULL rather than defaulting (`payer_type_matcher.py:569-571`).

### 4.3 ⚠⚠ The key-provenance gap

Matching requires `candidate_key == pbm_info.pbm_key`. Where does the stored key come from?

**EVIDENCE** — `helpers/pbm_file_loader.py:517-541` (Excel) and `:722-746` (CSV), identical logic:
```python
if 'pbm_key' in result_df.columns:
    # pbm_key is manually created in Excel - use it directly
    logger.info(f"Using manually created pbm_key from Excel for {len(result_df)} records")
else:
    # pbm_key not in Excel - compute it using canonical pbm_utils
    def compute_pbm_key_for_row(row):
        bin_val     = row.get('bin', '')
        pcn_val     = row.get('pcn', '')
        network_val = row.get('network_id', '')
        return build_pbm_key(bin_val, pcn_val, network_val)
    result_df['pbm_key'] = result_df.apply(compute_pbm_key_for_row, axis=1)
```

Two provenances:

**(a) Human-authored.** If the spreadsheet has a `pbm_key` column, its values are used **verbatim** — no validation, no normalisation, no cross-check against that row's `matching_type`.

**(b) Loader-computed.** `build_pbm_key(bin_val, pcn_val, network_val)` — **called without `matching_type`**, so it takes the default branch (`pbm_utils.py:296-302`): `bin-pcn` when PCN present, else `bin`. **Group is never passed.**

**⚠⚠ FINDING M-03.** The loader computes keys under the *default* rule while the matcher builds candidates under the row's *declared* `matching_type`. For any `pbm_info` row whose `matching_type` is not 1 or 2, the two disagree:

| `matching_type` | Loader-computed key | Matcher candidate | Equal? |
|---|---|---|---|
| 1 (BIN) | `bin-pcn` (if PCN present) | `bin` | ❌ |
| 2 (BIN+PCN) | `bin-pcn` | `bin-pcn` | ✅ |
| 3 (BIN+GROUP) | `bin-pcn` | `bin-group` | ❌ |
| 5 (BIN+PCN+NETWORK) | `bin-pcn` | `bin-pcn-network` | ❌ |
| 6 (BIN+PCN+GROUP) | `bin-pcn` | `bin-pcn-group` | ❌ |
| 8 (all four) | `bin-pcn` | `bin-pcn-group-network` | ❌ |

**INFERENCE** — For Algorithm 2 to match anything other than a plain BIN+PCN row, the `pbm_key` column must be authored by hand in the source spreadsheet with a value consistent with that row's `matching_type`. **The 004146 BIN-only rule works only if a human typed `4146` into the spreadsheet's `pbm_key` cell.** This is doc 08 Q-10 — and it is the answer to "where does the BIN 004146 special case live in current code."

---

## 5. The BIN 004146 Case — Complete Inventory

Thirty-nine files reference `004146`. Every occurrence in live (non-test, non-demo) code:

### 5.1 The rule, as stated

**CLAIM** — `helpers/pbm_utils.py:24`: *"Example: bin='004146', matching_type=1 -> '4146' (BIN only)"*
**CLAIM** — `helpers/pbm_utils.py:196`: *"build_pbm_key('004146', matching_type=1) -> '4146' (BIN only via matching_type)"*
**CLAIM** — `scripts/backfill_payer_type_matching.py:10`: *"BIN 004146 (Alabama Medicaid / Gainwell Technologies)"*

**Plain English:** BIN 004146 (Alabama Medicaid, administered by Gainwell Technologies) matches on **BIN alone** — PCN, group and network are ignored.

### 5.2 Where it is hardcoded

**EVIDENCE — `helpers/pbm_key_backfill_migration.py:174-177`:**
```python
# Special case: BIN 004146 (BIN only)
if bin_norm == '4146':
    match_type = 'pbm' if payer_type and payer_type != 'Action Needed' else 'none'
    return generate_pbm_key_string(bin_value=bin_norm, match_type=match_type)
```
The comparison is against the **normalised** form `'4146'`, not `'004146'`.

**EVIDENCE — `helpers/sqlite_db_helper.py:2537`:**
```python
normalized_bin: str = "4146",
```
Default BIN for `iter_medicaid_rate_review`. Docstring `:2548`: *"defaults to Medicaid BIN 4146"*.

**EVIDENCE — `scripts/backfill_payer_type_matching.py:143`:**
```python
if bin_value and '4146' in str(bin_value):
    stats['bin_004146'] += 1
```
**Substring containment**, not equality — this counts BIN `"41460"`, `"141462"` and any other BIN containing the digits. Statistics only; no money effect.

**EVIDENCE — `tools/preview_match_keys.py:101-102`:**
```python
# Special case: BIN 004146 (normalized '4146') - allow bin-only if allowed and pcn missing
if allow_bin_only and bin_clean == '4146' and not pcn_clean:
```
and `:238`: `if normalized_bin == '4146' and not normalized_pcn:`

**Note the extra condition.** The `tools/` version requires **PCN to be missing**. The `helpers/` migration version (§5.2 first entry) applies BIN-only **unconditionally** for 4146, even when a PCN is present.

**⚠ DIVERGENCE M-04 — the 004146 rule has two different definitions:**

| Source | Rule |
|---|---|
| `helpers/pbm_key_backfill_migration.py:175` | BIN 4146 → BIN-only key, **always** |
| `tools/preview_match_keys.py:102`, `:238` | BIN 4146 → BIN-only key **only when PCN is absent** |

A 4146 claim that carries a PCN gets a BIN-only key from the migration and a BIN+PCN key from the preview tool.

### 5.3 Where it is *not* hardcoded

**EVIDENCE** — `helpers/batch_calculator.py` — no occurrence of `4146`. Path A handles 004146 purely through `pbm_info` data: a row with BIN `004146` and blank PCN/group/network scores specificity 0 and matches on BIN alone (§3.3 rule 2). **The special case is emergent from the data, not coded.**

**CLAIM CONTRADICTED** — `helpers/pbm_utils.py:21`: *"All rules are configurable via matching_type (no hardcoded BIN exceptions)"* and `:180`: *"No hardcoded BIN exceptions; all special cases use matching_type"*. Four hardcoded BIN literals exist in `helpers/pbm_key_backfill_migration.py` alone.

---

## 6. Other BIN/PCN Exceptions Found

Per operator directive #4, this section is the result of sweeping `tools/`, `scripts/` and `helpers/`.

### 6.1 The PCN 9999 three-part exception

**EVIDENCE — `helpers/pbm_key_backfill_migration.py:178-197`:**
```python
# Special case: BINs 610279/610494/003858 with PCN 9999 (3-part)
if (bin_norm == '610279' or bin_norm == '610494' or bin_norm == '3858') and pcn_norm == '9999':
    if group_norm:
        return generate_pbm_key_string(bin_value=bin_norm, pcn_value=pcn_norm,
                                       group_value=group_norm, match_type=match_type)
    elif network_norm:
        return generate_pbm_key_string(bin_value=bin_norm, pcn_value=pcn_norm,
                                       network_id_value=network_norm, match_type=match_type)
    # If neither group nor network available, fall through to standard case
```

**EVIDENCE — `tools/preview_match_keys.py:244`:**
```python
if normalized_bin in ('610279', '610494') and normalized_pcn == '9999':
```

**⚠ DIVERGENCE M-05 — the BIN list differs:**

| Source | BINs covered |
|---|---|
| `helpers/pbm_key_backfill_migration.py:179` | `610279`, `610494`, **`3858`** (i.e. `003858`) |
| `tools/preview_match_keys.py:244` | `610279`, `610494` — **`3858` absent** |

**INFERENCE** — BIN 003858 with PCN 9999 receives a three-part key from the migration and a standard BIN+PCN key from the preview tool. Whether `tools/` is stale or `helpers/` over-reaches is doc 08 Q-11.

**Note** the group-before-network precedence: when both are present, group wins and network is discarded.

**Corroborating CLAIM** — `helpers/pbm_utils.py:198`: *"build_pbm_key('003858', '9999', 'NET123', matching_type=5) -> '3858-9999-net123'"* — matching_type 5 is BIN+PCN+NETWORK, consistent with a three-part key for 003858/9999.

### 6.2 Apostrophe-prefixed BINs (Excel text markers)

**EVIDENCE — `tools/detect_invisible_bin.py:38-46`:**
```python
("count bin LIKE '%4146%'",              "SELECT COUNT(*) FROM user_data WHERE bin LIKE '%4146%';"),
("count bin = '004146'",                 "SELECT COUNT(*) FROM user_data WHERE bin = '004146';"),
("count hex(bin) STARTS with 27 (apostrophe)",
                                          "SELECT COUNT(*) FROM user_data WHERE hex(bin) LIKE '27%';"),
```
and `:53`: `-- Rows where hex(bin) starts with 27 (ASCII apostrophe) --`

Hex `27` is `'`. Excel prefixes an apostrophe to force text formatting; the character survives into the database.

**⚠ Money-path impact.** `helpers/pbm_utils.py:104` guards the zero-strip with `if value.isdigit():`. An apostrophe defeats `isdigit()`, so `"'004146"` normalises to `"'004146"` — leading zeros intact, apostrophe intact. It will never equal `"4146"` and the claim will not match its PBM.

The apostrophe is **not** in Unicode categories `C*` or `Z*` (it is `Po`, punctuation), so the control/separator strip at `:92-95` does not remove it.

**Compensating implementations that *do* survive it:**
- `helpers/data_importer.py:513-517` — applies `digits_only` before stripping zeros ✅
- `tools/bin_normalizer.py:29` — `digits_only` then `zfill` ✅
- `helpers/payer_type_matcher.py` `normalize_bin_format` — `re.sub(r'\D','')` then `zfill(6)` ✅

**INFERENCE** — `user_data.normalized_bin` (written at import, digits-only) is clean; `pbm_utils.normalize_bin` (used for live matching in Path A) is not. Doc 08 Q-12.

### 6.3 The trailing-zero corruption

**EVIDENCE — `tools/fix_normalized_bin_and_recompute_pbm_keys.py:141-147`:**
```sql
SELECT rowid, bin, normalized_bin, pbm_key, payer_type
FROM user_data
WHERE normalized_bin IS NOT NULL
  AND replace(normalized_bin,' ','') = replace(bin,' ','') || '0'
```
and `:67-68`:
```python
if current_normalized == (digits_only(raw_bin) + '0'):
```

A historical defect wrote `normalized_bin = bin + '0'` — e.g. BIN `004146` → `0041460`. The tool exists to detect and repair it (`--apply`, `:125`).

**GAP** — The code that *produced* this corruption was not located in the current source. The repair tool is the only surviving evidence that it occurred.

**Corroborating artefacts** — `preview_keys.csv` (424,895 bytes) and `preview_keys.fixed.csv` (425,109 bytes) at the repo root: the before/after of a real repair run.

### 6.4 Invisible / non-digit characters generally

**EVIDENCE — `tools/detect_invisible_bin.py:27-30`:**
```python
def digits_only(s):
    if s is None:
        return ""
    return re.sub(r"\D", "", str(s))
```
plus `safe_hex` (`:17-25`) for byte-level inspection.

The existence of a dedicated hex-dump diagnostic is evidence that non-digit contamination in `bin` occurred in production and was not a hypothetical.

### 6.5 The `tools/` reimplementations

**EVIDENCE — `tools/backfill_pbm_key_and_check_004146.py:12-28`** defines its own `normalize_bin` and `build_pbm_key`, independent of `helpers/`. Default target `--bin 004146` (`:95`).

**EVIDENCE — `tools/preview_match_keys.py:43`, `:52`, `:77`, `:134`** — its own `digits_only`, `strip_leading_zeros`, `generate_pbm_key`, `generate_pbm_key_string`.

**GAP** — At least three independent reimplementations of key generation exist in `tools/`. None imports from `helpers/`. Any of them may reflect an older or newer rule than production.

### 6.6 The full 004146-related file roster

Twenty-eight test files, three demo files, one benchmark, plus these live/tool files:

| File | Nature |
|---|---|
| `helpers/pbm_key_backfill_migration.py` | live — hardcoded 4146 + 9999 rules |
| `helpers/payer_type_matcher.py` | live — 004146 in docstrings only |
| `helpers/pbm_utils.py` | live — 004146 in docstrings only |
| `helpers/data_importer.py` | live — `'004146' -> '4146'` in a comment |
| `helpers/sqlite_db_helper.py` | live — `normalized_bin="4146"` default |
| `scripts/backfill_payer_type_matching.py` | live script — substring counter |
| `tools/preview_match_keys.py` | diagnostic — 4146 + 9999 rules |
| `tools/detect_invisible_bin.py` | diagnostic — contamination hunt |
| `tools/backfill_pbm_key_and_check_004146.py` | diagnostic — own reimplementation |
| `tools/fix_normalized_bin_and_recompute_pbm_keys.py` | diagnostic — trailing-zero repair |
| `tools/bin_normalizer.py` | diagnostic — **inverted** `normalize_bin` |
| `tools/check_004146.py`, `check_4146.py`, `diagnose_004146.py`, `diagnose_004146_v2.py`, `inspect_bin_004146.py`, `query_004146.py`, `find_4146_variants.py`, `find_4146_variants_arg.py`, `importdata_for_004146.py`, `normalize_and_backfill_004146.py` | diagnostic — ten further one-off scripts |

**INFERENCE** — Ten single-purpose diagnostic scripts for one BIN is itself evidence: BIN 004146 was the subject of sustained, repeated production debugging.

**Note** — `debug_bin_004146.py` at the repo root is **0 bytes**.

---

## 7. Medicare Matching (supersedes PBM)

**EVIDENCE** — `helpers/batch_calculator.py:633-634`, a **fourth** normalisation style:
```python
def normalize_field(series):
    return series.astype(str).str.strip().str.lstrip('0').str.lower().replace('', '0')
```

**⚠ Note `.replace('', '0')`** — an empty field becomes the string `"0"`, not blank. A claim with no PCN and a Medicare row with no PCN both normalise to `"0"` and therefore **match each other**. Blank is a matchable value here, unlike in Algorithm 1 where blank is a wildcard.

Also `.lstrip('0')` is unconditional (no `isdigit()` guard), matching `strip_leading_zeros` and diverging from `normalize_bin` (§2.1).

**Two-stage match** — `:649-667`: BIN+PCN+contract_id, then BIN+PCN only for the unmatched, de-duplicated on `['bin_normalized','pcn_normalized']`.

**Key rewriting** — `:718-739`: an existing JSON key is parsed, `match_type` set to `'medicare'`, empty values dropped, re-serialised. Malformed JSON (`json.JSONDecodeError`, `:725-726`) causes the key to be rebuilt from scratch.

**Field map for labels** — `:703-709`:
```python
field_map = [('bin','BIN'), ('pcn','PCN'), ('group','Group'),
             ('network_id','Network ID'), ('contract_id','Contract ID')]
```

---

## 8. Execution Order and Its Consequences

**EVIDENCE** — `helpers/batch_calculator.py:165-247`:
```
Step 1  AAC enrichment
Step 2  PBM matching          → payer_type, pbm_name, email, match, pbm_key
Step 3  Medicare matching     → OVERWRITES payer_type where matched
Step 4  Cash detection        → OVERWRITES payer_type where cash
Step 5  Medicaid rate
Step 6  Financials
Step 7  normalized_bin repopulated (post-cleanup)
```

**Precedence: Cash > Medicare > PBM.**

**⚠ Consequence.** Cash detection fires when BIN, PCN, group and network are *all* blank (doc 02 R-20). A claim that matched a PBM on a **non-BIN** basis cannot exist (BIN is mandatory in Algorithm 1), so the overlap is limited to the blank-insurance-description trigger: a claim with a valid BIN, a successful PBM match, and an **empty insurance description** is reclassified as Cash at Step 4 and loses its PBM payer type.

---

## 9. Consolidated Divergence Register

| ID | Finding | Sites |
|---|---|---|
| M-01 | `strip_leading_zeros` strips zeros from alphanumerics and never lowercases; `normalize_bin`/`normalize_component` do neither | `payer_type_matcher.py:139` vs `pbm_utils.py:61`,`:113` |
| M-02 | Two functions named `normalize_bin` with **opposite** behaviour (strip vs pad) | `pbm_utils.py:61` vs `tools/bin_normalizer.py:19` |
| M-03 | pbm_info keys computed **without** `matching_type`; candidates built **with** it — only type 2 can match a loader-computed key | `pbm_file_loader.py:539`,`:743` vs `payer_type_matcher.py:575` |
| M-04 | 004146 BIN-only rule: unconditional in `helpers/`, PCN-must-be-absent in `tools/` | `pbm_key_backfill_migration.py:175` vs `preview_match_keys.py:102`,`:238` |
| M-05 | PCN 9999 exception covers 3 BINs in `helpers/`, 2 in `tools/` (003858 missing) | `pbm_key_backfill_migration.py:179` vs `preview_match_keys.py:244` |
| M-06 | Two incompatible `pbm_key` formats: hyphen string (pbm_info) vs JSON (user_data) | `pbm_utils.py:168` vs `payer_type_matcher.py:343` |
| M-07 | Apostrophe-contaminated BINs defeat `normalize_bin`'s `isdigit()` guard | `pbm_utils.py:104`; `tools/detect_invisible_bin.py:46` |
| M-08 | Medicare normalisation maps blank → `"0"`, making blank a matchable value | `batch_calculator.py:634` |
| M-09 | NULL `matching_type` rows are skipped by Algorithm 2, active in Algorithm 1 | `payer_type_matcher.py:569-571` |
| M-10 | Six independent computations of `normalized_bin` | see §2.3 |
| M-11 | `MATCHING_TYPE_*` integers and `MATCH_LABELS` bitmask are different numbering schemes over overlapping concepts | `matching_type_constants.py:20-28` vs `batch_calculator.py:416-425` |

---

*Related: doc 02 (branches R-20…R-23), doc 03 (constants §7, §8), doc 08 (questions Q-09…Q-12).*

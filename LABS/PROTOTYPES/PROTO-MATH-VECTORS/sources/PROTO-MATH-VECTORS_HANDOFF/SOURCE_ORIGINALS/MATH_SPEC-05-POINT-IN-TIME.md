# MATH_SPEC-05 — POINT-IN-TIME BEHAVIOUR

> **The standing architecture question: when the engine prices a claim, WHICH VERSION of the reference data does it use?**
> Per operator directive #5, every reference source is traced — AAC, FUL, WAC, PBM, Medicare.
> **Generated:** 2026-08-09

---

## 0. The Answer, Up Front

**The engine uses an as-of-dispense-date lookup against a mutable, unstamped, locally-cached reference store.**

Decomposed:

| Question | Answer | Confidence |
|---|---|---|
| Does it filter reference rows by dispense date? | **Yes** — for AAC, FUL and WAC | EVIDENCE |
| Does it use a stamped snapshot of reference data? | **No** — no snapshot table, no version column, no as-of-run marker | GAP |
| Is the reference store append-only history? | **Partly** — schemas support history, but two sync paths truncate the tables | EVIDENCE |
| Is PBM/Medicare matching date-filtered? | **No** — always current-state | EVIDENCE |
| Is the result reproducible across time? | **No** — see §7 | INFERENCE |

The short version for the port: **a claim priced today and the same claim re-priced next month can produce different money, and nothing in the schema records which reference vintage produced the stored figure.**

---

## 1. AAC — As-Of Effective Date

### 1.1 Path B (SQL)

**EVIDENCE** — `helpers/sqlite_db_helper.py:9734-9746`:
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

Plain English: **take the AAC row for this NDC whose effective marker is the latest date on or before the dispense date.** Ties on the effective marker are broken by the later `aac_date`.

The `COALESCE(aac_effective_date, aac_date)` pattern appears at seven further sites: `:4398`, `:4667`, `:8813-8814`, `:9604-9608`, `:9737-9742`. It is consistently applied.

### 1.2 Path A (vectorized)

**EVIDENCE** — `helpers/reference_data_manager.py:290`:
```python
df['effective_marker'] = df['aac_effective_date'].fillna(df['aac_date'])
```
**EVIDENCE** — `helpers/reference_data_manager.py:504-526`:
```python
result_df[date_column] = pd.to_datetime(result_df[date_column], errors='coerce')
result_df[date_column] = result_df[date_column].dt.normalize()
aac_for_merge['effective_marker'] = pd.to_datetime(...).dt.normalize()
...
result_df = pd.merge_asof(
    result_df,
    aac_for_merge[['ndc','effective_marker','aac_value','aac_date']].sort_values(['ndc','effective_marker']),
    left_on=date_column,
    right_on='effective_marker',
    by=ndc_column,
    direction='backward',
)
```

`merge_asof(direction='backward')` is the vectorized equivalent of `WHERE marker <= date ORDER BY marker DESC LIMIT 1`, partitioned by NDC. **Both paths implement the same as-of semantics.** ✅

**Note** — `.dt.normalize()` truncates both sides to midnight, so a same-day effective date is inclusive. The SQL path achieves the same via `DATE(...)`.

**Difference in tiebreak:** the SQL path breaks marker ties by `aac_date DESC`; `merge_asof` breaks them by the sort order supplied — `sort_values(['ndc','effective_marker'])`, which leaves same-marker rows in their prior relative order (the frame was pre-sorted `['ndc','effective_marker','aac_date']` at `:292` and `:513`, so ascending `aac_date`, and `merge_asof` takes the **last** matching row → highest `aac_date`). **INFERENCE:** the tiebreaks agree, but by different mechanisms — one explicit, one emergent from sort order.

**Docstring** — `helpers/reference_data_manager.py:467-470` (CLAIM, confirmed by EVIDENCE):
> *"This method selects the most recent AAC record whose effective date (aac_effective_date when present, otherwise aac_date) is on or before the dispense date. This ensures backdated effective dates are honored."*

### 1.3 The Wednesday-week model

AAC is published weekly on Wednesdays.

**EVIDENCE** — `helpers/date_utils.py:26-72`, `get_aac_wednesday_start`:
```python
days_since_wednesday = (script_date.weekday() - 2) % 7
if days_since_wednesday == 0:
    return script_date
else:
    return script_date - timedelta(days=days_since_wednesday)
```
Docstring: *"AAC weeks run Wednesday through Tuesday"* — a script dispensed Wed–Tue maps back to that week's Wednesday.

`get_most_recent_wednesday` (`:74-98`) is a documented alias for the same function.

**⚠ Important:** the Wednesday mapping is **not** used by the pricing lookup. Neither the SQL query (§1.1) nor `merge_asof` (§1.2) references it. Both compare against the raw dispense date. The Wednesday logic drives file selection, coverage reporting and the wait heuristic (§1.4, §1.5).

### 1.4 ⚠ The wait heuristic reads the wall clock — and then does nothing

**EVIDENCE** — `helpers/date_utils.py:99-157`, `should_wait_for_aac_data`:
```python
if today_date is None:
    today_date = datetime.now()
...
script_wednesday = get_aac_wednesday_start(script_date)
today_wednesday  = get_aac_wednesday_start(today_date)
if script_wednesday == today_wednesday:
    return True      # same AAC week — AAC file may not be published yet
return False
```

**This is the only place in the entire pricing path where `datetime.now()` influences a rate decision.** Its purpose is to avoid falling back to FUL/WAC for a claim whose AAC file has not been published yet.

**EVIDENCE — but the return value changes nothing.** `helpers/sqlite_db_helper.py:9819-9827`:
```python
if should_wait_for_aac_data(date_dispensed):
    print(f"[MEDICAID CALC] [WAITING FOR AAC] Script from current AAC week - AAC data may be pending")
    print(f"[MEDICAID CALC] [FALLBACK ENABLED] AAC missing but attempting FUL/WAC before marking Take Action")
    # Intentionally continue into fallback logic below; only mark Take Action
    # if FUL and WAC also fail to produce a rate.
else:
    print(f"[MEDICAID CALC] [AAC UNAVAILABLE] Script from past AAC week - AAC data should exist but not found")
    print(f"[MEDICAID CALC] [FALLBACK TRIGGERED] Proceeding to check FUL/WAC rates")
    # Continue to FUL/WAC fallback logic below
```

**Both branches print and fall through to identical code.** The `if/else` has no behavioural effect — it is log-only.

**INFERENCE** — The heuristic was written to suppress premature fallback and was subsequently neutralised (the comment *"Intentionally continue"* records the decision). It is now vestigial: computed, logged, discarded. See doc 08 Q-13.

**GAP** — Path A never calls `should_wait_for_aac_data` at all. `helpers/batch_calculator.py` contains no reference to it.

### 1.5 A third AAC lookup — file-based, and NOT date-filtered

**EVIDENCE** — `helpers/aac_reference_manager.py:613-667`, `lookup_aac_value`:
```python
wednesday_date = get_most_recent_wednesday(script_date)
df = self.load_latest_aac_dataframe()
...
if self._cached_file_path:
    filename = Path(self._cached_file_path).name
    file_wednesday = self.parse_wednesday_date_from_filename(filename)
    if file_wednesday != wednesday_date:
        logger.debug(f"AAC file Wednesday (...) does not match script Wednesday (...)")
...
ndc_matches = df[
    (df['ndc'].astype(str) == str(ndc)) |
    (df['ndc'].astype(str) == ndc_str) |
    (df['ndc'] == ndc_int if ndc_int is not None else False)
]
if ndc_matches.empty:
    return None
aac_value = float(ndc_matches.iloc[0]['aac_value'])
```

**⚠⚠ Three problems, all point-in-time:**

1. **It reads only the latest AAC file** — `load_latest_aac_dataframe()`, whatever is newest on disk, regardless of the claim's date.
2. **The Wednesday mismatch is logged, not enforced.** When the loaded file's Wednesday differs from the claim's Wednesday, it emits a `debug` line and proceeds to use the wrong week's data anyway.
3. **No date filter is applied to the row selection at all** — it takes `iloc[0]` of whatever NDC rows exist.

This is a **current-state** lookup wearing point-in-time clothing.

**Reachability** — `lookup_aac_value` is called from `batch_lookup_aac_values` (`:699`), `get_aac_value_for_script` (`:884`) and `pandas_aac_enrichment_workflow` (`:1019`). Those are re-exported by `helpers/aac_enrichment.py:19`. **GAP** — no call site was found in `pharmacybooks.py`, `batch_calculator.py`, `data_importer.py` or `sqlite_db_helper.py`; the only other references are in `examples/aac_reference_workflow_example.py`. **Its live reachability could not be established from the source read.** Doc 08 Q-14.

### 1.6 AAC storage semantics

**EVIDENCE — schema** — `helpers/sqlite_db_helper.py:761-767`:
```sql
CREATE TABLE IF NOT EXISTS aac_reference (
    ndc TEXT,
    aac_date TEXT,
    aac_value REAL,
    aac_effective_date TEXT,
    PRIMARY KEY (ndc, aac_date)
)
```

**The primary key is `(ndc, aac_date)` — history accumulates.** One row per NDC per publication date. This is what makes as-of lookup meaningful.

**EVIDENCE — writes are upserts** — `:4480`: `INSERT OR REPLACE INTO aac_reference (ndc, aac_date, aac_value, aac_effective_date)`. Re-importing the same week overwrites that week's values in place.

**⚠ EVIDENCE — but history can be destroyed** — `helpers/sqlite_db_helper.py:7864-7872`:
```python
def _purge_aac_reference_cache(self) -> None:
    """Drop all cached AAC rows so a force sync can fully repopulate the table."""
    try:
        with self.get_connection() as conn:
            conn.execute("DELETE FROM aac_reference")
            conn.commit()
        print("[SYNC][API] Local AAC reference cache cleared")
```

A force sync truncates the entire table. **INFERENCE** — after a purge, the as-of lookup can only see whatever the repopulation supplied. If the API export carries less history than the local table held, older claims lose their AAC row and silently re-price down the fallback ladder on the next recalculation.

---

## 2. FUL — As-Of Effective Date

### 2.1 Path B (SQL)

**EVIDENCE** — `helpers/sqlite_db_helper.py:9793-9801` (AAC-present branch) and `:9873-9878` (fallback branch), identical:
```sql
SELECT aca_ful FROM ful_reference
WHERE ndc = ? AND ful_date <= ?
ORDER BY ful_date DESC
LIMIT 1
```

**Note:** `ful_date <= ?` compares **TEXT**, not `DATE(...)`. Unlike the AAC and WAC queries, no date function wraps the comparison. This is a lexicographic string comparison — correct for zero-padded `YYYY-MM-DD` and incorrect for any other format.

**EVIDENCE — the format written** — `helpers/ful_reference_manager.py:~425`: `ful_date_str = file_date.strftime('%Y-%m-%d')` ✅ consistent.

### 2.2 Path A (vectorized) — with a NULL-admitting predicate

**EVIDENCE** — `helpers/batch_calculator.py:818-831`:
```python
merged = temp.merge(
    local_ful[['ndc_normalized','ful_date','aca_ful']],
    on='ndc_normalized', how='left'
)
merged = merged[merged['ful_date'].isna() | (merged['ful_date'] <= merged['date_dispensed_dt'])]
if not merged.empty:
    merged = (
        merged
        .sort_values(['claim_index','ful_date'], ascending=[True, False])
        .groupby('claim_index', as_index=True)
        .first()
    )
    ful_rate = pd.to_numeric(merged['aca_ful'], errors='coerce')
```

**⚠ DIVERGENCE T-01.** The predicate is `ful_date IS NULL OR ful_date <= dispense_date`. The SQL path's `ful_date <= ?` **excludes** NULL (SQL three-valued logic). Path A **includes** FUL rows with no date at all.

**INFERENCE** — A FUL row with a NULL `ful_date` is usable at any dispense date under Path A and invisible under Path B. Additionally, `sort_values(ascending=False)` places NaT last in pandas, so a dated row wins over an undated one when both qualify — the NULL row is a last resort rather than a preferred match.

**Second FUL implementation in the same file** — `helpers/batch_calculator.py:902-917` inside `_apply_ful_wac_fallback_vectorized` repeats the merge, but groups by `script` when that column exists:
```python
if 'script' in merged.columns:
    merged = merged.sort_values('ful_date', ascending=False)
    ful_rates = merged.groupby('script').first()['aca_ful'].to_dict()
    fallback_claims['ful_rate'] = fallback_claims['script'].map(ful_rates)
```
**INFERENCE** — grouping by `script` rather than row index means two rows sharing a script id would receive the same FUL rate. This block is normally skipped: the guard at `:889` (`if 'ful_rate' not in columns or all NaN`) is false because `:835` already populated `ful_rate` for every row. **Reachable only when the earlier precompute produced all-NaN.**

### 2.3 FUL storage semantics — history exists, then is destroyed

**EVIDENCE — schema** — `helpers/sqlite_db_helper.py:912-917`:
```sql
CREATE TABLE IF NOT EXISTS ful_reference (
    ndc TEXT,
    ful_date TEXT,
    aca_ful REAL,
    PRIMARY KEY (ndc, ful_date)
)
```
`(ndc, ful_date)` — history-capable, exactly like AAC.

**⚠⚠ EVIDENCE — two sync paths truncate it** — `helpers/sqlite_db_helper.py:6300` and `:6402`:
```python
conn.execute("DELETE FROM ful_reference")
```
followed by `INSERT OR REPLACE INTO ful_reference (ndc, ful_date, aca_ful)` at `:6334` and `:6405`.

**This is a full replace, not a merge.** Whatever FUL history the local database held is discarded and replaced by the contents of the current API export.

**Contrast** — `helpers/ful_reference_manager.py:525` writes with `INSERT OR REPLACE` and **no** preceding DELETE — that path accumulates.

**INFERENCE** — FUL history is append-only via the file importer and replace-all via the API sync. Whether a historical FUL row survives depends on which sync ran last. **This is the single largest threat to point-in-time reproducibility in the engine.** Doc 08 Q-15.

---

## 3. WAC — As-Of Effective Date, With a Fallback That Ignores Dates

### 3.1 Path B (SQL) — two-stage

**EVIDENCE — stage 1, date-filtered** — `helpers/sqlite_db_helper.py:9890-9904`:
```sql
SELECT effective_date AS wac_date, generic_indicator, "WAC by Unit" AS wac_by_unit
FROM wac_reference
WHERE ndc = ?
  AND effective_date IS NOT NULL
  AND effective_date != ''
  AND DATE(effective_date) <= DATE(?)
ORDER BY DATE(effective_date) DESC
LIMIT 1
```

**⚠⚠ EVIDENCE — stage 2, NO date filter** — `helpers/sqlite_db_helper.py:9907-9920`:
```sql
SELECT effective_date AS wac_date, generic_indicator, "WAC by Unit" AS wac_by_unit
FROM wac_reference
WHERE ndc = ?
ORDER BY
    CASE WHEN effective_date IS NULL OR effective_date = '' THEN 1 ELSE 0 END,
    DATE(effective_date) DESC
LIMIT 1
```

**If no WAC row is effective on or before the dispense date, the engine takes the most recent WAC row for that NDC — including rows effective AFTER the dispense date.**

Ordering: dated rows before undated ones, then most recent first. So for a claim dispensed 2024-01-15 with WAC rows effective 2024-06-01 and 2025-01-01, stage 1 returns nothing and stage 2 returns the **2025-01-01** row — a price that did not exist when the drug was dispensed.

The same two-stage pattern governs generic resolution — `_resolve_generic_indicator`, `sqlite_db_helper.py:9684-9712`. So brand/generic status can also be decided by a future row.

### 3.2 Path A (vectorized) — NULL-admitting, no future fallback

**EVIDENCE** — `helpers/batch_calculator.py:970-983`:
```python
merged_wac['wac_date'] = pd.to_datetime(merged_wac['wac_date'], errors='coerce')
merged_wac = merged_wac[
    merged_wac['wac_date'].isna() |
    (merged_wac['date_dispensed_dt'].notna() & (merged_wac['wac_date'] <= merged_wac['date_dispensed_dt']))
]
if not merged_wac.empty:
    merged_wac = (
        merged_wac
        .sort_values(['claim_index','wac_date'], ascending=[True, False])
        .groupby('claim_index', as_index=True)
        .first()
    )
```

**⚠ DIVERGENCE T-02 — three-way, on WAC date handling:**

| Situation | Path A | Path B | Path D |
|---|---|---|---|
| WAC row effective ≤ dispense | ✅ used | ✅ used | ✅ used |
| WAC row with NULL/blank date | ✅ **admitted** | ❌ excluded from stage 1; ranked last in stage 2 | ✅ admitted |
| No qualifying row, future rows exist | ❌ no WAC | ✅ **uses the future row** | ❌ no WAC |
| Dispense date itself is NULL | ❌ excluded (`date_dispensed_dt.notna()`) | n/a — caught earlier by R-02 | ❌ excluded |

Path D matches Path A — **EVIDENCE** `helpers/sqlite_db_helper.py:11155-11158`, identical predicate.

**INFERENCE** — Only Path B will price a claim from a WAC row that post-dates the fill. Whether that is a deliberate "best available data" policy or an accident is doc 08 Q-16.

### 3.3 WAC storage semantics

**EVIDENCE — schema** — `helpers/sqlite_db_helper.py:729-748`:
```sql
CREATE TABLE IF NOT EXISTS wac_reference (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    effective_date TEXT NOT NULL,
    upload_date TEXT NOT NULL,
    ndc TEXT NOT NULL,
    "Item Description" TEXT,
    pkg_size_mult REAL,
    pkg_size REAL,
    wac REAL,
    generic_indicator TEXT,
    "WAC by Unit" REAL GENERATED ALWAYS AS (
        CASE
            WHEN pkg_size IS NOT NULL AND pkg_size_mult IS NOT NULL AND pkg_size * pkg_size_mult != 0
            THEN CAST((wac / pkg_size / pkg_size_mult) * 100000 AS INTEGER) / 100000.0
            ELSE NULL
        END
    ) VIRTUAL
)
```
with a unique index on `(ndc, effective_date)` (`:752-755`).

**Two date columns:** `effective_date` (when the price applies) and `upload_date` (when the row was loaded). **All pricing queries use `effective_date`. `upload_date` is never referenced in any pricing path examined** — the closest thing to a data-vintage stamp exists but is unused for pricing. Doc 08 Q-17.

**`"WAC by Unit"` is computed in SQLite, not Python** — `wac / pkg_size / pkg_size_mult`, truncated to 5 decimals. Rounding analysis in doc 06 §4.

**EVIDENCE — no DELETE found for `wac_reference`.** Writes are `INSERT INTO` (`:1110`, `:6784`) and `INSERT OR REPLACE` (`:4507` — note that one targets a *different* column list without `effective_date`). WAC appears to be the most durable of the three.

---

## 4. PBM and Medicare — No Point-in-Time At All

### 4.1 PBM

**EVIDENCE** — `helpers/reference_data_manager.py:394-400`:
```sql
SELECT bin, pbm_name, email, pcn, state, group_field,
       network_id, payer_type, pbm_key, matching_type
FROM pbm_info
```

No date column selected. No date column exists in the projection. **EVIDENCE** — the matching loop (`helpers/batch_calculator.py:437-461`) contains no date predicate.

**Plain English: a claim is matched against the PBM table as it stands right now.** Re-importing `pbm_info.csv` with a corrected payer type retroactively reclassifies every historical claim on the next recalculation — with no record that it changed.

### 4.2 Medicare

**EVIDENCE** — `helpers/reference_data_manager.py:363-380`, `_load_medicare_list` — normalises `bin`, `pcn`, `contract_id` only. No date handling.
**EVIDENCE** — `helpers/batch_calculator.py:649-667` — merges on `['bin_normalized','pcn_normalized','contract_id_normalized']`. No date key.

Same conclusion: current-state.

**INFERENCE** — Payer classification determines which dashboard tab and which regulatory export a claim appears in (doc 02 R-23). That classification is not point-in-time, while the rate that populates it is. The two halves of a claim's record are anchored to different moments.

---

## 5. When Is Reference Data Loaded? Session Scope

**EVIDENCE** — `helpers/batch_calculator.py:100-101`:
```python
if not self.ref_manager.is_loaded():
    raise RuntimeError("Reference data must be loaded before creating BatchCalculator")
```
**EVIDENCE** — the accessors, `helpers/reference_data_manager.py:430-458`, all return the in-memory frames `self._aac_df`, `self._ful_df`, `self._wac_df`, `self._medicare_df`, `self._pbm_df`.

**EVIDENCE — session flags** — `helpers/sqlite_db_helper.py:273-275`:
```python
self.aac_synced_this_session = False
self.reference_tables_populated_this_session = False
self.inclusion_lists_downloaded_this_session = False
```

**INFERENCE** — Path A prices an entire import against a snapshot loaded **into memory at session start**. Path B queries SQLite **per record, live**. If a sync runs mid-session, the two paths can observe different reference data within the same application run. This is a snapshot — but an accidental, per-process one, not a recorded one.

**EVIDENCE — AAC file caching adds a third layer** — `helpers/aac_reference_manager.py:603-604`:
```python
self._cached_dataframe = df
self._cached_file_path = latest_path
```
with `load_latest_aac_dataframe(force_reload: bool = False)` (`:454`).

---

## 6. What Is Stored On the Claim

**EVIDENCE** — `helpers/sqlite_db_helper.py:10416-10417`:
```python
calculated_record['last_calculated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
calculated_record['calculation_input_hash'] = current_hash
```

Two provenance fields exist:

| Field | Records | Point-in-time value |
|---|---|---|
| `last_calculated` | wall-clock time of the last calculation | Tells you *when*, not *against what* |
| `calculation_input_hash` | hash of the calculation inputs | Detects change; does not identify the reference vintage |
| `medicaid_method` | which method won | Identifies the *source type*, not the *row* |

**GAP — Nothing records which reference row produced the rate.** No `aac_date`, no `ful_date`, no `wac_effective_date`, no `wac_reference.id`, no reference-version stamp is written to `user_data`. Given the rate and the claim, you cannot determine which reference row it came from without re-running the lookup against a store that may since have changed.

**EVIDENCE — the cache-invalidation contract** — `helpers/sqlite_db_helper.py:10001-10005`:
```
- Only recalculate if:
  1. force_recalculate is True (e.g., on import or NDC change), OR
  2. The input hash has changed (NDC, qty, date_dispensed, reference data), OR
  3. No previous calculation exists (last_calculated is None)
```

**CLAIM** — the hash is said to cover *"reference data"*. **GAP** — the hash construction was not located in the source read, so what "reference data" contributes to it could not be verified. If it is a coarse marker (e.g. a load timestamp) rather than the specific rows used, a reference correction to an unrelated NDC would invalidate every claim's cache. Doc 08 Q-18.

---

## 7. Reproducibility Assessment

Combining the above:

| Factor | Effect on reproducibility |
|---|---|
| AAC as-of lookup | ✅ deterministic **given a fixed store** |
| FUL as-of lookup | ✅ deterministic given a fixed store |
| WAC as-of lookup | ⚠️ Path B may use a **future** row (§3.1) |
| `DELETE FROM ful_reference` | ❌ destroys the history the as-of lookup depends on |
| `DELETE FROM aac_reference` on force sync | ❌ same |
| PBM / Medicare | ❌ always current-state |
| `should_wait_for_aac_data` | ⚪ reads `datetime.now()` but has **no effect** (§1.4) |
| Session-scoped in-memory load | ⚠️ Path A and Path B may see different data in one run |
| No vintage stamp on the claim | ❌ divergence is undetectable after the fact |

**INFERENCE — the engine is point-in-time in intent and current-state in effect.** The date predicates are correct and consistently written; the durability of the data they filter is not guaranteed. Re-pricing an old claim after a FUL replace-all sync can legitimately produce a different number, and the record will show only that `last_calculated` moved.

---

## 8. Divergence Register

| ID | Finding | Sites |
|---|---|---|
| T-01 | FUL: Path A admits NULL `ful_date` rows; Path B's `ful_date <= ?` excludes them | `batch_calculator.py:823` vs `sqlite_db_helper.py:9796` |
| T-02 | WAC: Path B falls back to rows effective **after** the dispense date; Paths A/D do not | `sqlite_db_helper.py:9907-9920` |
| T-03 | `lookup_aac_value` applies **no** date filter and logs-but-ignores Wednesday mismatch | `aac_reference_manager.py:646-665` |
| T-04 | `should_wait_for_aac_data` computed from `datetime.now()`, then discarded | `sqlite_db_helper.py:9819-9827` |
| T-05 | `DELETE FROM ful_reference` before repopulation destroys as-of history | `sqlite_db_helper.py:6300`, `:6402` |
| T-06 | `_purge_aac_reference_cache` truncates AAC history | `sqlite_db_helper.py:7868` |
| T-07 | PBM and Medicare matching are current-state only | `reference_data_manager.py:394`, `:363` |
| T-08 | `upload_date` exists on `wac_reference` but is never used in pricing | `sqlite_db_helper.py:732` |
| T-09 | No reference-vintage stamp written to `user_data` | §6 |
| T-10 | FUL uses TEXT comparison while AAC/WAC use `DATE()` | `sqlite_db_helper.py:9796` vs `:9740`, `:9899` |

---

*Related: doc 01 §2.3, §3.1 (lookup rules), doc 02 (branches), doc 06 (the `"WAC by Unit"` truncation), doc 08 (questions Q-13…Q-18).*

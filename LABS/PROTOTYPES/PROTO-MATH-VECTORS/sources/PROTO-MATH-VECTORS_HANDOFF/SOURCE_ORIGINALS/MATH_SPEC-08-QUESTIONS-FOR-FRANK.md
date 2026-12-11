# MATH_SPEC-08 — QUESTIONS FOR FRANK

> **Every branch, constant or behaviour that looks vestigial, contradictory, dead or inexplicable — phrased as a plain-English question a pharmacist can answer.**
> Nothing here is resolved by guessing. Each question states what the code does, cites where, and asks which behaviour is correct.
> Ordered by money impact, highest first.
> **Generated:** 2026-08-09

---

## How To Use This Document

Each question is self-contained: **what we found**, **where**, **why it matters in dollars**, and **the question**. You do not need to read the code. Answers to Q-01 through Q-06 are prerequisites for the web port — the port cannot be built without choosing between the alternatives.

**Tier 1 (Q-01 – Q-06)** — the port produces wrong money until these are answered.
**Tier 2 (Q-07 – Q-12)** — matters for edge cases and PBM matching.
**Tier 3 (Q-13 – Q-21)** — vestigial or unreachable code; confirm before discarding.

---

# TIER 1 — BLOCKING

## Q-01 ⚠⚠ — Does the dispensing fee change when you edit a claim?

**What the code does.** The dispensing fee added to every expected-payment calculation is **$10.64** everywhere in the application **except one place**, where it is **$11.85**. That one place is the routine that re-prices a claim after you edit any of its fields.

| Where | Fee |
|---|---|
| When claims are imported from a file | $10.64 |
| When a claim is calculated record-by-record | $10.64 |
| During the Medicaid batch repair | $10.64 |
| On every dashboard screen | $10.64 |
| **After you edit a field on a claim** | **$11.85** |

**Citations.** `pharmacybooks.py:236`, `helpers/batch_calculator.py:80`, `helpers/medicaid_rate_workflow.py:83`, `helpers/sqlite_db_helper.py:9084`, `:9180`, `:10420`, `:11247` all use 10.64. `helpers/sqlite_db_helper.py:3662` uses 11.85, reached from the edit dialog at `pharmacybooks.py:1576`.

The comment above the 11.85 line says *"FIXED_FEE constant (same as in pharmacybooks.py)"* — but `pharmacybooks.py` says 10.64. The comment is wrong.

**Dollar impact.** Worked in doc 07 §V-12: a 90-unit claim shows $36.24 owed at import and **$37.45** after any edit. The claim did not change; only the fee did. Over 1,000 edited claims that is $1,210 of unexplained movement.

**❓ QUESTION:** *What is the correct Alabama Medicaid dispensing fee — $10.64 or $11.85? Was the fee changed at some point, and if so, when did it change and should older claims keep the old fee or be re-priced with the new one?*

---

## Q-02 ⚠⚠ — Should "owed" mean underpaid or overpaid?

**What the code does.** There are two different formulas for the amount owed, and they are **opposites**.

- When claims are imported, the app calculates:
  **owed = what we were paid − what we expected**, and anything negative is set to zero.
  So an underpaid claim shows **$0.00 owed**.
- Everywhere else — record-by-record calculation, after an edit, on every dashboard screen — it calculates:
  **owed = what we expected − what we were paid.**
  So an underpaid claim shows the **real amount owed**.

**Citations.** Import path: `helpers/batch_calculator.py:1110`, `:1114`. Everywhere else: `helpers/sqlite_db_helper.py:557`, `pharmacybooks.py:6500`, `:7081`, `:7110`.

**Dollar impact.** Worked in doc 07 §V-13: a claim genuinely owed $9.14 is stored as **$0.00 owed** by the import path and **$9.14** by every other path. Which number is on disk depends on which part of the app touched the claim last.

**There is a second, related difference.** The "difference" column uses **total paid** in most places but **total paid plus check payments** on the import path — so once you record a check payment against a claim, the two disagree by exactly the payment amount.

**Sign conventions of the inputs** (as directive #1 requested — traced so this question can be precise):
- `total_paid` comes straight from the imported file. `helpers/data_importer.py:168-171` maps the source columns `total_paid`, `amount_paid`, `total_amount`, `paid_amount`. **Positive** = money received.
- `payment` is not imported. It is summed live from the `check_payments` table: `SELECT COALESCE(SUM(payment_amount), 0) FROM check_payments WHERE script = ?` (`helpers/sqlite_db_helper.py` `get_check_payment_sum`). **Positive** = additional money received later.
- The schema places **no sign constraint** on `payment_amount` (`helpers/sqlite_db_helper.py:904`, `payment_amount REAL NOT NULL` — no CHECK). Negative payments are storable.

Because both inputs are positive-for-money-received, `new_paid = total_paid + payment` (addition) is consistent, and it is what all five code sites actually do. **The docstring at `helpers/batch_calculator.py:1067` claims subtraction (`new_paid = total_paid - payment`) and is simply wrong.**

**❓ QUESTION A:** *When you look at the "Owed" column, do you expect to see money the PBM still owes you (positive when underpaid)? We believe yes — please confirm, so we can discard the import-path version.*

**❓ QUESTION B:** *Should the "Difference" column include check payments you've already collected, or should it show the original shortfall before any recovery?*

**❓ QUESTION C:** *When a PBM claws money back, do you enter that as a negative check payment amount? If so, addition is correct and we need to preserve it.*

---

## Q-03 ⚠⚠ — Do WAC-priced claims get multiplied by quantity?

**What the code does.** For claims priced from WAC (methods GWAC and BWAC), one routine — the Medicaid portal workflow — calculates the expected payment **without multiplying by the quantity dispensed**. Every other routine multiplies by quantity.

**Citations.** The exception: `helpers/medicaid_rate_workflow.py:340-347`. Everywhere else: `helpers/sqlite_db_helper.py:344`, `helpers/batch_calculator.py:1097`, `helpers/sqlite_db_helper.py:11247`, `pharmacybooks.py:6442`, `:7790`, `:7952`, `:8868`, `:13087`.

**Two docstrings in the same file contradict each other on this:**
- `helpers/sqlite_db_helper.py:3648` says *"GWAC/BWAC skip the qty multiplier"* — supports the exception
- `helpers/sqlite_db_helper.py:10014` says *"qty \* medicaid_rate + 10.64 **for all methods**"* — denies it

**Dollar impact.** This is the largest divergence in the engine. Worked in doc 07 §V-11: a 90-unit GWAC claim at $1.20/unit expects **$118.64** under every normal path and **$11.84** under the workflow — a 10× difference. Worse, it flips a $18.64 **underpayment** into an $88.16 apparent **overpayment**. The gap grows with quantity.

**❓ QUESTION:** *When a claim is priced from WAC rather than AAC, is the expected payment still (quantity × per-unit rate + dispensing fee)? Or is there a real Medicaid rule where WAC-priced claims are reimbursed at a flat per-prescription rate regardless of quantity?*

---

## Q-04 ⚠ — Which source decides whether a drug is brand or generic?

**What the code does.** Two different sources are consulted, and they can disagree:

- The **WAC reference file** has a `generic_indicator` column.
- Each **claim** has its own `drug_is_generic` flag.

When a claim has an AAC rate, the record-by-record path trusts the **WAC file** (falling back to the claim flag only if the file has no answer). The import path trusts **only the claim flag** and never looks at the WAC file.

**Citations.** WAC-first: `helpers/sqlite_db_helper.py:9679-9723`, `:9731-9733`. Claim-only: `helpers/batch_calculator.py:838-842`.

Curiously, when a claim has **no** AAC rate, both paths agree and consult the WAC file (`helpers/batch_calculator.py:985-996`). The disagreement only appears when AAC is present.

**Dollar impact.** Worked in doc 07 §V-21: a claim the WAC file calls brand and the claim record calls generic is priced at **$36.24** by one path and **$27.92** by the other — $8.32 apart on a single 90-unit fill. Brand vs generic also decides whether FUL is allowed to compete at all (see Q-05).

**❓ QUESTION:** *Which is authoritative for brand-vs-generic — the WAC reference file's indicator, or the flag on the claim from the pharmacy system? If they disagree, which should win?*

---

## Q-05 ⚠ — What should happen when the WAC file's brand/generic column is blank?

**What the code does.** A blank `generic_indicator` is handled three different ways:

- Import path and record-by-record path: fall back to the claim's own generic flag.
- **Medicaid batch repair: treats blank as BRAND** and applies the 4% brand reduction.

**Citations.** Fall-back: `helpers/batch_calculator.py:990-995`, `helpers/sqlite_db_helper.py:9954-9955`. Blank-means-brand: `helpers/sqlite_db_helper.py:11192-11194`.

Note also there is **no list of brand values**. The code checks membership in a generic list (`Y`, `YES`, `G`, `GENERIC`, `1`, `TRUE`) and treats **everything else** — including blanks, `"N"`, and any typo or unrecognised code — as brand.

**Dollar impact.** Worked in doc 07 §V-10: a generic drug with a blank indicator is priced at **$70.64** normally and **$68.24** after passing through the Medicaid batch repair — it loses 4% because it was silently reclassified as brand.

**❓ QUESTION A:** *If the WAC file has no brand/generic marker for a drug, should we assume brand, assume generic, or refuse to price it and flag it for review?*

**❓ QUESTION B:** *Besides Y / YES / G / GENERIC / 1 / TRUE, are there any other values your WAC files use to mean "generic"? Anything not on that list is currently being treated as brand and losing 4%.*

---

## Q-06 ⚠ — On an exact tie between two price sources, which one should be recorded?

**What the code does.** When FUL and WAC produce **exactly the same** per-unit rate for a claim with no AAC, the dollar amount is the same either way, but the two paths record a **different method name**: the import path records `FUL`, the record-by-record path records `GWAC` or `BWAC`.

**Citations.** `helpers/batch_calculator.py:1034` vs `helpers/sqlite_db_helper.py:9948`, `:9962`, `:9967` (the candidate list is built WAC-first, and Python's `min()` keeps the first of equal values).

**Why it is not cosmetic.** The method name is what the Medicaid portal workflow reads to decide whether to multiply by quantity (Q-03). A tie recorded as `GWAC` loses its quantity multiplier there; the same tie recorded as `FUL` does not.

**❓ QUESTION:** *When FUL and WAC give exactly the same price, which one should the record say we used? Does it matter for your ALDOI filings or your audit trail?*

---

# TIER 2 — EDGE CASES AND MATCHING

## Q-07 — Should the app handle reversals and partial fills?

**What the code does.** **Nothing.** There is no reversal handling, no partial-fill handling, no days-supply field, and no check for negative quantities anywhere in the codebase. Searches for all four concepts return zero results.

A negative quantity, if one ever arrives, flows straight through the formula. Worked in doc 07 §V-14: a −90 quantity produces an expected payment of **−$14.97** and, paired with a negative paid amount, generates a **positive $7.13 "owed"** — the app would report money owed on a reversed claim.

**❓ QUESTION A:** *Do reversed claims ever appear in the files you import? If so, how do they look — a negative quantity, a negative paid amount, a status code, or a separate row?*

**❓ QUESTION B:** *Do partial fills appear? Should a partial fill be priced on the quantity actually dispensed, or held until it completes?*

---

## Q-08 — Why does the "Difference" column point the other way on some tabs?

**What the code does.** Some dashboard tabs display "Difference" as *paid minus expected* (negative when underpaid) and others replace it with *expected minus paid* (positive when underpaid) via an internal switch.

**Citations.** The switch: `pharmacybooks.py:6500-6504`. Off at `:7404-7405`; on at `:8281-8282`, `:8351-8352`, `:8429-8430`.

**❓ QUESTION:** *Is it intentional that the Difference column reads positive-when-underpaid on some screens and negative-when-underpaid on others? Which convention do you actually use when reviewing?*

---

## Q-09 — What marks a claim as having no PBM match?

**What the code does.** Two different markers exist for "we couldn't match this claim to a PBM":
- The import path leaves the payer type **blank**.
- Other code checks for the literal text **`"Action Needed"`**, and one docstring says that is what should be set.

**Citations.** Blank: `helpers/batch_calculator.py:392`, `:503`, `:516`. `"Action Needed"` expected: `helpers/sqlite_db_helper.py:9996`, `:10454`, `helpers/pbm_key_backfill_migration.py:175`.

**❓ QUESTION:** *On the Action Needed tab, should unmatched claims show a blank payer type or the words "Action Needed"? Are you currently seeing claims that should be flagged but aren't?*

---

## Q-10 ⚠ — Are the PBM keys in your spreadsheet typed by hand?

**What the code does.** This one determines whether the BIN 004146 rule works at all.

When the PBM reference file is loaded, the app checks whether the spreadsheet has a `pbm_key` column:
- **If it does** — the values are used **exactly as typed**, with no validation and no check against that row's matching type.
- **If it doesn't** — the app computes a key using the **default** rule (BIN + PCN), regardless of what matching type the row declares.

But when a claim is matched, the app builds its comparison key using the row's **declared matching type**. The two only agree when the matching type is BIN+PCN.

**Citations.** Loader: `helpers/pbm_file_loader.py:517-541` (Excel), `:722-746` (CSV). Matcher: `helpers/payer_type_matcher.py:568-585`.

**What this means in practice.** For BIN 004146, which is supposed to match on BIN alone, the stored key must be `4146`. The loader would compute `4146-<pcn>` instead. **So the 004146 rule works only if someone typed `4146` into the `pbm_key` cell of the spreadsheet by hand.**

**❓ QUESTION A:** *Does your pbm_info spreadsheet have a `pbm_key` column that you or someone else fills in manually? If yes — that column is load-bearing, and a typo in it silently stops a PBM from matching.*

**❓ QUESTION B:** *Are there PBMs you expect to match that don't seem to? A mismatch between the typed key and the matching type would look exactly like that.*

---

## Q-11 — Does BIN 003858 with PCN 9999 get the three-part treatment?

**What the code does.** Two places implement the "PCN 9999" special rule, and they cover different BINs:

| Where | BINs covered |
|---|---|
| `helpers/pbm_key_backfill_migration.py:179` | 610279, 610494, **003858** |
| `tools/preview_match_keys.py:244` | 610279, 610494 — **003858 missing** |

There is a similar mismatch on the 004146 rule itself: the migration applies BIN-only matching **always**, while the diagnostic tool applies it **only when the PCN is empty** (`helpers/pbm_key_backfill_migration.py:175` vs `tools/preview_match_keys.py:102`, `:238`).

**❓ QUESTION A:** *Should BIN 003858 with PCN 9999 be treated the same as 610279 and 610494?*

**❓ QUESTION B:** *For BIN 004146 — should it match on BIN alone even when the claim carries a PCN, or only when the PCN is empty?*

---

## Q-12 — Are BIN values arriving with stray characters from Excel?

**What the code does.** There is a dedicated diagnostic tool whose only job is to find BIN values contaminated with invisible or non-numeric characters — specifically apostrophes, which Excel adds to force text formatting.

**Citations.** `tools/detect_invisible_bin.py:38-53` — it counts rows where the BIN's first byte is hex `27` (an apostrophe) and dumps them in hexadecimal.

**Why it matters.** The routine that normalises BINs for matching only strips leading zeros **if the value is all digits** (`helpers/pbm_utils.py:104`). An apostrophe defeats that test, so `'004146` stays as `'004146`, never matches `4146`, and the claim silently gets no PBM and lands in no dollar tab.

There is also a repair tool for a past defect that wrote BINs as `bin + "0"` — turning `004146` into `0041460` (`tools/fix_normalized_bin_and_recompute_pbm_keys.py:141-147`). The before/after files of a real repair run are still in the repo root (`preview_keys.csv`, `preview_keys.fixed.csv`).

**❓ QUESTION A:** *Was the apostrophe-in-BIN problem ever fully fixed, or do you still occasionally see claims that "disappear" from the tabs?*

**❓ QUESTION B:** *Was the trailing-zero corruption a one-time incident that has been repaired, or could there still be bad rows in the live database?*

---

# TIER 3 — VESTIGIAL, DEAD, OR UNVERIFIABLE

## Q-13 — The "wait for this week's AAC file" rule does nothing

**What the code does.** There is a rule that checks whether a claim is from the current AAC week (AAC files publish on Wednesdays, covering Wednesday through Tuesday). The intent is clearly to avoid falling back to FUL or WAC before this week's AAC file has been published.

The rule is calculated correctly. Then **both outcomes do exactly the same thing** — print a message and continue to the FUL/WAC fallback. A comment records the decision: *"Intentionally continue into fallback logic below."*

**Citations.** The rule: `helpers/date_utils.py:99-157`. Where it is ignored: `helpers/sqlite_db_helper.py:9819-9827`.

This is also the **only** place in the whole pricing path that reads today's date.

**❓ QUESTION:** *Should the app wait for this week's AAC file before pricing a recent claim from FUL or WAC, or is it correct to price it immediately and let it be re-priced later? Right now it always prices immediately.*

---

## Q-14 — There is a third AAC lookup that ignores dates entirely

**What the code does.** Besides the two correct date-aware AAC lookups, there is a third one that:
- reads only the **newest** AAC file on disk, whatever the claim's date,
- notices when that file's week doesn't match the claim's week and **logs it without acting**,
- applies **no date filter at all** to the row it picks.

**Citations.** `helpers/aac_reference_manager.py:613-667`, especially `:646-648` (mismatch logged, ignored) and `:665` (`iloc[0]` — first matching row, no date test).

**GAP** — We could not find any live call site for it. It is re-exported through `helpers/aac_enrichment.py` and used in an examples file, but nothing in the main application appears to call it.

**❓ QUESTION:** *Is there any workflow — a manual AAC lookup, a diagnostic screen, an old import route — that still uses this? If nobody uses it, we'll leave it out of the port.*

---

## Q-15 ⚠ — Reference history gets deleted on some syncs

**What the code does.** The FUL and AAC tables are designed to hold **history** — one row per drug per publication date — which is what makes "price this claim as of its fill date" possible.

But two sync routines run `DELETE FROM ful_reference` and repopulate from scratch, and a force-sync runs `DELETE FROM aac_reference`.

**Citations.** `helpers/sqlite_db_helper.py:6300`, `:6402` (FUL), `:7868` (AAC).

**Why it matters.** If the replacement data carries less history than the local database held, older claims lose their reference row. On the next recalculation they quietly re-price down the fallback ladder — or become "Take Action" — with nothing recording that the reference data changed rather than the claim.

**Related:** nothing on a claim records *which* reference row produced its rate. There is a `last_calculated` timestamp, but no AAC date, FUL date, or WAC effective date is stored alongside the price.

**❓ QUESTION A:** *If you re-run a report from six months ago today, do you expect the same dollar figures you saw then? Right now that is not guaranteed.*

**❓ QUESTION B:** *For an ALDOI filing, do you ever need to prove which version of the reference data produced a given number?*

---

## Q-16 — Can a claim be priced from a WAC row that didn't exist yet?

**What the code does.** When looking up WAC, the record-by-record path first asks for a row effective on or before the fill date. **If it finds none, it falls back to the most recent WAC row for that drug — including rows that took effect after the claim was filled.**

The import path and the batch-repair path do **not** do this; they simply find no WAC.

**Citations.** The fallback query: `helpers/sqlite_db_helper.py:9907-9920`. The same two-stage pattern also decides brand-vs-generic at `:9684-9712`.

**❓ QUESTION:** *If we have no WAC price from before a claim's fill date, should we use a later price as the best available estimate, or should the claim be marked "Take Action" instead?*

---

## Q-17 — There is an unused "when did we load this" date

**What the code does.** The WAC reference table stores two dates: `effective_date` (when the price applies) and `upload_date` (when we loaded the row). **Every pricing query uses `effective_date`. `upload_date` is never read by any pricing code.**

**Citations.** Schema `helpers/sqlite_db_helper.py:731-732`.

**❓ QUESTION:** *Was `upload_date` meant to support "show me what we knew as of a certain date"? It's populated but unused.*

---

## Q-18 — What counts as a reason to recalculate?

**What the code does.** A claim is only re-priced if it's forced, if no previous calculation exists, or if a stored input hash has changed. The documentation says that hash covers *"NDC, qty, date_dispensed, reference data"*.

**GAP** — We could not locate how the hash is built, so we cannot verify what "reference data" contributes.

**❓ QUESTION:** *When you update the AAC or FUL file, do you expect every affected claim to re-price automatically, or only the ones you explicitly repair? If a reference correction to one drug is invalidating every claim's cache, that would explain slow reference updates.*

---

## Q-19 — A method name we can't explain: "Legacy"

**What the code does.** If the pricing engine finds no rate from AAC, FUL or WAC, but the claim already has some rate stored on it, the app keeps that old rate and labels the method **`"Legacy"`**.

**Citations.** `helpers/sqlite_db_helper.py:10396-10398`.

There is also a **`"Manual Override"`** method for rates you've edited by hand (`:10386`). Neither name appears in the documented list of valid methods (`:9666`), and **neither is produced by the import path** — meaning a re-import can silently overwrite a rate you manually corrected.

**❓ QUESTION A:** *Do you recognise "Legacy" on any claims? Where would a rate have come from originally if the engine can't reproduce it?*

**❓ QUESTION B:** *When you manually correct a Medicaid rate and then re-import the file, should your correction survive? Currently it does not.*

---

## Q-20 — A spreadsheet column named "payment" becomes total paid

**What the code does.** One of the column-matching routines lists `"payment"` as a synonym for **`total_paid`**:

```python
'total_paid': ['total paid', 'total_paid', 'paid amount', 'amount paid', 'payment'],
```

**Citation.** `pharmacybooks.py:483`.

So a source file with a column literally headed "Payment" has that column loaded as the **originally paid amount**, not as a check payment. The app's own `payment` field is populated separately from the check-payments table, never from the import.

The routine also uses fuzzy matching (`difflib.get_close_matches`, 70% similarity threshold, `pharmacybooks.py:503-511`) for unmatched columns, so near-miss headers can bind to unexpected fields.

**❓ QUESTION:** *Do any of your import files have a column called "Payment"? If so, is it the amount originally paid by the PBM, or a separate remittance? The app currently assumes the former.*

---

## Q-21 — Portal scraping is disabled but its code is still present

**What the code does.** Large blocks of commented-out code would have scraped the Alabama Medicaid portal for a rate when AAC was missing or when a difference was non-zero. A method name `"Portal"` exists only inside those comments. The header explains scraping was disabled to force everything through the workflow class.

**Citations.** `helpers/sqlite_db_helper.py:9755-9783`, `:9832-9859`; the explanation at `:9641-9643`.

**❓ QUESTION:** *Is portal scraping permanently retired, or is it expected to come back? Should the web port plan for it?*

---

# APPENDIX A — Documentation That Contradicts the Code

Comments and docstrings that state something the code does not do. Listed so they aren't trusted during the port.

| # | Location | Says | Code actually does |
|---|---|---|---|
| 1 | `sqlite_db_helper.py:3661` | *"FIXED_FEE constant (same as in pharmacybooks.py)"* | 11.85 vs 10.64 |
| 2 | `batch_calculator.py:1067` | `new_paid = total_paid - payment` | addition (5 sites) |
| 3 | `batch_calculator.py:1068` | `difference = expected_paid - new_paid` | `new_paid - expected_paid` |
| 4 | `batch_calculator.py:1069` | `new_owed = difference (if positive)` | describes the other paths' convention |
| 5 | `sqlite_db_helper.py:3648` | *"GWAC/BWAC skip the qty multiplier"* | that function always multiplies |
| 6 | `sqlite_db_helper.py:10014` | *"qty × rate + 10.64 for all methods"* | contradicts #5; the workflow does skip |
| 7 | `pbm_utils.py:21`, `:180` | *"No hardcoded BIN exceptions"* | four hardcoded BINs in `pbm_key_backfill_migration.py` |
| 8 | `sqlite_db_helper.py:9997` | *"NO Medicare list matching"* | the import path performs Medicare matching |
| 9 | `sqlite_db_helper.py:9996` | *"set payer_type to 'Action Needed'"* | the import path sets blank |
| 10 | `batch_calculator.py:10` | *"NO .iterrows() loops"* | `.iterrows()` at `:439` |
| 11 | `sqlite_db_helper.py:9666` | methods are AAC/FUL/GWAC/BWAC/Take Action | `Manual Override`, `Legacy` and `''` also occur |

---

# APPENDIX B — Code That Cannot Execute

| # | Location | Nature |
|---|---|---|
| 1 | `batch_calculator.py:154-157` | `if 'ndc' in df.columns and 'ndc' not in df.columns` — tests the same column name on both sides; always False. The `elif` at `:157` tests `'ndc' not in` twice. Appears to be a botched find-and-replace; the rename it guards can never run. |
| 2 | `sqlite_db_helper.py:9819-9827` | Both branches of the AAC-wait `if/else` do the same thing (Q-13) |
| 3 | `sqlite_db_helper.py:567` | `fixed_fee: float = 11.85` default — no caller omits the argument, so it never applies. A future caller that omits it silently switches to 11.85. |
| 4 | `sqlite_db_helper.py:9755-9783`, `:9832-9859` | Commented-out portal scraping (Q-21) |
| 5 | `sqlite_db_helper.py:10590` | Commented-out `recalculate_all_user_data_for_reference_change` |
| 6 | `batch_calculator.py:889-925` | FUL fallback block; its guard is false because `:835` already populated the column. Reachable only if the earlier precompute returned all-NaN — and it groups by `script` rather than row, so two rows sharing a script id would get the same rate. |
| 7 | `debug_bin_004146.py` (repo root) | 0 bytes |

---

# APPENDIX C — What We Could Not Determine

Recorded as GAPs rather than guesses, per doctrine.

| # | Unknown |
|---|---|
| 1 | Whether `helpers/aac_reference_manager.lookup_aac_value` is reachable in production (Q-14) |
| 2 | How `calculation_input_hash` is constructed, hence what invalidates the cache (Q-18) |
| 3 | Which code originally wrote the `bin + "0"` corruption — only the repair tool survives (Q-12) |
| 4 | Whether `tools/` scripts reflect older or newer rules than `helpers/` (Q-11) |
| 5 | Whether reversals reach the importer at all, and in what shape (Q-07) |
| 6 | Why `DEFAULT_AAC`, `DEFAULT_WAC` and `DEFAULT_PBM` constants exist but no `DEFAULT_FUL` |
| 7 | Whether the `pbm_key` column in the source spreadsheet is in fact hand-authored (Q-10) — the single most load-bearing unknown for PBM matching |

---

# APPENDIX D — Answer Priority

If time is short, these five answers unblock the most work:

1. **Q-01** — which dispensing fee
2. **Q-02** — which direction "owed" points
3. **Q-03** — whether WAC claims multiply by quantity
4. **Q-04** — which source decides brand vs generic
5. **Q-10** — whether the spreadsheet's `pbm_key` column is typed by hand

Everything else can be resolved during the build. These five cannot.

---

*Related: doc 01 (methods), doc 02 (branches), doc 03 (constants), doc 04 (PBM matching), doc 05 (point-in-time), doc 06 (precision), doc 07 (worked examples with dollar figures for every question above).*

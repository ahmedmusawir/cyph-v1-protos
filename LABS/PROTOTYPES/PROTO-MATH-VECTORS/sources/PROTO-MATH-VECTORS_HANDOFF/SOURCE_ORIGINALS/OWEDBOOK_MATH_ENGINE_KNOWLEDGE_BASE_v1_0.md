# OWEDBOOK MATH ENGINE — KNOWLEDGE BASE (v1.0)
## Cyber Pharma v1 · Everything the Advisory Lab learned about Frank's reimbursement math · 2026-10-26

**Purpose:** a complete, self-contained record of the reimbursement math for OwedBook, so that any architect, human or AI, can become the expert on this subject from this one document. This is a backup of findings, not a handoff. Read it top to bottom once; after that, Section 15 (open ledger) and Section 7 (formula of record) are the two you return to.

**How to use this as a failover expert:** load this document plus the eight MATH_SPEC extraction documents and the 8-Phase Plan v2.0. Everything in here is traceable to either Frank's written words (quoted verbatim in Section 17), the code extraction (cited by document and section), or a dated decision by Coach or the Director. Where this document says "ruled," it is settled. Where it says "open," it is not.

**Audience note:** the Director (Tony Stark / Moose) works audio-first. Explanations come before any table. Every term is defined once in Section 3 and again in one breath wherever it first matters.

---

## 1. WHAT OWEDBOOK IS, IN ONE PAGE

Frank Tant owns roughly forty pharmacies in Alabama. When a pharmacy fills a prescription, an insurance middleman called a PBM pays the pharmacy. The pharmacy's own software records what was paid. Nobody checks whether the amount was right.

Frank built a desktop app, PharmacyBooks, that does the check. For every prescription it works out what the pharmacy *should* have been paid, compares it to what the PBM *actually* paid, and shows the gap. The gap is money the pharmacy can go and collect. That gap is "Owed." The screen that lists it is OwedBook.

Cyberize Group and Frank are forming a joint venture to rebuild PharmacyBooks as a multi-tenant web app (Next.js + Supabase) and sell subscriptions to other pharmacies. The math engine is the heart of the product, and this document is the record of what that engine must do.

**The single most important sentence in this document, from Frank, 24 Oct 2026:** the Alabama Medicaid reimbursement formula is "the actual law for AL Medicaid reimbursement that we are matching all commercial claims against." The Medicaid formula is not just for Medicaid claims. It is the yardstick for every claim, commercial included. A Blue Cross claim is priced at what Medicaid would have paid, and the shortfall is what OwedBook calls "Commercial Underpaid." One engine, one formula, every claim. The payer decides which tab a row lands on (Commercial Dollars vs Federal Dollars), never how the math runs.

---

## 2. THE CAST

| Who | Role | What matters about them |
|---|---|---|
| **Frank Tant** | Client, pharmacy owner, author of the desktop app, JV partner | Final authority on business rules. Slow to answer email (4–6 weeks typical). Answers best in Slack threads. When he goes quiet on an ask, the ask is often the problem. Carries the drug-database vendor cost personally. |
| **Heather** | Frank's operations person | Runs the PBM Corrections Inbox today (researches unmatched claims, builds PBM keys by hand). Builds Pioneer SFTP files by hand. **Primary reviewer for Phase 5 validation** (ruled 24 Oct). |
| **Coach (Mical Johnson)** | Cyberize side, Moose's manager, relationship owner with Frank | Locked the Owed ruling (20 Sep). Wrote the partner-call readout (21 Sep). Chases Frank. |
| **The Director (Tony Stark / Moose / Ahmed Musawir)** | Runs the build. Author of all Slack drops. | Owes one item: the Phase 4 open date. |
| **JARVIS / Fable / Astra** | Architect AIs | Fable ran this advisory lab. Astra is the designated failover. |
| **Claudy** | Engineer AI | Ran the MATH_SPEC extraction and the Phase 3 BIM builds. |
| **Greg** | Medi-Span sales rep | Contract contact if Medi-Span is chosen. |
| **Randy DeLaCruz** | Liberty Software API contact | Offered a dev API / test instance; declined as unnecessary. |

Labs: this **Advisory Lab** (math rulings, no code). The **Phase 3 build lab** (BIM modules, schema/RLS/audit/seed). The **RRM** (Review Rework Module, frontend fixes). **PROTO07-LIBERTY** (Liberty API smoke test, folder numbered 07 by another JARVIS; the plan calls it Proto 04; reconcile before running).

---

## 3. GLOSSARY — EVERY TERM, ONE BREATH EACH

- **PMS (Pharmacy Management System):** the software a pharmacy runs on. Liberty, Pioneer, DRX, Rx30 are four of them. The raw claim data comes from here.
- **Claim / script / prescription fill:** one row. One drug, one quantity, one fill date, one payment.
- **PBM (Pharmacy Benefit Manager):** the insurance middleman that pays the pharmacy. Express Scripts, Caremark, OptumRx, etc. "Federal" is the label for Medicaid itself.
- **BIN, PCN, Group:** three identifiers on every claim that together say which PBM plan it belongs to. BIN is a six-digit routing number. PCN is a processor control number. Group is the plan group.
- **pbm_key:** the desktop's squashed version of BIN-PCN-Group used to look up the PBM. Was hand-typed in a spreadsheet; will be computed.
- **NDC:** National Drug Code, the eleven-digit identifier of a specific drug package.
- **AAC (Average Acquisition Cost):** Alabama's published per-unit price for each drug, maintained by Myers & Stauffer. The preferred price.
- **WAC (Wholesale Acquisition Cost):** the manufacturer's list price. The fallback when no AAC exists. Brand: WAC minus 4%. Generic: WAC flat.
- **GWAC / BWAC:** the desktop's method labels for "generic priced from WAC" and "brand priced from WAC."
- **FUL (Federal Upper Limit):** a federal ceiling price, published by CMS, that exists only for multi-source generics.
- **U&C (Usual and Customary):** the cash price the pharmacy charges anyone off the street. Medicaid never pays more than this.
- **NADAC / AWP:** other price benchmarks that appear in PMS exports. Not used by the formula. Ignore.
- **Dispensing fee:** the flat professional fee added per claim. Alabama: $10.64.
- **Expected:** what the pharmacy should have been paid. Drug cost plus fee.
- **Paid:** what the PBM actually sent.
- **Owed:** Expected minus Paid. Positive = PBM still owes the pharmacy.
- **Method:** which price list produced Expected. Vocabulary: AAC, FUL, GWAC, BWAC, Take Action, Manual Override (Legacy exists in the desktop; do not port).
- **Take Action:** the status for a claim the engine could not price (no AAC, no FUL, no WAC). Human review.
- **Point-in-time:** the rule that a claim is priced with the prices and fee that applied on its fill date, forever, regardless of when it's recalculated.
- **Vintage stamp:** a column on each claim recording which version of the reference data priced it. The desktop lacks this; we add it.
- **Parity:** the Phase 5 acceptance gate. Originally "match the desktop"; now "match Frank's ruled behavior, validated by Heather."
- **Golden dataset:** the test set used for parity. Part 1 is raw PMS claims (in hand). Part 2 was going to be the desktop's computed answers (withdrawn; replaced by human validation).
- **PHI:** Protected Health Information. Patient-identifying data. Every PMS file is PHI. Handle accordingly.
- **Medi-Span / Elsevier:** two commercial drug-database vendors Frank is choosing between for production reference data (AAC, FUL, WAC per billable unit, brand/generic flag).

---

## 4. SOURCE LINEAGE — WHERE THIS KNOWLEDGE CAME FROM

1. **FRANK_DESKTOP-00..10 and FRANK_API-00..10** — brain-drain extractions of Frank's two repos (desktop app and API layer). Schema authority is FRANK_API `models.py`.
2. **TRIANGULATION_DOC.md** — cross-check of desktop, API, and the legacy demo. §7.1 pricing order (incomplete, left out FUL; corrected in this document). §7.2 pbm_key derivation.
3. **LEGACY_DEMO_FORMAT_MAP_v1_0.md** — the WAC-derive formula as Verified Ground: brand `aac = (wac × 0.96) / (pkg_size × pkg_size_mult)`, generic `aac = wac / (pkg_size × pkg_size_mult)`.
4. **MATH_SPEC-01 through 08** (~29,000 words, Claudy, Aug 2026) — the deep extraction of the desktop's calculation engine. 01 pricing methods, 02 branches, 03 constants, 04 PBM matching, 05 point-in-time, 06 rounding, 07 twenty-one test vectors, 08 questions for Frank.
5. **MATH_SPEC_FINDINGS_REPORT_v1_0.md** (JARVIS gate review, 9 Aug 2026) — PASSED. Declared the six-calculator discovery and redefined parity.
6. **MATH_EXTRACTION_SURVEY_FINDINGS_10AUG2026.txt** — the five discoveries in plain English, as sent to Frank.
7. **CYBER_PHARMA_8_PHASE_PLAN_v2_0.md** — the routing map. Phase 5 is the math.
8. **Frank's answers** — the 13 Aug email reply (received 14 Sep), the 3 Sep Medi-Span email, Slack replies 14–15 Sep, Coach's 21 Sep readout, Slack replies 19 Oct (three threads), and the 24 Oct email. All quoted in Section 17.

---

## 5. THE SIX DIVERGENCES — WHAT THE DESKTOP GETS WRONG

The core finding of the extraction: Frank's desktop is not one calculator. It is six parallel implementations (Paths A–F) triggered by different user actions (import, edit, Medicaid workflow, batch repair, dashboard render, per-record recalc), and they disagree about money.

| # | Finding | Magnitude | Status after rulings |
|---|---|---|---|
| **F-1** | Dispensing fee is $10.64 on five paths, **$11.85 on the edit-recalc path**. Nine fee sites in code. Editing a claim silently reprices it $1.21 higher. | $1.21/claim per edit | **Dead.** Frank: "completely made up. An agent made that up." |
| **F-2** | **Owed is sign-inverted on the import path.** Import stores `max(paid − expected, 0)`. A genuinely underpaid claim imports as $0.00 owed and vanishes from the money tabs. | Entire owed amount | **Dead.** Coach-locked: expected − paid, no clamp. |
| **F-3** | **Medicaid workflow (Path E) drops the quantity multiplier for WAC-priced claims.** 90-unit GWAC claim: $118.64 everywhere else, $11.84 there. Flips an underpayment into an apparent overpayment. | ~10×, grows with qty | **Dead.** Frank: "QTY × Rate + FEE" for everything. |
| **F-4** | **Brand/generic source differs.** Per-record path trusts the WAC file's indicator; import path trusts the claim flag. $8.32 apart on one claim. | $8.32 on V-21 | **Dissolved.** Frank: no disagreement once a real reference vendor is in place; mismatches were stopgap-data artifacts. |
| **F-5** | **Blank WAC generic indicator treated as brand** by batch-repair (4% haircut applied). | 4% of benchmark | **Dead.** Blank ≠ brand. |
| **F-6** | **PBM matching is two incompatible algorithms.** Import: field-by-field. Per-record: key-string equality requiring `matching_type`. BIN 004146 rule only worked if someone hand-typed `4146` into the spreadsheet. | Tab membership | **Dead.** Key becomes computed; one matcher. |

Secondary hazards (all from MATH_SPEC doc 06), still binding on the port:
- Money runs on IEEE-754 floats. 33 rounding/truncation ops. The port reproduces float behavior for fidelity; correctness debates go to Frank.
- **Rate is rounded to 5 decimal places BEFORE quantity multiplication.** A naive port carrying full precision drifts by a cent. This is the number one silent parity killer.
- Fee is added before any floor, consistently.
- Reversals, partial fills, negative quantities: no handling anywhere. A −90 qty produces positive owed. (Observed: zero negative quantities in ~65,000 real claims across four PMS exports.)
- Six independent `normalize_bin` implementations, two with opposite behavior. Excel apostrophe contamination (`'004146`) silently unmatches.
- A source column headed "Payment" loads as total_paid, not as a check payment.

The Verified Ground pricing order in TRIANGULATION §7.1 ("AAC → WAC-derive → Other") was **incomplete**: it omitted FUL. MATH_SPEC doc 01 §6 had the full ladder and is the authority.

---

## 6. THE FIVE RULINGS — QUESTION, ANSWER, VERDICT, CONSEQUENCE

### Ruling 1 — Dispensing fee
**Question of record:** $10.64 or $11.85? When the fee changes, do old claims keep the old fee?
**Frank (13 Aug, received 14 Sep):** "$10.64 is the correct amount for both. Older claims should keep the original fee. I do expect this to change but probably 1-2 years away."
**Frank (21 Sep via Coach):** "I don't even know where that $11 thing came from. It's completely made up. An agent made that up, I guess."
**Payer confirmation (2 Oct):** Rx30 export splits fee paid from ingredient cost paid. On 1,129 of 1,130 Alabama Medicaid claims, FEE PAID = $10.64.
**Verdict:** LOCKED.
**Ruling of record:** fee = $10.64, single value, every path. The $11.85 site is dead code, never ported. Fee is point-in-time: the value that applied on the fill date stays on the claim forever. The fee table is effective-dated from birth (one row today) because Frank expects a future change.
**Consequences:** `system_config` row per state (Alabama, 10.64, brand multiplier 0.96, effective-from date). Each claim row stamps the fee value that priced it (covered by the vintage stamp). No historical fee change exists, so nothing to backfill.

### Ruling 2 — Owed direction
**Question of record:** positive Owed means the PBM underpaid and still owes the pharmacy?
**Frank:** "This can go either way. I'd use best practices."
**Coach (20 Sep, locked):** "Owed = the PBM underpaid and still owes the pharmacy. A positive Owed amount means money still coming to the pharmacy. Expected minus actual paid, in that direction, on every calculation path including import. A legitimate shortfall does not get flipped negative and clamped to $0."
**Coach (21 Sep):** "Yes, I'm good with how you want to handle the negatives. I think there should be a way to filter these transactions so that the pharmacy owner can view them separately."
**Verdict:** LOCKED.
**Ruling of record:** `owed = expected − paid`. Signed. No floor at zero. Positive = underpaid, pursue. Negative = overpaid, stored as-is (audit/clawback information). Zero = settled.
**Consequences:** owed column is NUMERIC, allows negatives, no non-negative constraint. Phase 5c UI: an overpayments filter/view for the pharmacy owner (the four OwedBook tabs were designed around underpayment only). Parity note: golden rows where the desktop shows $0 owed but recomputation shows positive are expected differences attributable to the import clamp.

### Ruling 3 — Quantity multiplier and the statute
**Question of record:** when a claim is priced from WAC, is expected still qty × rate + fee, or is there a flat per-prescription rule?
**Frank:** "Ideally, we break everything down by units billed. We then use same math for all of it. QTY (billed units) x Rate + FEE." He then pasted Alabama Administrative Code Rule 560-X-16-.06 (see Section 7).
**Frank (24 Oct):** "lowest of AAC, FUL or U&C. If no AAC exists, AAC is substituted for WAC. Brands: WAC − 4%, Generics WAC. All then add $10.64."
**Verdict:** RESOLVES. Statute: CONFIRMS the ladder; U&C clause is NEW SCOPE.
**Ruling of record:** `expected = qty × rate + fee` for every method, no exceptions. Path E's skip is dead. Divergence D-03 (FUL/WAC tie label) demoted from money-changing to cosmetic because the label no longer controls multiplication.
**Open:** whether the fee is added on the U&C leg (statute says U&C stands alone "regardless of program fees"; Frank's summary says add $10.64 to all three). One-line question sent 26 Oct. Default in spec until answered: statute reading, no fee on U&C. U&C exists only in Rx30 exports; for other PMS the lowest-of is AAC/FUL only.

### Ruling 4 — Brand vs generic authority
**Question of record:** when the claim's flag and the WAC reference disagree, which wins?
**Frank (13 Aug):** did not answer; pivoted to subscribing to Medi-Span.
**Frank (21 Sep via Coach):** "There shouldn't be a disagreement on that. It is set. That's like a fact." Mismatches were an artifact of the beta running on stopgap reference data.
**Frank (19 Oct):** "Brand vs. Generic will come from MediSpan/Elsevier (other company)."
**Verdict:** RESOLVES.
**Ruling of record:** the reference vendor's classification is the authority. The claim's own flag is informational, fallback only when the reference is blank. Blank + blank → Take Action, never a silent 4% haircut. F-4 resolves in favor of Path B; F-5's brand default is dead.
**Edge case (Phase 4, blocked on vendor feed):** branded generics. Frank's example: Synthroid is the brand, levothyroxine is the drug, Levoxyl is a branded generic sitting between them. The vendor may tag Levoxyl as brand. Frank needs to see how the vendor labels these before ruling.

### Ruling 5 — PBM key
**Question of record:** is the pbm_key column in the PBM spreadsheet hand-typed?
**Frank:** "Heather receives a google sheet 'inbox' for all line items that don't match. She then researches these and determines payor type (commercial vs. federal), creates the key and the desktop downloads new key on next launch." To automating: "I agree."
**Frank (19 Oct):** shared two Google Sheets: **PBM Info Sheet** ("the source of truth we have built to determine which PBM each claim belongs to") and **PBM Corrections Inbox** ("the desktop app auto uploads any matches it can't make").
**Verdict:** RESOLVES. NEW SCOPE: a human workflow exists.
**Ruling of record:** pbm_key is a derived value, never accepted as input. Derivation: `{bin}-{pcn}-{group}` lowercase, leading zeros stripped, **except BIN 004146 → '4146', matched on BIN only**. One matcher replaces the desktop's two. `matching_type` (commercial vs federal) becomes required with a constrained vocabulary.
**Heather's job splits in two:** the mechanical part (key construction) is automated; the judgment part (identifying a never-seen PBM and classifying it) is a permanent feature: an unmatched-PBM review queue replacing the Google Sheet inbox, Heather as first user.
**Flag, not ruled:** is the PBM table global across tenants or per-tenant? Global means Heather's queue becomes a platform operations job that scales with customers. Per-tenant means every pharmacy needs its own Heather. Phase 3 schema + business model decision.

---

## 7. THE FORMULA OF RECORD

### 7.1 The statute (Alabama Administrative Code 560-X-16-.06, as pasted by Frank)
Reimbursement for pharmacies "Shall not exceed the lowest of:
a. Effective January 1, 2021, The Alabama Average Acquisition Cost (AAC) of the drug; when no AAC is available, the Wholesale Acquisition Cost (WAC) −4% for brand drugs and WAC + 0% for generic drugs, plus a professional dispensing fee of $10.64,
b. The Federal Upper Limit (FUL), plus a professional dispensing fee of $10.64, or
c. The provider's Usual and Customary (U&C) charge to the general public regardless of program fees."

Link: https://admincode.legislature.state.al.us/administrative-code/560-X-16-.06 (section 1(b)).

### 7.2 The per-unit rate ladder (MATH_SPEC doc 01 §6, confirmed by statute and Frank)
Explained in words first. Find the per-unit rate for the drug as of the fill date:

1. If a manual override exists and is greater than zero, use it (Path B only; port as explicit Manual Override status, never silent).
2. If AAC exists and the drug is brand → AAC.
3. If AAC exists and the drug is generic and FUL exists and FUL ≤ AAC → FUL.
4. If AAC exists and the drug is generic otherwise → AAC.
5. If no AAC and the drug is generic and both FUL and WAC-derived exist → the lower of the two (tie → FUL).
6. If no AAC and the drug is brand and WAC exists → WAC-derived brand rate (×0.96).
7. If no AAC and only FUL exists (generic) → FUL.
8. Nothing found → Take Action, rate 0, expected null, human review.

FUL is never applied to brand drugs (in practice the FUL list only contains multi-source generics, so this is consistent with the statute).

WAC-derive per unit (legacy `alt_rates` table columns `ndc, wac, pkg_size, pkg_size_mult, generic_indicator`):
brand: `(wac × 0.96) / (pkg_size × pkg_size_mult)`; generic: `wac / (pkg_size × pkg_size_mult)`. If the production vendor supplies per-billable-unit WAC, the package-size division disappears.

### 7.3 Expected and Owed
`rate` = ladder result, **rounded to 5 decimal places**.
`expected = round_to_cents(qty × rate + fee)` with fee = 10.64 (per-state config, point-in-time).
`owed = expected − paid` (signed, no clamp).
U&C leg: if the PMS supplies U&C, `expected = min(expected, u_and_c)`; fee-on-U&C pending Frank (default: no fee).

### 7.4 Worked example from Frank's demo screen
Script 751291-02, qty 90, method AAC, Medicaid Rate displayed 0.03, Expected 13.32, Original Paid 3.99, Owed 9.33.
Check: the displayed 0.03 is rounded; the stored 5dp rate is ~0.02978. 90 × 0.02978 = 2.68. 2.68 + 10.64 = 13.32. 13.32 − 3.99 = 9.33. ✓
Second row: script 754399-09, qty 30, rate 4.52, Expected 146.19, Paid 207.80, Owed −61.61. An overpayment, shown negative on the Commercial tab. Consistent with Ruling 2.

### 7.5 Precision laws (MATH_SPEC doc 06 §9, adopted verbatim)
- Reproduce binary64 float behavior; do not "fix" to Decimal for parity. Storage is NUMERIC; the calculation layer honors float fidelity.
- Round rate to 5dp before multiplying by quantity.
- Add fee before any floor/rounding to cents.
- No epsilon guards.
- Banker's rounding in Python paths; SQL path truncates WAC per-unit at 5dp (a known inconsistency; port the Python behavior and document the SQL variant as an expected difference).

### 7.6 Scope
Every claim, every payer, gets this benchmark. "Commercial Underpaid" = sum of positive owed on commercial-PBM claims. "Federal Dollars" = the same math on Medicaid claims. Cash claims (blank BIN, insurance "Cash") have no PBM and no owed; they are excluded from the money tabs but still priced (the Rx30 data shows U&C on cash rows, useful later).

---

## 8. PBM MATCHING SPECIFICATION

- Inputs: BIN, PCN, Group from the claim. Normalize once: trim, strip Excel apostrophes, lowercase, strip leading zeros. One normalizer function, one caller path (cures the desktop's six-way scatter).
- Key: `{bin}-{pcn}-{group}`. Special case: BIN `004146` → key `'4146'`, matched on BIN alone.
- Lookup against the PBM table (seeded from a dated snapshot of Heather's PBM Info Sheet). `matching_type NOT NULL` (commercial | federal) once the sheet's payor-type vocabulary is confirmed.
- No match → claim goes to the unmatched-PBM queue (Heather). Claim is still priced; it just doesn't land on a dollar tab until matched.
- Blanks are real: in Liberty exports ~500 blank BINs/month (cash), ~850 blank PCNs, ~1,000 blank groups. Matching must tolerate blank PCN/group; blank BIN with insurance "Cash" is a cash claim.
- Cash detection must not override a valid PBM match (desktop bug V-19).
- Other special-cased BINs: none found in code; confirm by reading the PBM Info Sheet (open item R7).

---

## 9. POINT-IN-TIME AND REFERENCE PROVENANCE

The desktop *intends* point-in-time (all AAC/FUL/WAC lookups filter `effective_date <= fill_date`) but *destroys* history (FUL and AAC syncs run DELETE + reload) and records nothing about which reference row priced a claim. Reproducibility is an illusion.

Ruled design, superseding the desktop:
- Reference tables are **append-only, effective-dated, versioned**. Truncate-and-reload is banned (plan doctrine).
- Each claim row carries a **vintage stamp**: which reference dataset version (and fee value) priced it at enrichment time.
- Re-pricing is explicit and auditable, never a side effect of a reference refresh.
- Frank's view (19 Oct): "The date we run the report shouldn't be of any concern as everything is based on the date the prescription is processed originally." True in intent; the vintage stamp is what makes it true in effect.

---

## 10. REFERENCE DATA — SOURCES AND VENDOR

### 10.1 Public sources (named by Frank, 19 Oct)
- **AAC:** Myers & Stauffer, https://myersandstauffer.com/provider-resources/alabama — "has to be scraped." Open: whether historical lists (June–Aug 2026) are archived on the site. Needed for the validation run.
- **FUL:** data.medicaid.gov — "offers a public API." History available by design.
- **WAC:** not mentioned by Frank. Small slice of claims. Parked; vendor will supply in production.

### 10.2 Commercial vendor (production)
- **Medi-Span** (Wolters Kluwer): $20,000/year, 500-user minimum billed, audited quarterly. Three-month free dev window **tied to the contract Effective Date** (draft was 15 Sep 2026; must be set when Phase 4 is ready, cannot be picked later). Delivers master data files (Electronic Drug File V2 Pricing + Comprehensive Price History ~1 year), updated weekly. Delivery method not in the PDF. History back to 1 Oct 2025 promised verbally by Greg, not in contract text.
- **Elsevier** (Gold Standard): under evaluation as of 19 Oct; price expected that week.
- **Decision:** Frank's, Frank pays, either way via API/SFTP.
- **Design ruling:** Phase 4 is vendor-agnostic. One reference adapter; the data shape is fixed, the vendor behind it is swappable.
- **Vendor checklist sent to Frank (20 Oct):** (1) prices per billable unit, not per package; (2) brand/generic flag on every drug; (3) effective date on every price with ~1 year history; (4) API or SFTP delivery, weekly.
- **Parity twist:** validation runs against the public AAC/FUL lists for the claim period; production runs on the vendor feed. Two sources, one for proving, one for running.

---

## 11. RAW CLAIM DATA — THE FOUR PHARMACY SYSTEMS

Received via Frank's Drive folder (Restricted_PHI_Uploads / PMS Sample Data), 25–29 Sep 2026. All profiled; all working copies deleted after profiling.

| PMS | Files | Rows | Period | Columns | Notes |
|---|---|---|---|---|---|
| **Liberty** | 3 × xlsx (Jul, Aug, Sep) | ~10,700 | 1 Jul – 24 Sep | 23 | Bin, Script Pcn, Customer Group Number, Drug Is Generic, NADAC, Requested ACQ, Primary Ins Pay, Total Paid, Copay. Script format `2112702-00` matches desktop display. ~230 Alabama Medicaid/month. |
| **Pioneer** | 1 × xlsx | 37,202 | 1 Jun – 31 Aug | 21 | Rx Number, Primary Third Party Bin/PCN, Primary Group Number, Total Price Paid, Acquisition Cost, NADAC. 1,951 Alabama Medicaid. **Chosen validation set.** |
| **DRX** | 3 × csv | ~290 | Jun – Aug | 20 | Same shape as Pioneer with different header names. Small sample. |
| **Rx30** | 1 × csv, pipe-delimited | 17,156 (125 misaligned) | 1 Jun – 28 Sep | ~250 | **Has U&C** on every row. **Splits ING COST PAID / FEE PAID** per payer. PAYTYPE column (Commercial Plan, CASH, Medicaid, Medicare Part-D, Blue Cross, Workman's Comp). Full patient record (name, address, DOB, phone, diagnosis codes, prescriber). |

Findings from the data:
- BIN, PCN, group present in all four (rider R1 closed).
- U&C present in Rx30 only (rider R4 half-closed).
- Zero negative quantities across ~65,000 rows (rider R5 deprioritized; reversals don't surface in these exports).
- Alabama Medicaid fee paid = $10.64 on 1,129/1,130 Rx30 Medicaid claims (Ruling 1 payer-confirmed).
- Importer must tolerate malformed rows (Rx30's 125 misaligned lines).

Phase 5a ingestion front doors (as of 19 Oct): **Liberty** API (free, credentials in LastPass, universal base URL/username/password + per-location customer key/NPI); **DRX** API (credentials obtained by Frank); **Pioneer** automatic SFTP (free; API is ~$25k/yr; Frank testing SFTP himself); **Rx30** manual CSV upload by user, SFTP under investigation, API outreach unanswered. Coach's rule: an SFTP drop and a manual CSV must land in the same place.

PHI handling: patient identifier columns (Liberty `Customer Id`, DRX/Pioneer `Patient Serial Number`, Rx30 everything) are stripped on receipt before any file reaches the team or a repo. Script/Rx numbers are kept as the join key. Files stay inside the PHI wall regardless. Drive folder and Drive trash to be cleared when ingestion is confirmed. Live Liberty pulls into the product database wait for Phase 3 RLS + audit certification (plan doctrine: PHI from the first byte).

---

## 12. THE GOLDEN DATASET — HOW IT ENDED

**Original ask (Aug):** Frank's desktop export must include BIN + PCN + group.
**Reframed (Sep):** two parts. Part 1 raw claims from the PMS (in hand). Part 2 the desktop's computed Expected/Owed/Method/PBM per claim, the "answer key."
**Asked four times** (14 Sep, 28 Sep, 2 Oct, 20 Oct). Frank sent PMS files each time, never the desktop export.
**Frank, 19 Oct:** "I want to form a new answer key. I do not want to rely on the math that was being calculated on the desktop app. Myself and Heather can spot check as many rows as needed to be sure the engine is working correctly."
**Resolution:** Part 2 withdrawn. The answer key is human-validated. This is consistent with the Findings Report (parity = Frank's ruled behavior, not the desktop) and with the plan's beta-cohort protocol. It is the better outcome: grading against the desktop would have meant matching bugs on purpose.
**Lost:** the automatic count of revenue hidden by the import clamp (a pitch number), and cheap large-scale regression against the desktop. Replaced by the 21 banked test vectors (automated) plus human sampling.

---

## 13. PHASE 5 VALIDATION PROTOCOL (design of record, 20–24 Oct)

- **Input:** Pioneer claims, 1 Jun – 31 Aug 2026 (37,202 rows; 1,951 Medicaid).
- **Reference:** AAC and FUL as of each fill date from the public sources; PBM Info Sheet snapshot (dated); WAC where available.
- **Engine output per claim:** Expected, Owed, Method, PBM matched, plus the vintage stamp.
- **Review sheet:** ~150 rows, stratified so every path appears: AAC-brand, AAC-generic, FUL-wins, GWAC, BWAC, Take Action, cash, overpayment (negative owed), unmatched PBM, BIN 004146, a few high-quantity and fractional-quantity rows, one or two from each major PBM.
- **Sheet columns:** Rx number, fill date, drug, NDC, qty, payer, paid; our Expected, Owed, Method, PBM; **Correct? (Yes/No)**; **Reason if No**.
- **Reviewers:** Heather primary, Frank tiebreaker (ruled 24 Oct).
- **Loop:** every No returns with a reason → fix → re-run full set → new sheet. Exit when a full pass comes back clean.
- **Automated layer underneath:** the 21 MATH_SPEC doc 07 test vectors as unit tests against the ruled formula; the parity-expected-differences list (clamp rows, Path E rows, 11.85 rows) documented, not failed.
- **Tolerance:** exact to the cent after the precision laws in 7.5; any cent drift is a bug, usually the 5dp-before-multiply rule.

---

## 14. WHERE EACH CONSEQUENCE LANDS (ROUTING)

**Phase 3 (schema, in flight):** reference-provenance (vintage) columns on claims; `medicaid_method` constrained vocabulary; money columns NUMERIC, owed allows negatives; `system_config` per-state fee row with effective-from; `pbm_key` as generated column; `matching_type` required; PBM table tenancy decision (global vs per-tenant) flagged for schema + business model. Seed (BIM-004): Alabama fee row, method vocabulary, PBM Info Sheet dated snapshot.

**Phase 4 (reference pipeline):** vendor-agnostic adapter; append-only effective-dated tables; one NDC normalizer, one BIN normalizer; AAC scraper (Myers & Stauffer) and FUL API pull for the validation period; branded-generic edge case ruled once vendor feed is seen; Medi-Span/Elsevier contract date set when the Director calls Phase 4 open.

**Phase 5a (imports):** four front doors (Liberty API, DRX API, Pioneer SFTP, Rx30 CSV) into one landing; natural-key idempotent upserts; malformed-row tolerance; negative-qty flagging; "Payment" column trap removed; patient columns dropped at the door.

**Phase 5b (math as Postgres functions):** `derive_pbm_key(bin, pcn, group)` and `calculate_owed(row)` per Section 7 and 8; precision laws; Take Action status; Manual Override status explicit.

**Phase 5c (OwedBook rewire):** overpayments filter/view; Take Action status surfaced; unmatched-PBM review queue (Heather); negative owed display rules.

**Deferred Ledger:** U&C fee-leg ruling (pending Frank); WAC source for validation; reversals/partial fills rule (Coach can lock: flag to Take Action); PBM tenancy; branded generics; Medi-Span vs Elsevier.

**RRM (frontend now):** mock fixtures and copy must not contradict the locked rules (no 11.85, no clamped $0 owed, method vocabulary only, pbm_key never editable). Any component computing money is a bug to report, not fix.

---

## 15. OPEN LEDGER — AS OF 26 OCT 2026

| Item | Owner | Status |
|---|---|---|
| U&C leg: fee or no fee | Frank | Asked 26 Oct (email). Default: statute reading, no fee. |
| Historical AAC lists (Jun–Aug 2026) | Us (web check), then Frank | Check Myers & Stauffer archive first. |
| Vendor decision: Medi-Span vs Elsevier | Frank | Price expected week of 19 Oct. Design unaffected. |
| Phase 4 open date | Director | Drives vendor contract Effective Date. |
| PBM sheets snapshot (dated copy of both) | Director | Do before any seed or validation work. |
| Payor-type vocabulary = matching_type? (R6) | Us | Read from PBM Info Sheet. |
| Other special-cased BINs (R7) | Us | Read from PBM Info Sheet. |
| Reversals / partial fills (R5) | Coach can lock | Proposed: flag to Take Action; none observed in data. |
| PBM table tenancy | Director + business | Phase 3 schema decision. |
| Branded generics | Frank, after vendor feed | Phase 4. |
| DRX API credentials | Frank → Director | Collect for Phase 5a. |
| PHI cleanup of Drive folder | Director/Frank | After ingestion confirmed. |
| PROTO07 vs Proto 04 numbering | Director | Reconcile before running. |

Closed: R1 (BIN/PCN/group), R2 (owed), R3 (brand/generic), R8 (earliest claim date = read from data), R9 (parked with vendor), R10 (Liberty test server not needed), desktop export (withdrawn), export date (moot).

---

## 16. DECISION TIMELINE

- **2026-08-09** MATH_SPEC gate review PASSED; six-calculator discovery; parity redefined.
- **2026-08-13** Five questions emailed to Frank.
- **2026-09-03** Frank: Medi-Span offering free dev time.
- **2026-09-14** Frank's answers received (inline, red text). Advisory lab opens. Rulings 1, 3, 5 resolve; 2 by delegation; 4 partial.
- **2026-09-15** Frank reads Medi-Span contract: Effective Date drives the free window. Frank: skip Liberty test server, use live creds.
- **2026-09-20** Coach locks Ruling 2.
- **2026-09-21** Coach's partner-call readout: Medi-Span decided (later reopened); brand/generic "is a fact"; $11.85 "made up"; Pioneer via SFTP; overpayments filter requested.
- **2026-09-28** Liberty + DRX files received. Part 1 half in hand.
- **2026-10-02** Pioneer + Rx30 files received. Fee confirmed by payer. U&C found in Rx30.
- **2026-10-19** Frank: Medi-Span not locked, Elsevier in play; DRX API creds; AAC/FUL sources; PBM sheets shared; **declines desktop export, proposes human spot-check.**
- **2026-10-20** Advisory lab accepts human-validated answer key; vendor checklist sent.
- **2026-10-24** Frank: Heather primary, Frank tiebreaker; statute link; formula summary; **"matching all commercial claims against" Medicaid law.**
- **2026-10-26** U&C fee question sent. This document written.

---

## 17. FRANK VERBATIM (for citation)

- Fee: "$10.64 is the correct amount for both." / "older claims should keep the original fee. I do expect this to change but probably 1-2 years away." / (via Coach) "I don't even know where that $11 thing came from. It's completely made up. An agent made that up, I guess."
- Owed: "This can go either way. I'd use best practices."
- Quantity: "Ideally, we break everything down by units billed. We then use same math for all of it. QTY (billed units) x Rate + FEE"
- Statute summary (24 Oct): "lowest of AAC, FUL or U&C. If no AAC exists, AAC is substituted for WAC. Brands: WAC - 4%, Generics WAC. All then add $10.64."
- Scope (24 Oct): "here is the actual law for AL Medicaid reimbursement that we are matching all commercial claims against."
- Brand/generic (via Coach): "There shouldn't be a disagreement on that. It is set. That's like a fact." / (19 Oct) "Brand vs. Generic will come from MediSpan/Elsevier (other company)"
- PBM key: "Heather recieves a google sheet 'inbox' for all line items that don't match. She then researches these and determines payor type (commerical vs. federal), creates the key and the desktop downloads new key on next launch." / "I agree."
- PBM sheets (19 Oct): "PBM Corrections Inbox - the desktop app auto uploads any matches it can't make from PBM Info sheet. Heather then researches this and adds to PBM Info sheet." / "PBM Info Sheet - this is the source of truth we have built to determine which PBM each claim belongs to."
- Golden dataset (19 Oct): "I want to form a new answer key. I do not want to rely on the math that was being calculated on the desktop app. Myself and Heather can spot check as many rows as needed to be sure the engine is working correctly."
- Reviewer (24 Oct): "Heather's responses are good. I can be brought in for tie breakers."
- Export date (19 Oct): "The date we run the report shouldn't be of any concern as everything is based on the date the prescription is processed originally."
- Reference sources (19 Oct): "AAC: myersandstauffer.com/provider-resources/alabama (has to be scraped). FUL: data.medicaid.gov/dataset/... (offers a public API)."
- Vendors (19 Oct): "MediSpan isn't locked in yet. I am talking to another company and should have that price this week. But either way, we will be pulling this through API/sftp." / "DRX: I have API credentials for them now. Liberty: API. Rx30: csv by user, will investigate auto SFTP. I have reached out about API and haven't received a response. Pioneer: auto SFTP. I am testing this out now."
- Medi-Span contract (15 Sep): "The ~3-month free/dev window is tied to the contract Effective Date, not 'whenever we feel like starting after signup.' Current draft has Effective Date Sep 15, 2026 → commercial use Dec 15, 2026." / "Access is master data files (Medi-Span Electronic Drug File V2 Pricing + Comprehensive Price History ~1 year), updated weekly." / "On the annual fee / Q2 — I'll handle the expense."
- Liberty (14 Sep): "We already have live Liberty credentials, and we're not posting anything into Liberty yet, so I don't see a need for the test-server setup." / "Let's move forward with the credentials I already gave you and pull real data."

---

## 18. WORKING WITH FRANK — PATTERNS THAT HELD

- Batch every question. One drop, numbered, one line each, our recommendation stated so he can reply "agreed."
- He answers in Slack threads within a day or two; email takes weeks.
- He answers the question he thinks you asked. Read each reply against the question of record; three times he answered a neighboring question (Liberty vs golden dataset; Medi-Span vs brand/generic; PMS files vs desktop export).
- When he goes quiet on an ask repeated more than twice, the ask is the problem. The desktop export was never going to come because he doesn't believe in it.
- Delegations ("use best practices") are real rulings handed to us. Rule, then tell him the convention in one sentence so it's on record.
- Coach can lock anything Frank delegates. Use that.
- Tell him our plan in four short lines before building, so silence becomes agreement and he can steer early.
- He finds things with ChatGPT (the statute link carried a utm_source). Harmless; verify links.
- Never ask him to do data prep. Strip PHI ourselves. His time is the scarcest resource on the project.

---

## 19. ONE-PAGE SUMMARY FOR A NEW EXPERT

The desktop app has six disagreeing calculators. We extracted all of them, found five money-changing bugs, and asked Frank five questions. All five are now ruled: fee $10.64 everywhere and point-in-time; owed = expected − paid, signed, never clamped; quantity always multiplies; the reference vendor decides brand vs generic; the PBM key is computed, never typed. The formula of record is the Alabama Medicaid statute's lowest-of ladder (AAC, else WAC with a 4% brand discount; FUL ceiling for generics; U&C cap where the PMS supplies it) plus $10.64, applied to every claim regardless of payer. Precision law: round the per-unit rate to five decimals before multiplying by quantity. Reference data is append-only and effective-dated with a vintage stamp per claim; production comes from Medi-Span or Elsevier through a vendor-agnostic adapter; validation uses the public AAC and FUL lists. Raw claims come from four pharmacy systems through four front doors into one landing. The acceptance gate is not "match the desktop"; it is a ~150-row review sheet marked by Heather, with Frank as tiebreaker, iterated until clean, on top of 21 automated test vectors. The only open formula question is whether the fee applies on the U&C leg.

---

🥄 *Stark Industries — the desktop taught us the math, Frank taught us the truth, Heather grades the paper.*

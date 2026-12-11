# PROTO-MATH-VECTORS — MATH HANDOFF: INDEX AND DECISION LEDGER (v1.0)
## Cyber Pharma v1 · Advisory Math Lab → JARVIS (Architect) and Friday (QA Lead) · 2026-12-01

**What this is:** the existing evidence for the OwedBook reimbursement math, organized for a vector-based prototype. It contains the eight original MATH_SPEC extraction documents unaltered, the 21 original worked examples re-verified independently, every ruling made since extraction with dates and sources, a classification of each example against the current rules, corrected expectations where a ruling clearly supersedes desktop behavior, and the open questions. It does not implement anything.

**Labels used throughout:**
- **[EXTRACTED]** — what the desktop code does, per the MATH_SPEC documents (file:line cited there).
- **[RULED]** — an approved business rule: Frank in writing, Coach lock, or Director ruling. Dated and sourced.
- **[PROPOSED]** — a change this lab recommends that no one has formally approved.
- **[OPEN]** — an unresolved question. Who owns it is stated.

**Sensitivity statement:** all 21 original vectors use synthetic quantities, synthetic prices, and one public drug code (an NDC is a product identifier, not patient data). No vector contains PHI. No substitution was needed. The real claim files (Liberty, Pioneer, DRX, Rx30) are PHI and are **not** in this package; they are referenced only by aggregate facts.

---

## PART 1 — SOURCE FILE MANIFEST

All files in `SOURCE_ORIGINALS/` are byte-for-byte the originals as uploaded to the advisory lab. SHA-256 for each is in `SOURCE_ORIGINALS_SHA256.txt`. Nothing was edited.

| File | Original name preserved | Date in document | Version field | Words | Role |
|---|---|---|---|---|---|
| MATH_SPEC-01-PRICING-METHODS.md | yes | Generated 2026-08-09 | none (originals carry no version number) | 3,357 | Pricing methods, the ladder, divergences D-01, D-03 |
| MATH_SPEC-02-BRANCHES-AND-CONDITIONS.md | yes | Generated 2026-08-09 | none | 3,697 | Every money-changing conditional as plain-English rules R-xx |
| MATH_SPEC-03-CONSTANTS-AND-CONFIG.md | yes | Generated 2026-08-09 | none | 2,768 | Hard-coded constants (fee sites, 0.96, precision) |
| MATH_SPEC-04-PBM-MATCHING.md | yes | Generated 2026-08-09 | none | 3,880 | Normalization, key generation, BIN 004146, tools/ sweep |
| MATH_SPEC-05-POINT-IN-TIME.md | yes | Generated 2026-08-09 | none | 3,140 | As-of-date lookups against a mutable store |
| **MATH_SPEC-06-ROUNDING-AND-PRECISION.md** | yes | Generated 2026-08-09 | none | 2,933 | **Confirmed: this is the precision-rules document.** 33-operation rounding inventory, §9 port specification, findings P-01..P-10 |
| **MATH_SPEC-07-TEST-VECTORS.md** | yes | Generated 2026-08-09 | none | 3,848 | **Confirmed: this holds the 21 worked examples** V-01..V-21, plus sub-case V-13b, with coverage table §22 and impact summary §23 |
| MATH_SPEC-08-QUESTIONS-FOR-FRANK.md | yes | Generated 2026-08-09 | none | 4,274 | The 21 questions, Q-01..Q-21, ordered by money impact |
| MATH_SPEC_FINDINGS_REPORT_v1_0.md | yes | 2026-08-09 | v1.0 | — | JARVIS gate review of the extraction: PASSED; parity redefined |
| MATH_EXTRACTION_SURVEY_FINDINGS_10AUG2026.txt | yes | 2026-08-10 | — | — | The five discoveries in plain English as sent to Frank |
| OWEDBOOK_MATH_ENGINE_KNOWLEDGE_BASE_v1_0.md | yes | 2026-10-26 | v1.0 | — | Advisory lab synthesis; Frank verbatim quote bank in its Section 17 |

**Gaps in the source set:** none of the eight extraction documents is missing. The extraction's scratch script that computed the vectors is not in the package (it was never delivered to this lab; doc 07 states results were "computed and verified"). This lab recomputed every vector independently; see Part 3 and `VERIFY/recompute_vectors_binary64.py`.

**Known defects in the originals (preserved, not corrected in place):**
- **E-1 (new, this handoff):** MATH_SPEC-07 V-10 states Path D's `expected_paid` as **68.24** with the note "computed: floor(6824.000000000001)/100". Binary64 arithmetic gives `100 × 0.576 = 57.599999999999994`, `(57.599999999999994 + 10.64) × 100 = 6823.999999999999`, floor → 6823, result **68.23**. The delta versus Path A/B is therefore **$2.41**, not $2.40. Reproduced in both Python float and numpy. This is itself an instance of the float-boundary class the extraction describes in doc 06 §3.3 and V-17. The original text stands as the historical record; Part 3 carries the corrected figure.
- **E-2 (from the Findings Report §7):** doc 01 §7.2 calls the quantity-multiplier conflict "Q-01"; it is Q-03 in doc 08. Cross-reference slip only.
- **E-3 (from the Findings Report §7):** doc 03 counts eight floor-to-cent sites; doc 06 establishes nine. Doc 06 is the authority.

---

## PART 2 — RULINGS AND AMENDMENTS LEDGER (chronological)

| Date | Source | Who | Ruling / amendment | Label |
|---|---|---|---|---|
| 2026-08-09 | MATH_SPEC_FINDINGS_REPORT_v1_0 §1, §5 | JARVIS gate review | Extraction PASSED. Parity gate redefined: match Frank's ruled behavior, not the desktop. Schema requirements (vintage stamp, method enum, NUMERIC money, per-state fee config) routed to Phase 3. | Architect ruling |
| 2026-08-13 → received 2026-09-14 | Frank email reply, inline red text (FRANK_MATH_1..4.png) | Frank | **Fee:** "$10.64 is the correct amount for both. Older claims should keep the original fee. I do expect this to change but probably 1-2 years away." | **[RULED]** |
| same | same | Frank | **Owed:** "This can go either way. I'd use best practices." | Delegation (see 09-20) |
| same | same | Frank | **Quantity:** "Ideally, we break everything down by units billed. We then use same math for all of it. QTY (billed units) x Rate + FEE". Pasted Alabama Admin Code 560-X-16-.06. | **[RULED]** |
| same | same | Frank | **Brand/generic:** did not answer; pivoted to Medi-Span. | — |
| same | same | Frank | **PBM key:** Heather maintains it by hand via a Google Sheet inbox; "I agree" to automation. | **[RULED]** |
| 2026-09-14 | Advisory lab, this session | Fable | Owed convention derived from delegation: `owed = expected − paid`, signed, no clamp. Brand/generic derived: reference wins, claim flag fallback, blank+blank → Take Action. | [PROPOSED] at the time |
| 2026-09-20 02:07 | Slack, Coach | Coach | **Owed locked:** "Owed = the PBM underpaid and still owes the pharmacy. A positive Owed amount means money still coming to the pharmacy. Expected minus actual paid, in that direction, on every calculation path including import. A legitimate shortfall does not get flipped negative and clamped to $0." | **[RULED]** |
| 2026-09-21 00:13 | Slack, Coach | Coach | **Negatives:** "Yes, I'm good with how you want to handle the negatives. I think there should be a way to filter these transactions so that the pharmacy owner can view them separately." | **[RULED]** store negatives; UI filter is a 5c requirement |
| 2026-09-21 | Slack, Coach's partner-call readout (attachment.txt) | Frank via Coach | **$11.85:** "I don't even know where that $11 thing came from. It's completely made up. An agent made that up, I guess." No historical fee change exists. | **[RULED]** 11.85 is dead |
| same | same | Frank via Coach | **Brand/generic:** "There shouldn't be a disagreement on that. It is set. That's like a fact." Mismatches were artifacts of stopgap reference data. Branded-generic edge case (Levoxyl) deferred until the vendor feed is seen. | **[RULED]** reference is authority; edge case [OPEN] |
| same | same | Coach | Importer must land SFTP drops and manual CSV in one place. | Director/Coach ruling (5a) |
| 2026-10-02 | Rx30 export profiled by advisory lab | data | Medicaid FEE PAID = 10.64 on 1,129 of 1,130 Alabama Medicaid claims. | Payer-side confirmation of fee |
| 2026-10-19 | Slack, Frank (three threads) | Frank | Declines desktop export: "I want to form a new answer key. I do not want to rely on the math that was being calculated on the desktop app. Myself and Heather can spot check as many rows as needed." Reference sources named: AAC = Myers & Stauffer (scrape), FUL = data.medicaid.gov (API). PBM Info Sheet and PBM Corrections Inbox shared. "Brand vs. Generic will come from MediSpan/Elsevier." Export date "shouldn't be of any concern as everything is based on the date the prescription is processed originally." | **[RULED]** human-validated answer key replaces desktop parity |
| 2026-10-20 | Slack, Moose | Director | Accepted human-validated answer key; review-sheet protocol stated (~150 stratified rows, Yes/No/Reason, iterate to clean). Vendor checklist sent. | Director ruling |
| 2026-10-24 | Email, Frank | Frank | "Heather's responses are good. I can be brought in for tie breakers." Statute link. Summary: "lowest of AAC, FUL or U&C. If no AAC exists, AAC is substituted for WAC. Brands: WAC - 4%, Generics WAC. All then add $10.64." And: the Medicaid law is what "we are matching all commercial claims against." | **[RULED]** reviewer named; scope = all claims; U&C fee leg conflicts with statute → [OPEN] |
| 2026-10-26 | Email, Moose | Director | U&C fee-leg question sent to Frank. | [OPEN], no reply known to this lab |
| 2026-11-24 | Advisory lab | Fable | Reversals: none observed in ~65,000 claims; proposed rule "flag to Take Action, do not price"; Coach can lock. | [PROPOSED] |

---

## PART 3 — THE 21 VECTORS: INPUTS, BRANCH, DESKTOP RESULT, CLASSIFICATION, CURRENT EXPECTATION

**Conventions:** all money in USD; `qty` in billable units; rates in USD per unit at 5 decimals. "Desktop result" is the original's figure, recomputed by this lab in binary64 unless flagged. "Current expectation" is what the engine must produce under the rulings in Part 2. Classification: **A** still valid under the ruled formula · **B** represents superseded desktop behavior · **C** depends on an unresolved rule.

The formula used for recomputation (identical at all nine desktop sites, doc 06 §7, §9):
`rate ← round_half_even(rate, 5)` → `expected = round(floor((qty × rate + fee) × 100) / 100, 2)` if rate > 0 else 0 → `owed = round(expected − paid, 2)`.

| ID | Scenario | Inputs | Branch | Desktop result [EXTRACTED] | Class | Current expectation |
|---|---|---|---|---|---|---|
| **V-01** | AAC hit, brand | qty 30; AAC 4.15230 eff. 2024-03-13; FUL 3.90000 present; generic_indicator "N"; total_paid 118.00 | Ladder row 2: brand → AAC, FUL never consulted | rate 4.1523, AAC, base 124.56900000000002, expected **135.20**, owed **17.20** | **A** | Same. Verified. |
| **V-02** | AAC hit, generic, FUL higher | qty 90; AAC 0.28450; FUL 0.31000; generic; total_paid 22.10; payment 5.00 | Row 4: FUL > AAC → AAC | rate 0.2845, base 25.604999999999997, expected **36.24** | **A** | Same. Verified. The float base is below the true 25.605 but floor result is unaffected. |
| **V-03** | AAC hit, generic, FUL lower | qty 90; AAC 0.28450; FUL 0.19200; total_paid 25.00 | Row 3: FUL ≤ AAC → FUL | rate 0.192, FUL, expected **27.92**, owed **2.92** | **A** | Same. Statute clause (b) consistent. |
| **V-04** | Exact tie FUL = AAC, generic | qty 60; AAC 0.25000; FUL 0.25000 | Row 3 with `<=` | rate 0.25, method **FUL**, expected **25.64** | **A** (money) / label note | Money same. Method label "FUL on tie" is desktop convention; no Frank ruling on tie labels; [PROPOSED] keep FUL-on-tie for consistency with V-08 recommendation. Cosmetic since Path E is dead. |
| **V-05** | AAC miss → GWAC | qty 30; WAC 148.50, pkg 100, mult 1, "Y"; no FUL; total_paid 50.00 | Row 5/6: WAC per-unit trunc5 = 1.485 | rate 1.485, GWAC, expected **55.19**, owed **5.19** | **A** | Same. Note: if the production vendor supplies per-billable-unit WAC directly, the package-size division and SQL truncation step disappear [PROPOSED, Phase 4]. For the prototype, reproduce truncation. |
| **V-06** | AAC miss → BWAC, 0.96 | qty 30; WAC 892.34, pkg 30, mult 1, "N"; total_paid 800.00 | Row 6: trunc5(29.744666…) = 29.74466 → ×0.96 = 28.5548736 → round5 = 28.55487 | rate 28.55487, BWAC, base 856.6461, expected **867.28**, owed **67.28** | **A** | Same. Verified. Alternative if per-unit were rounded not truncated: 29.74467 → 28.55488 → expected still 867.28 (stored rate differs). Statute clause (a) "WAC − 4% brand" consistent. |
| **V-07** | AAC miss, FUL vs GWAC, FUL lower | qty 100; FUL 0.18500; WAC 24.90/100/1 "Y" → 0.249; total_paid 26.00 | Row 5: min → FUL | rate 0.185, FUL, expected **29.14**, owed **3.14** | **A** | Same. |
| **V-08** | Exact tie FUL = GWAC — D-03 | qty 100; FUL 0.24900; WAC per-unit 0.24900; generic | Row 5 tie | Path A label **FUL**, Path B label **GWAC**; both expected **35.54** | **A** (money) / **C** (label) | Money same under any reading. Label: no ruling. Since Path E is dead (V-11), the label no longer changes money. [PROPOSED] FUL on tie. [OPEN, cosmetic] owner: Architect. |
| **V-09** | Brand, AAC miss, FUL present but excluded | qty 60; FUL 5.00000; WAC 450/60/1 "N" → 7.5 ×0.96 = 7.2; total_paid 430.00 | Row 6: FUL skipped for brand | rate 7.2, BWAC, expected **442.64** (had FUL applied: 310.64) | **A** | Same. FUL lists contain only multi-source generics; brand exclusion consistent with statute in practice. |
| **V-10** | Blank WAC generic_indicator — D-02 | qty 100; WAC 60/100/1 → 0.6; indicator ""; claim flag generic = True; no AAC/FUL | Path A: fallback to claim flag → GWAC. Path D: "" ∉ truthy → brand → BWAC | Path A/B: rate 0.6, GWAC, **70.64**. Path D: rate 0.576, BWAC, original says **68.24** — **ERRATUM E-1: binary64 gives 68.23** (Δ $2.41) | **B** | Path D's brand default is superseded: Frank 21 Sep, "there shouldn't be a disagreement… it is set"; Coach readout "don't build a tiebreaker." Corrected expectation: **70.64** (generic). Caveat: the corrected value relies on the fallback-to-claim-flag rule, which is [PROPOSED] by this lab, not stated by Frank; Frank's position is that a real vendor feed has no blanks. See Part 4. |
| **V-11** | Quantity multiplier skipped — D-04 / Path E | qty 90; rate 1.20000; method GWAC; total_paid 100.00 | All paths except E: qty × rate. Path E: qty discarded for WAC methods | All others: expected **118.64**, owed 18.64. Path E: expected **11.84**, difference +88.16 (reads as overpaid) | **B** | Frank: "QTY (billed units) x Rate + FEE… same math for all of it." Corrected expectation: **118.64**, owed **18.64**, for every method. Path E behavior is dead. See Part 4. |
| **V-12** | Two dispensing fees — R-15 / Path C | qty 90; rate 0.28450; AAC; total_paid 22.10; payment 0.00 | Path A fee 10.64; Path C fee 11.85 after any edit | A: **36.24**, owed 14.14. C: **37.45**, owed 15.35 (Δ +1.21) | **B** | Frank: "$10.64 is the correct amount for both"; "$11.85… completely made up." Corrected expectation: **36.24 / 14.14** on every path including after edit. See Part 4. |
| **V-13** | Owed sign inversion — R-19 / Path A | expected 36.24 (from V-02); total_paid 22.10; payment 5.00 → new_paid 27.10 | Path A: `max(new_paid − expected, 0)`. B/C/D/F: `expected − new_paid` | A: difference −9.14, owed **0.00**. B/C/D/F: difference −14.14, owed **9.14** | **B** | Coach 20 Sep: expected minus paid, positive = still owed, no clamp, every path including import. Corrected expectation: owed **+9.14**. See Part 4. The `difference` column has no ruling; see Part 6 §B. |
| **V-13b** | Overpaid claim, same divergence | expected 36.24; total_paid 40.00; payment 0.00 | same | A: owed **+3.76**. B/C/D: owed **−3.76** | **B** | Coach 21 Sep: negatives stored as-is. Corrected expectation: owed **−3.76**, stored, surfaced via a separate filter (5c). See Part 4. |
| **V-14** | Negative quantity (reversal proxy) — G-01/G-02 | qty −90; rate 0.28450; total_paid −22.10 | No guard; floor on negative moves away from zero | base −25.604999999999997, expected **−14.97**, difference −7.13, owed **+7.13** | **C** | Unresolved. Zero negative quantities observed in ~65,000 real claims (4 PMS, Jun–Sep 2026). [PROPOSED] reject or flag negative qty to Take Action, do not price (expected NULL, owed NULL/0). Owner: Coach can lock. Until locked, the prototype should treat V-14 as a negative test: the engine must not silently produce +7.13 owed. |
| **V-15** | Zero rate / Take Action | qty 100; rate 0.0; method "Take Action"; total_paid 45.00 | Rate guard short-circuit; Path A zero-rate clamp | Both: expected **0.00**, difference 0.00, owed **0.00** | **A** (behavior) / representation note | No money is computed for an unpriceable claim. [RULED] Take Action retained as a status (Ruling 5 context, Ruling 4 blank+blank). [PROPOSED] store expected/owed as NULL with status, not 0.0; for comparison purposes 0.00 ≡ NULL. Owner: Architect. |
| **V-16** | Five-decimal rounding changes the cent | qty 90; raw rate 0.1522224 | Rate rounded to 5 dp before multiply | Code: round5 → 0.15222 → **24.33**. Naive full precision: **24.34**. Also 0.1232246 → 21.72 vs 21.73; 0.086888 → 18.46 vs 18.45 | **A** | Precision law adopted verbatim (Findings Report §5; KB §7.5). Expectation: **24.33 / 21.72 / 18.46**. This is the gating precision vector. |
| **V-17** | Floor boundary, binary representation | qty 3; rate 0.07 | 3 × 0.07 = 0.21000000000000002 → above boundary | expected **10.85** | **A** | Expectation 10.85. Law: no epsilon guard on the floor (doc 06 §9 item 9). See Part 6 §E for the Postgres implication [OPEN, implementation]. |
| **V-18** | BIN 004146 → pbm_key | bin "004146"; pcn ""; payer_type Medicaid | lstrip('0') → "4146"; Path A JSON key `{"bin":"4146","match_type":"pbm"}`; pbm_info side bare "4146" | Match on BIN only. Contamination case `'004146` (Excel apostrophe) → no match | **A** (business rule) / **B** (contamination sub-case) / representation [PROPOSED] | [RULED] key is computed from BIN/PCN/group; 004146 special case retained, matched on BIN only (Ruling 5; TRIANGULATION §7.2). Key **representation** for the web: `{bin}-{pcn}-{group}` lowercase, zeros stripped, 004146 → `4146` [PROPOSED, not Frank's]; the desktop's two formats (JSON vs bare) are not ported. Contamination sub-case: one normalizer must strip apostrophes/whitespace so `'004146` matches [PROPOSED]; the desktop's silent no-match is superseded in intent by "no hand-typed load-bearing cells." |
| **V-19** | Cash detection overrides a valid PBM match | bin "610279"; pcn "1234"; insurance_description "" | Step 4 cash mask includes blank insurance text → overwrites a BIN+PCN match | payer_type "Cash", pbm_key `{"match_type":"cash"}`, claim leaves all dollar tabs | **C** | No ruling. Findings Report lists as a hazard. Data note: in Liberty exports, rows with insurance "Cash" have blank BIN (~500/month); a populated BIN+PCN with blank description is a different situation. [PROPOSED] a successful BIN+PCN match is never overridden by a blank description; cash = no BIN and no match. Owner: Director/Coach (one line). |
| **V-20** | Medicare overrides PBM; Tricare → Federal | bin "610097"; pcn "9999"; contract_id "H1234"; Medicare list row payer_type Tricare; PBM row Commercial | Stage-1 Medicare match; `.replace(['Medicare','Tricare'],'Federal')`; key rewritten with contract_id | payer_type **Federal**; tab changes; **no money changes** | **A** (money) / **C** (source) | Money: unaffected by any ruling. Classification: consistent with Ruling 5's commercial-vs-federal `matching_type`. [OPEN] whether a separate Medicare/contract-id reference list exists in the web app or is folded into the PBM Info Sheet; owner: Phase 4/5a Architect, read from Heather's sheet first. |
| **V-21** | Generic-source disagreement — D-01 | qty 90; claim flag generic = True; WAC generic_indicator "N"; AAC 0.28450; FUL 0.19200; total_paid 25.00 | Path B reads reference → brand → AAC. Path A reads claim flag → generic → FUL | B: rate 0.2845, AAC, **36.24**, owed 11.24. A: rate 0.192, FUL, **27.92**, owed 2.92 (Δ $8.32) | **B** | Frank 21 Sep + 19 Oct: brand/generic is a fact from the reference vendor. Corrected expectation: Path B's **36.24 / 11.24**. Path A's claim-flag authority is superseded. See Part 4. |

**Coverage summary:** A = 12 (V-01, 02, 03, 04, 05, 06, 07, 09, 15, 16, 17, 18-core) · B = 6 (V-10, 11, 12, 13, 13b, 21) plus the V-18 contamination sub-case · C = 3 (V-14, 19, and the label-only question in V-08) plus the source question in V-20. Nothing is classified with false confidence: where a corrected value rests on a [PROPOSED] rule (V-10) that is stated in the row.

---

## PART 4 — CATEGORY B: PRESERVED DESKTOP RESULT AND INDEPENDENTLY DERIVED CORRECTION

Each correction below is computed from the ruled formula by hand, shown step by step, and cross-checked by `VERIFY/recompute_vectors_binary64.py`. The old desktop figure is preserved alongside.

**V-10 — blank indicator.** Preserved: Path A/B 70.64; Path D 68.24 as written (68.23 in binary64, erratum E-1). Correction: ruled authority is the reference classification; with the reference blank, the [PROPOSED] fallback is the claim flag (generic = True). Per-unit = trunc5(60.00 / 100 / 1) = 0.6. Generic → no multiplier → rate 0.6. Base = 100 × 0.6 = 60.0. (60.0 + 10.64) × 100 = 7064.0. floor = 7064. **Expected 70.64.** With both reference and claim flag blank, the [PROPOSED] outcome is Take Action, not a 4% haircut.

**V-11 — Path E quantity skip.** Preserved: Path E 11.84. Correction per Frank ("QTY × Rate + FEE, same math for all"): rate 1.2 (already 5 dp). Base = 90 × 1.2 = 108.0. (108.0 + 10.64) × 100 = 11864.0. floor = 11864. **Expected 118.64.** Owed = 118.64 − 100.00 = **18.64** (underpaid). Path E's "+88.16 overpaid" reading is dead.

**V-12 — the 11.85 fee.** Preserved: Path C 37.45 / owed 15.35. Correction per Frank ($10.64 for both; 11.85 fabricated): base = 90 × 0.2845 = 25.604999999999997 (binary64; true value 25.605). (25.604999999999997 + 10.64) × 100 = 3624.4999999999995. floor = 3624. **Expected 36.24.** Owed = 36.24 − 22.10 = **14.14**, unchanged by any edit.

**V-13 — owed sign.** Preserved: Path A owed 0.00 (clamped). Correction per Coach lock: new_paid = round(22.10 + 5.00, 2) = 27.10. Owed = round(36.24 − 27.10, 2) = **+9.14**. Positive, pursue. (The Path A `difference` of −9.14 and Path B `difference` of −14.14 are discussed in Part 6 §B; neither is ruled.)

**V-13b — overpaid.** Preserved: Path A owed +3.76. Correction per Coach (negatives stored as-is): owed = 36.24 − 40.00 = **−3.76**. Stored negative. Surfaced through the pharmacy-owner overpayments filter (5c requirement from Coach 21 Sep).

**V-21 — generic source.** Preserved: Path A 27.92 / owed 2.92 (claim flag wins). Correction per Frank (reference is the authority): reference says brand → ladder row 2 → AAC → rate 0.2845 → expected **36.24** (arithmetic as V-12) → owed = 36.24 − 25.00 = **11.24**. Path A's reading is superseded. Note: in production the reference is the vendor feed; in the prototype it is whatever reference table the vector supplies.

**V-18 contamination sub-case.** Preserved: `'004146` → isdigit False → zero-strip skipped → no match. Correction [PROPOSED]: the single BIN normalizer strips non-digits before the zero-strip → `4146` → match. No arithmetic.

---

## PART 5 — CATEGORY C: WHAT EACH ONE NEEDS

| Item | What is unresolved | Who can resolve | Interim prototype behavior |
|---|---|---|---|
| V-14 negative quantity | No business rule for reversals/partial fills; none observed in real exports | Coach (one line) or Frank | Treat as a negative test: engine must not produce a positive owed from a negative qty. Recommended: reject/flag to Take Action. |
| V-19 cash override | Whether a blank insurance description can demote a valid BIN+PCN match | Director/Coach | Recommended: valid match wins; cash only when no BIN and no match. |
| V-08 tie label | Which method label a FUL = WAC tie carries | Architect (cosmetic) | FUL on tie, mirroring V-04. |
| V-20 Medicare source | Whether a separate Medicare/contract-id list exists in the web app | Phase 4/5a Architect; read Heather's PBM Info Sheet first | Out of scope for the math prototype; money unaffected. |
| U&C fee leg (no original vector) | Statute: U&C stands alone "regardless of program fees." Frank 24 Oct: "All then add $10.64." | Frank (asked 26 Oct, no reply known) | Default to the statute reading. Synthetic example in Part 7. U&C exists only in Rx30 exports. |

---

## PART 6 — CURRENT RULES AND OPEN QUESTIONS, TOPIC BY TOPIC

### A. Dispensing fee and where it enters
- [EXTRACTED] Nine fee sites; five paths use 10.64, Path C uses 11.85 (doc 03; doc 07 V-12). Fee is added to `qty × rate` **before** the floor at all nine sites (doc 06 P-09).
- [RULED] 10.64 on every path (Frank 13 Aug / 14 Sep). 11.85 is fabricated (Frank via Coach 21 Sep). Payer-confirmed on 1,129/1,130 Medicaid claims (Rx30, 2 Oct).
- [RULED] Point-in-time: a claim keeps the fee that applied on its fill date (Frank). No historical change exists, so one row today; the fee table is effective-dated for the future change Frank expects.
- [RULED] Fee enters as: `expected = floor((qty × rate + fee) × 100) / 100`. Statute clauses (a) and (b) each say "plus a professional dispensing fee of $10.64."
- [OPEN] whether the fee is added on the U&C leg (§G).

### B. Negative owed amounts
- [EXTRACTED] Path A stores `max(new_paid − expected, 0)`; B/C/D/F store `expected − new_paid` (doc 02 R-18/R-19; doc 07 V-13/V-13b).
- [RULED] `owed = expected − paid`, positive = PBM still owes, every path including import, no clamp (Coach 20 Sep). Negatives stored as-is (Coach 21 Sep). Pharmacy owner needs a separate filter for them (5c).
- [OPEN, minor — needs a one-line confirmation from Director/Coach] the definition of "paid." The desktop's B/C/D/F owed uses `new_paid = round(total_paid + payment, 2)`, i.e. the original payment plus any later supplementary payment. This lab's reading of "actual paid" is that same total received. The desktop's separate `difference` column (B: `total_paid − expected`, excluding `payment`; A: `new_paid − expected`) has no ruling; [PROPOSED] drop it, or define it as `−owed`. The prototype should compute owed from `total_paid + payment` and not carry `difference` as a separate contract value.

### C. Rate precision, rounding mode, midpoint behavior
- [EXTRACTED] Every selected rate is rounded to 5 decimal places with Python/numpy `round`, which is round-half-to-even on the binary64 value (doc 06 §3.1). The WAC per-unit derivation is the exception: SQLite `CAST(… AS INTEGER)` **truncates toward zero** at 5 dp before the 0.96 multiplier and before the Python round (doc 06 §4). Four precision operations on the WAC path; two on AAC/FUL.
- [RULED, as port law] Findings Report §5 and plan v2.0 adopt doc 06 §9 verbatim: binary64 fidelity, 5 dp before multiplication, truncation for WAC per-unit, fee before floor, no epsilon.
- Midpoint reality: true decimal midpoints at the 5th place (…5 exactly) almost never exist as binary64 values; the "half-even" rule acts on the nearest representable double, so results can differ from a decimal half-even rule in rare cases. This is a fidelity statement, not a business rule.
- [OPEN, implementation, owner: JARVIS for the prototype] PostgreSQL `round(numeric, n)` rounds half **away from zero**; `round(double precision)` has platform-dependent tie behavior (commonly half-even). A NUMERIC implementation will not reproduce the desktop on exact-midpoint rates; a float8 implementation usually will. The prototype should decide and record which it uses and run V-16 and V-06 under it. This lab's recommendation: compute in float8 for fidelity, store NUMERIC.
- [PROPOSED, Phase 4] if the vendor supplies per-billable-unit WAC, the division and truncation step disappear for WAC; AAC/FUL unchanged.

### D. Quantity multiplication and final cents
- [EXTRACTED] `expected = floor((qty × rate + fee) × 100) / 100` then `round(_, 2)` (three paths) or no trailing round (six paths; display rounds) (doc 06 §3.2, §3.4). Floor always goes down; benchmark is at or below the exact value by up to $0.0099.
- [RULED] `qty × rate + fee` for every method; no flat-per-prescription rule (Frank).
- [RULED, port law] the 5 dp rounding of the rate happens **before** the multiplication (V-16: 24.33, not 24.34). The order `floor((qty × rate + fee) × 100) / 100` is mandatory; `round(qty × rate, 2) + fee` is wrong by a cent (doc 06 §7 worked example).
- Final cents: `round(_, 2)` after the floor is corrective (representation cleanup), not a second rounding decision. The prototype should apply it.
- [OPEN, implementation] fractional quantities exist in real data (Rx30 and DRX show quantities like 42.5); the formula handles them, but the prototype should include one fractional-qty vector. None of the 21 originals has one.

### E. Desktop binary64 / banker's-rounding artifacts
- [EXTRACTED] No `Decimal` anywhere in the money path (doc 06 P-01). Products like 90 × 0.2845 render as 25.604999999999997; 3 × 0.07 as 0.21000000000000002 (V-02, V-17). No epsilon guard on any of nine floor sites (P-10). Erratum E-1 in this handoff is a live instance: 100 × 0.576 + 10.64 lands at 6823.999999999999 and floors to 68.23.
- [RULED, port law] reproduce float behavior, do not "fix" it; adding a tolerance would diverge from the desktop (doc 06 §9 items 1 and 9).
- Nuance for the new gate: since the answer key is now Heather's judgment rather than the desktop's output, a one-cent float artifact that Heather marks "No" would be a legitimate finding. [PROPOSED] keep the port law for the prototype (it makes vectors deterministic), and let the human review decide whether any observed cent-loss case is acceptable. Record any such case rather than pre-empting it.

### F. Path E and its current status
- [EXTRACTED] Path E is the Medicaid portal workflow (`medicaid_rate_workflow.py`). For methods whose label contains "WAC" it uses the per-unit rate as the whole base, discarding quantity (doc 02 R-14; doc 07 V-11). Two docstrings in the same file contradict each other on whether this was intended.
- [RULED] Dead. Frank: same math for all methods, qty × rate + fee. Not ported. V-11's Path E figure is a superseded expectation. Consequence: D-03 (V-08 tie label) is demoted from money-changing to cosmetic.

### G. U&C treatment, including the fee question
- [EXTRACTED] U&C appears nowhere in the desktop code or the eight MATH_SPEC documents. No original vector covers it.
- Statute (as pasted by Frank): reimbursement shall not exceed the lowest of (a) AAC/WAC-derived plus fee, (b) FUL plus fee, (c) "the provider's Usual and Customary (U&C) charge to the general public regardless of program fees."
- [RULED] the lowest-of includes U&C where available (Frank 24 Oct summary). Scope: applies to every claim since the Medicaid formula benchmarks all claims.
- [OPEN, owner Frank] fee on the U&C leg. Statute reading: `expected = min(ladder_expected, u_and_c)`. Frank's summary reading: `expected = min(ladder_expected, u_and_c + 10.64)`. Asked 26 Oct. Default until answered: statute reading. Synthetic example in Part 7.
- Data fact: U&C is supplied only by Rx30 among the four pharmacy systems. For Liberty, Pioneer, DRX the U&C leg is absent and the ladder result stands.

### H. Ties, missing prices, unsupported inputs
- Ties: FUL = AAC → FUL (both paths, V-04) [EXTRACTED, no ruling, cosmetic]. FUL = WAC → Path A FUL, Path B GWAC (V-08) [EXTRACTED, unresolved, cosmetic since Path E is dead]. [PROPOSED] FUL on any tie.
- Missing AAC → WAC-derived or FUL per ladder [RULED by statute]. Missing AAC and FUL and WAC → Take Action, rate 0, no money computed (V-15) [EXTRACTED; retained as status]. Path A historically left method "" rather than "Take Action" (doc 01 §4 GAP) — [PROPOSED] always "Take Action."
- Missing reference row *for the date* (effective date after fill date): [EXTRACTED] Path B could price from a later WAC row via a fallback query; A/D could not (Findings Report §4). [RULED by design] as-of-fill-date lookups against effective-dated, append-only tables with a vintage stamp per claim; a later-dated row must never price an earlier claim.
- Negative quantity: [OPEN] (V-14).
- Zero quantity: not covered by an original vector. Formula gives expected = fee (10.64) when rate > 0. [OPEN, minor] whether a zero-quantity claim should be Take Action; owner Coach. Recommended: flag.
- Blank brand/generic on both reference and claim: [PROPOSED] Take Action (Ruling 4 derivation); Frank's view is the vendor feed has no blanks.
- Manual Override: [EXTRACTED] Path B preserves a hand-edited rate; Path A silently overwrites it on import (doc 01 §2 GAP). [PROPOSED] explicit Manual Override status that imports do not overwrite. No Frank ruling needed; Director call.
- "Legacy" method value: [EXTRACTED] live, undocumented; [PROPOSED] not ported.

---

## PART 7 — SYNTHETIC VECTORS ADDED BY THIS HANDOFF (clearly labeled, not originals)

These are **not** part of the 21. They cover rules the originals could not, because the rules did not exist at extraction time. Inputs are invented.

**S-01 — U&C cap, both readings.** qty 30; ladder rate 1.00000 (generic, AAC); total_paid 30.00; U&C 35.00.
Ladder expected = floor((30 × 1.0 + 10.64) × 100)/100 = **40.64**.
Statute reading: expected = min(40.64, 35.00) = **35.00**; owed = 35.00 − 30.00 = **5.00**.
Frank-summary reading: expected = min(40.64, 35.00 + 10.64 = 45.64) = **40.64**; owed = **10.64**.
Status: **C**. The prototype should implement the statute reading behind a switch and carry both expected values in the test until Frank answers.

**S-02 — Fractional quantity.** qty 42.5; rate 0.37800 (AAC, generic, FUL absent); total_paid 20.00.
Base = 42.5 × 0.378 = 16.065 (binary64 renders this as 16.065). (16.065 + 10.64) × 100 = 2670.5. floor = 2670. **Expected 26.70.** Owed = **6.70**. Note this is a true half-cent case: the floor discards the half cent, which is the desktop's documented downward bias. Status: **A** by formula; included because real exports contain fractional quantities (Rx30 "42.5", DRX "42.5").

**S-03 — Demo-screen reconciliation (public, from Frank's demo screenshot FRANKWEBDEMO1).** Script 751291-02, qty 90, displayed rate 0.03, Expected 13.32, Paid 3.99, Owed 9.33. A displayed 2 dp rate cannot be the stored 5 dp rate: with 0.02977 the result is 13.31; with 0.02978, 0.02979 or 0.0298 it is 13.32. Shows that displayed rates must not be used as inputs to vectors; the 5 dp stored rate is the input. Status: informational.

---

## PART 8 — GAPS

1. The extraction's scratch verification script is not available. Replaced by `VERIFY/recompute_vectors_binary64.py` (this lab's independent recomputation; it reproduces every original figure except V-10 Path D, see E-1).
2. No original vector covers U&C, fractional quantity, zero quantity, or Manual Override. Synthetic S-01/S-02 added; zero-qty and Manual Override remain uncovered pending rulings.
3. Frank's reply to the U&C fee question (sent 26 Oct) is not known to this lab. If it exists, it supersedes §G's default.
4. The vendor decision (Medi-Span vs Elsevier) is not known to this lab. It does not change any vector.
5. The current Phase 3 schema (column names, enum values as built) is not in this package; vectors are expressed in extraction field names (`qty`, `medicaid_rate`, `expected_paid`, `total_paid`, `payment`, `new_owed`). Map to the built schema at prototype time.
6. The Pioneer/Rx30/Liberty/DRX real claims are deliberately excluded (PHI). The prototype's vector set is synthetic by design; real-data validation is Heather's review, a separate gate.

---

## PART 9 — NOTES FOR THE QA LEAD (FRIDAY)

- **Gating vectors for the formula:** V-01, V-03, V-05, V-06, V-07, V-09 (ladder), V-16 (precision order), V-17 (float boundary), V-11-corrected, V-12-corrected, V-13-corrected, V-13b-corrected, V-21-corrected. A prototype that passes these implements the ruled engine.
- **Negative tests:** V-14 must not yield a positive owed; V-15 must yield no money; V-13 must not clamp.
- **Label-only checks:** V-04, V-08 method strings. Record, do not fail on, until the tie-label is ruled.
- **Rounding-mode check:** run V-16 and V-06 under the chosen Postgres numeric type and record which type was used (Part 6 §C).
- **Do not grade against:** Path C (11.85), Path E (qty skip), Path A owed clamp, Path D blank-equals-brand, Path A claim-flag authority. These are the five superseded behaviors; their figures are preserved only as history.
- **Pass criterion for the math prototype:** exact cents on every A and corrected-B vector; recorded behavior on every C vector; no silent handling of unsupported inputs.

---

## PART 10 — DECISION LEDGER (one line each, for the record)

```
RULED   fee = 10.64 every path, point-in-time, effective-dated table          Frank 09-14, 09-21; Rx30 payer data 10-02
RULED   11.85 is fabricated; Path C dead                                       Frank via Coach 09-21
RULED   owed = expected − paid, signed, no clamp, all paths incl. import       Coach 09-20
RULED   negatives stored; owner-facing filter in 5c                            Coach 09-21
RULED   expected = qty × rate + fee, every method; Path E dead                 Frank 09-14 ("same math for all of it")
RULED   ladder = lowest of AAC | WAC−4% brand / WAC generic | FUL | U&C, + fee Statute via Frank 09-14; Frank summary 10-24
RULED   Medicaid formula benchmarks ALL claims incl. commercial                Frank 10-24
RULED   brand/generic authority = reference vendor; no tiebreaker              Frank via Coach 09-21; Frank 10-19
RULED   pbm_key computed from BIN/PCN/group; 004146 → BIN-only; never typed    Frank 09-14 ("I agree"); TRIANGULATION §7.2
RULED   parity = Frank's ruled behavior + Heather review; desktop export withdrawn  Findings Report 08-09; Frank 10-19; Director 10-20
RULED   Heather primary reviewer, Frank tiebreaker                             Frank 10-24
RULED   port law: binary64 fidelity, 5dp before multiply, WAC trunc, fee before floor, no epsilon   Findings §5 / plan v2.0 adopting doc 06 §9
PROPOSED blank reference → claim flag; blank+blank → Take Action               this lab 09-14
PROPOSED FUL label on any tie                                                  this lab
PROPOSED negative/zero qty → Take Action, not priced                           this lab 11-24
PROPOSED valid BIN+PCN match is never demoted to Cash by blank description     this lab
PROPOSED drop/redefine `difference`; owed computed from total_paid + payment   this lab
PROPOSED Manual Override as explicit status; imports don't overwrite           this lab
PROPOSED float8 calc / NUMERIC storage in Postgres for fidelity                this lab, for JARVIS to decide
OPEN    fee on U&C leg (statute: no; Frank summary: yes)                       Frank, asked 10-26
OPEN    reversals / partial fills rule                                         Coach can lock
OPEN    cash-override rule (V-19)                                              Director/Coach
OPEN    Medicare/contract-id list in the web app (V-20)                        Phase 4/5a; read PBM Info Sheet
OPEN    "paid" = total_paid + payment — confirm                                Director/Coach, one line
ERRATUM V-10 Path D = 68.23 in binary64, not 68.24 as written (Δ $2.41)        this handoff, E-1
```

---

🥄 *Evidence, not engine. The desktop's figures are kept as history; Frank's rules are the target; Heather's pen is the gate.*

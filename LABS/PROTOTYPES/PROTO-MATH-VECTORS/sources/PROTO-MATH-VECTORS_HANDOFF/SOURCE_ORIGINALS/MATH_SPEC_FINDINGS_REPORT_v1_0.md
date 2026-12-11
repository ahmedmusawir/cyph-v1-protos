# MATH_SPEC FINDINGS REPORT (v1.0)
## JARVIS Gate Review — Reimbursement Engine Extraction, pharmacybooks-desktop

**Project:** Cyber Pharma v1
**Document type:** Architect gate review + findings synthesis
**Version:** 1.0 — 2026-08-09
**Author:** JARVIS (Architect), reviewing Claudy's 8-document MATH_SPEC extraction
**Inputs reviewed:** MATH_SPEC-01 through MATH_SPEC-08 (~29,200 words), extraction plan, completion report
**Gate verdict:** **PASSED — extraction approved for downstream use.** Evidence discipline held throughout. Two trivial cross-reference errors noted (§7); nothing material.

---

## 1. OPERATOR BRIEFING — What This Means In One Page

The mission was insurance against *us* losing edge cases in the port. What it found instead: **the desktop application disagrees with itself about money, in six different ways, on live paths that real customers hit every day.**

The engine is not one calculator. It is **six parallel implementations** (labeled A–F) that trigger from different user actions — importing a file, editing a field, running the Medicaid workflow, rendering a dashboard tab — and they do not agree on the dispensing fee, the sign of "owed," whether quantity multiplies WAC prices, or which source decides brand vs generic.

**Strategic consequence #1 — Phase 5's parity gate is redefined.** "Match the desktop" was the acceptance gate. There are six desktops. The gate must become: **match the desktop's *intended* behavior, as defined by Frank's answers to five blocking questions.** Those five answers (§6) effectively author the true engine specification. Until Frank answers, the port has no single target.

**Strategic consequence #2 — the web version becomes the pitch, not the apology.** Every finding here is framed to Frank as: *"Your desktop grew six variants of the math over a decade of patches. The web version will be the first single-source-of-truth edition of your engine — and you get to rule on what the truth is."* This is a value story, not a bug report.

**Strategic consequence #3 — three findings reach beyond Phase 5** into Phase 3 schema decisions and Phase 4 pipeline design (§5). The biggest: nothing in the desktop records which reference-data vintage priced a claim, making historical numbers unreproducible. Our schema fixes this at birth, nearly for free.

**Immediate actions:** (1) the five blocking questions go to Frank in the next batch email, alongside his two still-pending items; (2) three schema requirements flow into the Phase 3 DATA_CONTRACT; (3) the 21 test vectors are banked as the seed of the Phase 5 parity harness.

---

## 2. GATE REVIEW — Quality Assessment of the Extraction

| Criterion | Verdict |
|---|---|
| Evidence discipline (file:line on every claim) | ✅ Held throughout all 8 docs |
| EVIDENCE / INFERENCE / CLAIM / GAP labeling | ✅ Consistently applied; INFERENCE never masquerades as EVIDENCE |
| Both-paths tracing on divergences (directive #2) | ✅ 11 divergence registers; every formula path-tagged |
| Test vectors verified before written (directive #3) | ✅ 21 vectors, computed via scratch script; divergent vectors show both outcomes |
| tools/ sweep (directive #4) | ✅ Highest-yield directive — 4 major findings exist only there |
| Flag-don't-guess | ✅ 21 questions + 7 explicit unknowns; zero silent resolutions |
| No synthesis / no "improved" formulas | ✅ Doc 06 §9 even *warns against* fixing float math in the port |
| Internal consistency across the 8 docs | ✅ Cross-references check out (2 trivial exceptions, §7) |

**Confidence grades used below:** **[E]** = EVIDENCE (cited code, verified) · **[I]** = INFERENCE (reasoned from evidence) · **[G]** = GAP (could not be determined) · **[Q]** = QUESTION (only Frank can answer).

---

## 3. THE VERIFIED DIVERGENCE REGISTER

### Tier 1 — Changes money on live paths (all [E], all worked in doc 07)

| # | Finding | Magnitude | Paths |
|---|---|---|---|
| F-1 | **Dispensing fee is $10.64 on five paths, $11.85 on the edit-recalc path.** Nine fee sites total; the 11.85 site's comment falsely claims parity. Editing any field on a claim silently re-prices it $1.21 higher. | $1.21/claim per edit | C vs A/B/D/E/F |
| F-2 | **"Owed" is sign-inverted on the import path.** Import stores `max(paid − expected, 0)` — a genuinely underpaid claim stores **$0.00 owed**. Every other path stores `expected − paid` (the real figure). Which number is on disk depends on which code touched the claim last. | Entire owed amount ($9.14 → $0.00 in V-13) | A vs B/C/D/F |
| F-3 | **The Medicaid workflow drops the quantity multiplier for WAC-priced claims.** A 90-unit GWAC claim: $118.64 expected everywhere else, $11.84 there — a real $18.64 underpayment reads as an $88.16 *overpayment*. Two docstrings in the same file contradict each other on whether this is intended. | ~10× on the worked example; grows with qty | E vs all |
| F-4 | **Brand-vs-generic source differs when AAC is present.** Per-record path trusts the WAC file's indicator; import path trusts only the claim's flag. Same claim, same day: $8.32 apart (V-21). | $8.32 on one 90-unit claim | A vs B |
| F-5 | **Blank WAC generic indicator → treated as brand by the batch-repair path** (4% reduction applied); other paths fall back to the claim flag. | 4% of benchmark ($2.40 in V-10) | D vs A/B |
| F-6 | **PBM matching is two incompatible algorithms.** Import: field-by-field, most-specific-wins, ignores `matching_type`. Per-record: key-string equality, requires `matching_type`. A NULL matching_type row is invisible to one and fully active in the other. The BIN 004146 rule works **only if someone hand-typed `4146` into the spreadsheet's pbm_key cell** [Q — the load-bearing unknown]. | Tab membership / claim pursuit | A vs B |

### Tier 2 — Structural hazards for the port (selected; [E] unless noted)

- **No Decimal anywhere.** Money runs on IEEE-754 floats end-to-end. 33 rounding/truncation ops catalogued; the WAC per-unit is *truncated* at 5dp in SQL while every Python rate op *rounds* (banker's) at 5dp. Nine floor sites, zero epsilon guards. Doc 06 §9's ruling stands: **the port must reproduce float behavior for parity, including its imperfections** — fidelity first, correctness debates go to Frank.
- **Rate is rounded to 5dp BEFORE qty multiplication.** A naive port carrying full precision drifts by a cent in both directions (V-16). This is the #1 silent-parity-killer.
- **Fee added before the floor, all nine sites, consistent** ✅ — one thing the engine does uniformly.
- **Reversals, partial fills, negative quantities, days supply: DO NOT EXIST** [G]. A −90 qty produces a *positive* $7.13 "owed" (V-14). The importer is the only wall, and it has none.
- **`Manual Override` and `Legacy` method values are live but undocumented**, and the import path silently overwrites manually-corrected rates.
- **Cash detection overrides a valid PBM match** when the insurance-description field is blank (V-19) — claims vanish from every dollar tab.
- **Six independent computations of `normalized_bin`; two functions NAMED `normalize_bin` with opposite behavior** (strip vs pad). Excel-apostrophe contamination (`'004146`) defeats the isdigit guard and silently unmatches claims.
- **Column-mapping trap:** a source column headed "Payment" loads as *total_paid* (the original payment), not as a check payment; 70%-similarity fuzzy matching can bind near-miss headers to wrong fields.

### Tier 3 — Vestigial/dead code (confirm with Frank before discarding)

Wait-for-AAC heuristic (computed, logged, discarded — only wall-clock read in the pricing path); a third, date-blind AAC lookup with no located caller; commented-out portal scraping; the unreachable 11.85 default parameter; a botched find-and-replace conditional that can never run.

---

## 4. THE POINT-IN-TIME RULING (the Phase 4 sleeper question — ANSWERED)

**The engine is point-in-time in intent, current-state in effect.** [E for mechanics, I for the synthesis]

- AAC, FUL, WAC lookups all correctly filter as-of-dispense-date (SQL `<=` predicates; `merge_asof(direction='backward')`). The date logic is right and consistently written.
- **But the store it queries is mutable and unstamped:** FUL and AAC syncs run `DELETE FROM` + repopulate, destroying the history the as-of lookup depends on. PBM and Medicare matching are current-state only — no date dimension at all.
- **Nothing on a claim records which reference row priced it.** `last_calculated` says *when*, never *against what*. A `wac_reference.upload_date` column exists and is never read.
- Path B can even price from a WAC row effective *after* the fill date (fallback query); Paths A/D cannot.
- Net: re-pricing an old claim after a reference sync can legitimately produce different money, and the record cannot show why. **Reproducibility is an illusion.**

**This answers Phase 4 Gap 1** (effective-dating vs snapshot-stamping): the desktop *intends* effective-dating. Our design supersedes rather than copies: **effective-dated, append-only reference tables (never truncate-and-reload — already Phase 4 doctrine) PLUS a reference-vintage stamp on each claim row at enrichment time.** That combination gives Frank something his desktop never had: provable, reproducible historical numbers — an ALDOI-filing superpower.

---

## 5. WHAT FLOWS INTO WHICH PHASE

**Phase 3 (now — into the DATA_CONTRACT):**
1. Claims table carries **reference-provenance columns** (the vintage stamp: which AAC/FUL/WAC row or dataset version priced this claim). Cheap at birth, impossible to retrofit honestly.
2. **`medicaid_method` becomes a constrained vocabulary** (enum/CHECK): AAC, FUL, GWAC, BWAC, Take Action, Manual Override — ending the desktop's unenforced string scatter.
3. All money columns **NUMERIC** (already schema law) — and the port's float-fidelity requirement lives in the *calculation* layer, not the storage layer.
4. `system_config` seeds one fee value (whichever Frank rules) with per-state keying per Q8 — killing the nine-site scatter permanently.

**Phase 4 (reference pipeline):**
- Append-only + effective-dated + versioned tables (confirms existing doctrine; the desktop's DELETE-and-reload is the cautionary tale).
- The **NDC normalizer and BIN normalizer** become single Postgres functions with two callers each — the desktop's six-way normalization scatter is the disease this cures.
- PBM table gets `matching_type` NOT NULL + a validated, computed key — no hand-typed load-bearing spreadsheet cells.

**Phase 5 (the port):**
- **Parity target = Frank's five rulings, not "the desktop."** The parity harness runs the 21 banked vectors + golden dataset against the *blessed* behavior; known desktop divergences become documented expected-differences, not failures.
- Port requirements from doc 06 §9 adopted verbatim (float fidelity, 5dp-before-multiply, fee-before-floor, no epsilon guards).
- Import hardening the desktop lacks: reject/flag negative quantities, define reversal handling (per Frank's Q-07 answer), kill the "Payment"-column mapping trap.

---

## 6. THE FRANK QUESTION SET (curated for the batch email)

**The five blockers** (port cannot be built without these):

1. **The fee** — "Is the correct Alabama Medicaid dispensing fee $10.64 or $11.85? Was there a fee change at some point — and should older claims keep the old fee or re-price?"
2. **Owed direction** — "The Owed column should show money the PBM still owes you — positive when underpaid — correct?" (Near-certain yes; one sentence to confirm and we discard the import-path variant.)
3. **WAC × quantity** — "When a claim is priced from WAC instead of AAC, is expected payment still quantity × rate + fee? Or is there a real Medicaid rule where WAC claims pay a flat per-prescription amount?"
4. **Brand/generic authority** — "When the WAC file and the pharmacy system disagree on whether a drug is generic — which wins?"
5. **The hand-typed key** — "Does your pbm_info spreadsheet have a `pbm_key` column someone fills in by hand? (If yes, that column is load-bearing and a typo silently unmatches a PBM.)"

**Riders in the same email:** the two still-pending items (cloud access / golden dataset upload; PBM-corrections ownership). **Held back:** the other 16 questions — resolvable during the build, delivered later in context, not worth diluting the five.

**Framing (locked):** *"We've finished a deep study of your calculation engine. To rebuild it as one single source of truth, there are five business decisions only you can make."* Never "we found bugs."

---

## 7. GATE DISCREPANCY NOTES (JARVIS vs the extraction — full disclosure)

1. **Trivial:** Doc 01 §7.2 calls the qty-multiplier conflict "doc 08's headline question (Q-01)" — it is **Q-03** in doc 08 (Q-01 is the fee). Cross-reference slip; both documents' substance is consistent.
2. **Trivial:** Doc 03's change-impact table counts "floor-to-cent" at 8 sites; doc 06's inventory establishes **nine**. Doc 06 is the authority (it is the precision document).
3. Completion report's claims verified against the documents themselves: six-path structure ✅, nine fee sites ✅, 33 rounding ops ✅, 21 vectors ✅, both-paths tracing ✅. **No material claim in Claudy's summary failed verification.**

---

## 8. RECOMMENDED FIRING ORDER

1. **Ship the Frank batch email** (five blockers + two pending riders). His one-week clock is the program's longest fuse; it burns entirely inside Phase 3's build window.
2. **Fold §5's Phase-3 items into the Phase 3 packet** (which itself follows the plan-v3.1 rewrite already queued).
3. **Bank doc 07's vectors** into the future parity-harness folder; they are the Phase 5 TEST_PLAN's seed.
4. **Restore the FRANK_DESKTOP-* archive** into `_EXTRACTIONS/ARCHIVE_FRANK_DESKTOP/` from Tony's backup (post-mission housekeeping ruled earlier; RECOVERY.md already corrected by Claudy).
5. When Frank's answers land: **update MATH_SPEC-08 with rulings**, promote the blessed behaviors into the Phase 5 packet, and the port finally has its single target.

---

## Version History

| Version | Date | Changes |
|---|---|---|
| 1.0 | 2026-08-09 | Initial gate review and findings synthesis. Extraction PASSED. Parity-gate redefinition declared. |

---

🥄 *Stark Industries — the desktop taught us the math; Frank's five answers will teach us the truth. Port from the blessed spec, never from vibes.*

# PROTO-PDF (#5) — candidate handoff v1.0

**Start here.** A local report preview, a balance filter and a PDF export, built on invented claim results. **This is a candidate. The QA Lead has not verified it. Closure is the QA Lead's and is not claimed here.** Nothing here is a Gate Q certificate or a product-readiness claim.

- **Synthetic:** one invented pharmacy, invented claim numbers, dates and amounts. No pharmacy, patient, claim or PBM data.
- **Local:** files in, files out. No database, no network, no environment file, no email.
- **Placeholder brand:** the logo is a placeholder, the colours are approximations from the sample, the typeface is Liberation Sans because Inter is not installed.

Built 2026-12-09 by Claudy (Engineering Executor) under the QA Lead's build order, issued on the Director's instruction. No Architect contract file exists; `CONTRACT.md` is the build order transcribed by the Engineer, with the QA Lead's two files in `QA_RECORDS/`, unchanged.

## Look first

- `samples/mixed/all/preview.html`: the preview. Use the three filter links at the top, then "Export PDF".
- `samples/mixed/all/report.pdf`, `samples/mixed/positive/report.pdf`, `samples/mixed/negative/report.pdf`: the three filters.
- `samples/none_positive/positive/report.pdf`: an empty result.
- `samples/pages3/all/report.pdf`: three pages.
- `samples/stress/all/report.pdf`: a very long pharmacy name and amounts over $100,000.00.
- `reference/OWEDBOOK_PHARMACY_REPORT_SAMPLE_BRANDED.pdf`: the design reference.

## Read in this order

1. `FINDINGS.md` — what was shown, what was not, the PDF engine and its limits.
2. `ENGINEERING_REPORT.md` — what was built, the tools found, how the expected results were made, P-1 to P-20 mapped to evidence, results, controls, my mistakes, gaps.
3. `OPEN_DECISIONS.md` — what is not decided, and what the Director must decide.
4. `DESIGN_CHECKLIST.md` — the written comparison with the sample. Not an automated check.
5. `PHASE_6_TRANSFER.md` — what the next phase gets and must not assume.
6. `RESTORE_WITHOUT_REPOSITORY.md` — commands and expected results for a clean verification.

Reference: `CONTRACT.md`, `DEPENDENCIES.md`, `generate.py` and `generator/`, `settings/report_settings.json`, `assets/`, `fixtures/`, `expected/`, `scripts/`, `evidence/` (see `evidence/README.md`), `QA_RECORDS/`.

## Result of the engineer's run

| Check | Result |
|---|---|
| Suite, run 1 | 1,039 of 1,039 checks (43 for each of 24 cases, plus 7); 12,033 value comparisons inside them |
| Suite, run 2 | 1,039 of 1,039; the 74 outcome files identical to run 1 |
| Suite after the controls | 1,039 of 1,039; outcome files identical to run 1 |
| Every filter, all eight fixtures | count, three cards and ordered claim rows equal to the independent expected files, in the preview and in the PDF's text |
| Cards reconcile | to the cent in all 24 cases, with 13 unpriced claims across the fixtures |
| Pages | every claim exactly once at 3 pages, at a last page filled exactly (34 claims), and at one more (35) |
| Empty result | "No claims match this filter.", 0 claims, three cards $0.00, one valid page |
| Amounts | "+", "-", "$0.00"; never a signed zero; right-aligned; tested at +$1,234,567.89 and -$1,000,000.00 |
| Fonts | two fonts in each PDF, both embedded subsets; US Letter |
| Repeat export | identical extracted text, page count and preview in all 24 cases |
| Label change | five entries changed in the settings file appear in preview and PDF, no code edit |
| Control 0: wrong expectation | caught |
| Control 1: cards from all rows | caught on 9 named checks |
| Control 2: zero let into Positive | caught on 7 named checks |
| Control 3: sign flipped | caught twice: by the generator's own self-check (3a), and by the suite by value with that self-check disabled (3b, 9 named checks) |

## Verify this copy

Without Python or any PDF tool:

```
sh scripts/verify_offline.sh
```

Expected last line: `VERIFY_OFFLINE: ALL OK`.

Full run (Python 3 and poppler-utils; about one minute):

```
sh scripts/run_all.sh /some/new/evidence/dir
```

Expected last line: `RUN_ALL: ALL OK`.

## Known gaps, stated up front

- **The look is not verified by a machine.** A written checklist and the Director's eye. Logo placeholder, approximate colours, a different typeface from the sample.
- **I did not open the preview in a browser.** Its content was checked by parsing it.
- **The PDF engine is the module's own small writer.** It has run on one machine. Whether it can run on the product's server is untested. It is not a product recommendation.
- **The PDFs are not tagged** for screen readers.
- **Storage, per-pharmacy access, email and appeal filing were not built.**
- **One runtime only:** Python 3.12.3, poppler 24.02.0.
- **Five contract readings are mine** where the contract is silent (`CONTRACT.md` section 9).
- **Six things went wrong during the build,** all in my layout, suite or documents; none changed an expected result. See `ENGINEERING_REPORT.md` section 7.
- **All wording is draft, pending Frank.**

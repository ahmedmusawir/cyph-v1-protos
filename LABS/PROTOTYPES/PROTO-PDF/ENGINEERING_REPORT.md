# PROTO-PDF (#5) — Engineering report, candidate v1.0

Built 2026-12-09 by Claudy (Engineering Executor) under the QA Lead's build order issued on the Director's instruction. **This is a candidate. It has not been verified by the QA Lead. Closure is the QA Lead's and is not claimed.**

## 1. What was built

| Part | Where | What it does |
|---|---|---|
| Generator | `generate.py`, `generator/` | Reads one fixture and one filter. Writes `preview.html` and `report.pdf` from the same selected rows. |
| Numbers and words | `generator/report_model.py` | Whole cents as integers. One difference rule. One selection feeds rows, count and cards. Returns ready-to-print text. |
| PDF writer | `generator/pdf_writer.py` | US Letter pages with real text in an embedded font subset. Python standard library only. |
| PDF layout | `generator/render_pdf.py` | Page 1 with full header and cards, 12 rows. Later pages with compact header, 22 rows. |
| Preview | `generator/render_preview.py` | One static HTML file per filter, with links to the other two filters and to the PDF. No script, no network address. |
| Wording | `settings/report_settings.json` | Every label, note and message. |
| Brand assets | `assets/` | Two font files with licence, approximate colours, hashes in `assets/ASSETS_SHA256.txt`. No logo file: a placeholder is drawn. |
| Fixtures | `fixtures/` | Eight invented claim files, 150 claims in all. |
| Expected results | `expected/` | Per fixture and filter: count, three totals, pages, ordered claim rows. Made by shell and `awk`. |
| Suite | `scripts/run_suite.py` | Runs the generator as a separate program, reads the preview file and the text inside the PDF, compares with the expected files. |
| Controls | `scripts/run_controls.py` | One wrong expectation and the planted defects, each on a temporary copy. |
| Samples | `samples/` | Preview and PDF for all 24 fixture-and-filter cases. |

The preview is three static files per fixture, one per filter. "Switching filters" is following a link from one file to another. There is no preview server.

## 2. Tools found on the VM, and the engine chosen

The order said to report first what was already installed. Nothing was installed.

| Tool | Version | PDF-capable? | Used? |
|---|---|---|---|
| Python | 3.12.3 | By writing the file format directly | **Yes: the engine** |
| poppler-utils (`pdftotext`, `pdfinfo`, `pdffonts`) | 24.02.0 | Reads PDFs | **Yes: the suite's reader** |
| Google Chrome | 158.0.8127.107 | Yes, prints HTML to PDF | No |
| Firefox | 155.0.1 | Yes | No |
| Playwright Chromium | build 1217, in `~/.cache/ms-playwright` | Yes | No |
| pycairo / cairo | 1.25.1 / 1.18.0 | Yes | No |
| Ghostscript | 10.02.1 | Converts and checks PDFs | Once by hand, to confirm a PDF parses |
| Node | 22.14.0 | Only with a library; none found for PDF | No |
| wkhtmltopdf, WeasyPrint, ReportLab, fpdf, LaTeX, LibreOffice, pandoc, Typst | not installed | | |

Fonts: Inter (the sample's typeface) is **not installed**. Installed: Liberation Sans, DejaVu Sans, Noto Sans, Nimbus Sans and others. No logo file was in `~/Downloads`.

**Engine: the module's own PDF writer, in Python's standard library.** Reasons:

1. **No network, provably.** A browser can make background requests when it starts. I could not show that it stays silent without privileges I do not have. The writer has no network code, and the suite scans for it.
2. **Replay from the ZIP.** The QA Lead needs only Python and poppler. Chrome or pycairo would have to exist on her machine in a version that paginates the same way.
3. **Exact page control.** The criteria need a last page filled exactly and one row more. The writer places every row itself, so the page a row lands on is a stated rule (12, then 22), not a browser's decision.
4. **Same output every time.** No clock, no random value; two exports are byte-identical on this machine.

What this choice costs is in section 9 and in `FINDINGS.md` section 4. Chrome was the realistic alternative and may be the better product choice; that is OP-5.

The typeface is Liberation Sans 2.1.5, copied from the installed package into `assets/fonts/` with its licence (SIL Open Font License 1.1; embedding field `fsType` 0).

## 3. How the expected results were made independently

- **Method:** `expected/make_expected.sh`: POSIX shell, `awk` and `sort`. No Python. It turns "24.50" into 2450 by deleting the point from the text, so no fraction is ever held. It applies the contract's rules itself: difference, the three selections, the order, the totals over priced claims, and the page rule.
- **It shares no code** with the generator (Python) or with the suite's reader (Python). The suite has its own formatting of amounts and dates, and that formatting is checked against 17 strings typed by hand (`expected/display_cases.csv`).
- **Order of work:** fixtures and expected files were written and hashed at 2026-12-09T01:57:52Z into `expected/FROZEN_BEFORE_GENERATOR_SHA256.txt` (67 files). At that moment `generator/` and `scripts/` were empty directories. The first generator file was written after that. The evidence for the order is that file's timestamp line and my word; there is no independent witness.
- **Since then:** none of the 67 files has changed. The suite checks this on every run (`global.expected_and_fixtures_unchanged_since_freeze`), and `run_all.sh` step 3 rebuilds all 48 expected files from the fixtures on a temporary copy and compares them byte for byte.
- **Hand check:** for `mixed`, positive differences 12.15 + 5.50 + 8.50 + 20.00 + 0.01 = 46.16; negative 3.76 + 7.25 + 0.01 = 11.02; net 46.16 - 11.02 = 35.14. These agree with the `awk` output.

## 4. Fixtures

All invented. Pharmacy "Example Community Pharmacy, Store DEMO-01" as on the sample; claim numbers with made-up prefixes.

| Fixture | Claims | Positive / negative / zero / unpriced | Why it exists |
|---|---|---|---|
| `mixed` | 12 | 5 / 3 / 2 / 2 | Mixed signs, zeros, unpriced; two tied fill dates; fills page 1 exactly |
| `float_trap` | 5 | 2 / 1 / 1 / 1 | Amounts that binary floating point gets wrong |
| `none_positive` | 6 | 0 / 3 / 1 / 2 | Positive filter is empty |
| `no_claims` | 0 | | Every filter is empty; no unpriced line |
| `stress` | 8 | 3 / 3 / 1 / 1 | A 179-character pharmacy name; +$100,000.00, -$100,000.00, +$1,234,567.89, -$987,654.32, -$1,000,000.00; an estimate of exactly $0.00 |
| `pages3` | 50 | 21 / 20 / 4 / 5 | Three pages (12 + 22 + 16); dates across a year end |
| `lastpage_full` | 34 | 12 / 20 / 1 / 1 | All Claims fills page 2 exactly (12 + 22); Positive fills page 1 exactly |
| `lastpage_plus1` | 35 | 13 / 20 / 1 / 1 | One more: one row alone on page 3; Positive puts one row on page 2 |

**The float trap, stated exactly.** With binary doubles, summing in report order:

| Filter | Total | Float sum | Cut to cents | Exact |
|---|---|---|---|---|
| All | Recorded Paid | 9.389999999999999 | $9.38 | $9.39 |
| All | Estimated minimum | 9.389999999999999 | $9.38 | $9.39 |
| All | Net | -7.77e-16 | prints as "-$0.00" | $0.00 |
| Positive | Estimated minimum | 0.8999999999999999 | $0.89 | $0.90 |
| Positive | Net | 0.29999999999999993 | $0.29 | $0.30 |
| Negative | Estimated minimum | 8.2 (times 100 is 819.9999999999999) | $8.19 | $8.20 |

The cent error appears when a float is **cut** to cents (`int(x * 100)`), which is a common way to make that mistake. If the float is **rounded** to the nearest cent instead, doubles give the right cents for amounts of this size; a rounding error of a cent needs totals near ten trillion dollars. The sign error on the All Claims net appears either way. The suite confirms the trap is real on every run (`global.float_trap_is_real`).

## 5. Acceptance criteria, each mapped to its evidence

Check names are in `evidence/run_2026-12-09/run1/outcomes/checks.csv`. A name such as `pdf.rows` exists once per case, 24 times.

| Criterion | How it is met | Evidence |
|---|---|---|
| **P-1** one number, one sign rule | One function, `difference()`, in `report_model.py`. Positive is > 0, Negative is < 0, zero under All only. The third note line says "Balance" is the same number. | `preview.rows`, `pdf.rows`, `preview.claim_ids`, `pdf.claim_ids`, `pdf.signed_amounts`; controls 2, 3a, 3b |
| **P-2** exact money | Integers of cents from text. No float, no division, no rounding in the model. | `float_trap` cases; `global.float_trap_is_real`; `global.source_scan_no_float_no_network` (a text scan, see section 9) |
| **P-3** cards reconcile, count = rows | Checked from the values read out of the preview and out of the PDF, not from the generator. | `preview.reconcile`, `pdf.reconcile`, `preview.count`, `pdf.every_page_items` (count on each page) |
| **P-4** a filtered total says so | Header: "Figures cover claims with a positive balance only." Each card: "Positive balances only". Same for Negative. | `preview.filter_scope`, `preview.scope_says_filter_only`, `pdf.page1_full_header_and_cards`, `pdf.every_page_items`. Separate under- and overpaid totals: recorded as OP-9, not built |
| **P-5** unpriced claims | D-P1 as approved. 13 unpriced claims across the fixtures; every fixture but `no_claims` has at least one, and `mixed`, `none_positive`, `pages3` have two or more. Never shown as $0.00. | `preview.unpriced_line`, `pdf.unpriced_line`, `pdf.signed_amounts` (an unpriced row must read "Not priced" twice and carry no "$"), reconcile checks |
| **P-6** expected first, different method | Section 3. | `global.expected_and_fixtures_unchanged_since_freeze`; `run_all.sh` step 3 |
| **P-7** PDF matches preview, by machine | The suite parses `preview.html` and the output of `pdftotext` on `report.pdf`. Both are compared with the expected file row by row and total by total, and with each other. | `preview.*`, `pdf.*`, `preview_equals_pdf`; `outcomes/extracted/` holds what was read |
| **P-8** every claim exactly once | Page-by-page claim lists compared with the expected page of each claim. A row that was split would not read as a whole line and would fail. | `pdf.each_claim_once`, `pdf.claims_per_page`, `pdf.pages` on `pages3` (3 pages), `lastpage_full` (34 = 12 + 22), `lastpage_plus1` (35) |
| **P-9** controls | Section 6. | `evidence/run_2026-12-09/controls/` |
| **P-10** what every page shows | Page 1: full header and cards. Later pages: compact header. Every page: pharmacy name, title, filter, column headers, "Page X of Y", generated-on. | `pdf.every_page_items`, `pdf.page1_full_header_and_cards`, `pdf.later_pages_compact` |
| **P-11** signed amounts | "+", "-", or "$0.00" with no sign, on the Difference column and the Net card only. Paid and estimate never signed. Right-aligned, measured from the word positions in the PDF. | `pdf.signed_amounts`, `pdf.no_signed_zero`, `pdf.amounts_right_aligned`, `stress` cases, `global.checker_formatting_matches_hand_typed` |
| **P-12** long pharmacy name | Wraps to two lines, then shortens with "...". | `stress` cases: `pdf.no_text_overlap`, `pdf.nothing_off_sheet`, `pdf.every_page_items` |
| **P-13** empty result | "No claims match this filter."; "0 claims"; three cards $0.00; one page. | `none_positive.positive.*`, `no_claims.*`: `preview.empty_message`, `pdf.empty_message`, card and page checks |
| **P-14** order, and the year | Fill date, then claim ID. Fixture files are scrambled and have tied dates. Dates print as "Jun 04, 2026". | `preview.claim_ids`, `pdf.claim_ids`, `global.fixtures_exercise_sort_and_ties`, `pdf.dates_print_year` |
| **P-15** honest limits | `FINDINGS.md` | |
| **P-16** design reference | In `reference/`, unchanged, hash checked offline. | `DESIGN_CHECKLIST.md`: a written checklist, **not an automated check** |
| **P-17** wording in one place | `settings/report_settings.json`. The test changes five entries in a copy and passes it with `--settings`; code hashes are compared before and after. | `global.label_change_reaches_preview_and_pdf`; the changed preview and PDF are kept in `evidence/run_2026-12-09/run1/work/label_test/` |
| **P-18** no patient information | Five columns, none a drug or a patient. | `pdf.no_drug_or_patient_column`, `preview.columns`; OP-11 |
| **P-19** offline and repeatable | No network address in the preview; fonts embedded; US Letter; generated-on is an argument. | `preview.no_network_address`, `pdf.fonts_embedded`, `pdf.page_size`, `repeat_export_identical`; `evidence/run_2026-12-09/sample_font_listing.txt` |
| **P-20** package standard | This package. | `scripts/verify_offline.sh`; the clean-extraction transcript delivered beside the ZIP |

## 6. Results of the engineer's run

Full transcript: `evidence/run_2026-12-09/RUN_ALL_TRANSCRIPT.txt`.

- **Checks per run: 1,039.** That is 43 checks for each of 24 cases (8 fixtures by 3 filters) plus 7 checks that are not per case. Inside those checks the suite made **12,033 single value comparisons**.
- **Run 1: 1,039 passed, 0 failed. Run 2: the same. The 74 outcome files of the two runs are identical.**
- **Run 3, after the controls: 1,039 passed, outcome files identical to run 1.**
- **Samples:** the 24 shipped PDFs carry the same text as the run's own exports. All 48 fonts in them (two per file) are embedded subsets.

**Controls.** Each ran on a temporary copy. The real files' combined hash was the same before and after.

| Control | What was changed | Suite result | Caught on |
|---|---|---|---|
| 0 wrong expectation | Expected net for `mixed` Positive, 4616 to 4617 cents | 3 of 1,039 failed | `mixed.positive.preview.card_net`, `mixed.positive.pdf.card_net` (shows +$46.16, expected +$46.17), and the freeze check |
| 1 cards from all rows | `card_rows` taken from all claims instead of the selected rows | 118 failed | 9 named, for example `mixed.positive.pdf.card_paid` shows $808.40, expected $606.25; `mixed.positive.pdf.reconcile` |
| 2 zero in Positive | `> 0` changed to `>= 0` | 91 failed | 7 named, for example `mixed.positive.pdf.claim_ids` gains MX-0005 and MX-0010; `mixed.positive.preview.count` shows "7 claims", expected "5 claims"; `none_positive.positive.pdf.empty_message` |
| 3a sign flipped | `estimate - paid` changed to `paid - estimate` | 43 of 241 failed | The generator's own self-check refuses to write a report whose cards do not reconcile, so the suite fails on `generator.ran` for every case with a priced claim (3 named) |
| 3b sign flipped, self-check flipped too | The same, and the self-check changed to agree with it | 281 failed | 9 named, for example `mixed.all.pdf.rows` shows -$12.15, expected +$12.15; `mixed.all.pdf.card_net` shows -$35.14, expected +$35.14; `mixed.positive.pdf.claim_ids` |

Control 3 was run twice on purpose. With the sign alone flipped, the generator stops itself, which is a good thing but does not show that the suite reads values. Control 3b removes that protection so that only the suite stands in the way; the suite catches it by value.

## 7. My mistakes and their corrections

1. **Layout, before the suite existed.** Rows on later pages started 2 points too low, so 22 rows ran past the table area. The renderer's own assertion stopped the first trial export of a multi-page file. I moved the column band up 2 points.
2. **Text fitting, found by reading my code before any run.** Eight calls shortened text for a smaller type size but drew it at the original size. I changed them to shorten only.
3. **First suite run: 1,037 of 1,039.** Both failures were faults in the suite, not in the generator. Kept in `evidence/development_runs/run1_two_suite_faults/`.
   - The source scan looked for the word "environ" and matched "environment" in a comment. It now looks for `os.environ` and `getenv`.
   - The label test changed "Difference vs. Paid" and then failed because the old words still appeared, correctly, inside the third note line. The test now changes that note as well.
   - No expected file was changed. The second run passed 1,039 of 1,039.
4. **Two unclear messages in the suite**, found while reading the control logs: a failed "each claim once" check did not list unexpected claims, and a generator crash printed several lines. Both now print one clear line.
5. **A wrong count in `run_all.sh`:** it said 48 sample files were listed; it had counted separator lines. It now says 24.
6. **A version I had not checked.** I first wrote the font version into `DEPENDENCIES.md` from memory. I then read it from the font file and the package record (2.1.5) and corrected the sentence.

## 8. Runtime

Python 3.12.3; poppler 24.02.0; mawk 1.3.4; GNU coreutils 9.4; Linux 7.0.0-43-generic. Recorded per run in `runtime_versions.txt` and `runtime.txt`. Only this one runtime has been tried.

## 9. Gaps and things I could not do

- **I have not seen the preview in a browser.** Opening a browser was outside what I could show to be network-free. The preview was checked by parsing it, which proves its content, not its look. The PDFs I did look at, as page images. The Director should open `samples/mixed/all/preview.html`.
- **The PDF engine has not run on the product's server,** or on any machine but this one.
- **"No floating point" is shown by design and by a text scan** of two files for the words `float`, `round(`, `Decimal` and a division sign. A scan is weak evidence. The stronger evidence is the float-trap fixture passing to the cent.
- **Overlap and alignment are measured from word boxes reported by `pdftotext`.** That covers text against text. It does not check text against the edges of cards or the table band.
- **"Readable page breaks" is partly judgment.** The machine checks that no row is split, lost or repeated and that headers repeat. Whether a page looks readable is for the reader. A single row alone on a last page is allowed.
- **"Stable on ties"** is met by a complete order (date, then ID), and claim IDs cannot repeat, so no two rows can tie completely.
- **The order of work (expected before generator) rests on a timestamp I wrote and on my word.**
- **The PDFs are not tagged.** `pdfinfo` reports "Tagged: no" for every one.
- **Storage, per-pharmacy access, email and appeal filing were not built,** as the scope says.
- **`CONTRACT.md` was typed from pasted text.**

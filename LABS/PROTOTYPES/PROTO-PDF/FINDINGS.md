# PROTO-PDF (#5) — Findings

Candidate v1.0, 2026-12-09. Not verified by the QA Lead. Nothing here is a certificate or a product-readiness claim.

## 1. What was shown

On one machine, with invented data:

1. **One selection of rows drives the claim table, the claim count and all three cards,** in the preview and in the PDF, under All Claims, Positive Balances and Negative Balances.
2. **The cards reconcile to the cent under every filter, with unpriced claims present.** Net Difference = Estimated Alabama Minimum - Recorded Paid = the sum of the listed differences. This was checked from the values read out of the preview file and out of the PDF's text, in all 24 cases.
3. **The exported PDF matches the preview, by machine.** Rows, cards, filter and count read from the two outputs are equal to each other and to expected results made first by an unrelated method.
4. **The sign rule holds.** Difference = estimate minus paid; "+" on a positive, "-" on a negative, "$0.00" with no sign on zero; zero balances appear under All Claims only.
5. **Money is exact.** A fixture that binary floating point gets wrong by a cent on four totals, and prints as "-$0.00" on a fifth, comes out right.
6. **Every claim appears exactly once across pages** at three pages, at a last page filled exactly, and at one row more.
7. **An empty result is a valid one-page PDF** that says no claims match, with a count of 0 and three cards of $0.00.
8. **Wording changes without a code edit.** Five entries changed in a copy of the settings file appear in the preview and the PDF.
9. **The suite can fail.** A wrong expectation and four planted defects were each caught on named checks.

Counts: 1,039 checks per run, 12,033 value comparisons inside them, three runs all passing, outcome files identical between runs.

## 2. What was not shown

- **That the look is right.** "Follows the design reference" is the written checklist in `DESIGN_CHECKLIST.md` and the Director's eye. It is not an automated check. The logo is a placeholder, the colours are approximations, and the typeface is Liberation Sans, not the sample's Inter.
- **That the preview looks right in a browser.** Its content was checked by parsing. I did not open it in a browser.
- **Anything about real data.** Every pharmacy, claim, date and amount is invented.
- **Anything about the product's screens.** The preview is a static file per filter.

## 3. Limits the review asked to be stated (P-15)

- **Storage and per-pharmacy access were not built.** The plan of 28 November was "a report built on the server and stored with access limited to its pharmacy." This prototype proves preview, filter and export on one machine and nothing about storage or access.
- **Accessibility was checked only to this extent:** `pdfinfo` reports "Tagged: no" for every PDF. A screen reader gets no table structure. The text itself is real and can be selected, searched and extracted.
- **Wording and audience await Frank.** The working assumption is that an owner or bookkeeper reviews the report and the owner likely files appeals.
- **Appeal filing is out of scope.**

## 4. The PDF engine

- **Which engine:** the module's own writer, `generator/pdf_writer.py`, 332 lines of Python standard library. It has no version number of its own; its SHA-256 is in `SHA256SUMS.txt`. It writes PDF 1.4 with compressed streams and two embedded TrueType subsets (Identity-H encoding with a ToUnicode map).
- **Run under:** Python 3.12.3 on Linux. Read back with poppler 24.02.0. One PDF was also parsed once with Ghostscript 10.02.1 without error.
- **Can it run on the product's server? Untested.** It needs only a Python 3 interpreter and the two font files, so in principle it runs wherever Python runs. The product is a Next.js application; whether Python is available beside it, and how the two would talk, was not looked at.
- **What this engine does not do:** tagged PDF, images, hyphenation, kerning, right-to-left or non-Latin text, links, PDF/A. It draws only what this report needs. A character missing from the font stops the export with an error rather than printing a blank box.
- **Readers tried:** poppler and Ghostscript only. Not tried: Adobe Reader, Apple Preview, browser PDF viewers, any printer.
- **What it is good for:** it shows the report can be produced with exact page control and no network. It is not a recommendation for the product. A headless browser printing the preview's HTML is the obvious alternative and was not tested, because I could not show a browser stays off the network.

## 5. Other limits

- **One runtime.** Nothing has been run on any other Python or poppler version.
- **Text extraction depends on poppler.** The suite does not depend on spacing, but a very different poppler version could read lines differently. If so, checks would fail, not pass wrongly.
- **Layout limits.** 12 rows on page 1, 22 on later pages. Claim IDs of at most 20 capitals, digits and hyphens. Amounts tested to seven digits before the point. Long text other than the pharmacy name was not tested.
- **Input rules are strict and simple.** Amounts must be digits, a point and two decimals; a negative payment is refused. Real data will need a ruling.
- **The Recorded Paid card leaves out payments on unpriced claims,** as D-P1 says. A reader may take the card for everything the pharmacy was paid. The line under the cards says claims were left out but not how much they were paid.
- **Under All Claims the net can hide large offsetting amounts.** In `stress` the net is -$753,085.93 while underpayments alone are +$1,334,568.39. Showing the two sides separately is OP-9.

## 6. Recorded for others, not built

Separate underpaid and overpaid totals; the dark page background and its printing cost; tagged PDFs; which columns the real report needs and whether any identifies a patient; the audience; all wording. See `OPEN_DECISIONS.md`.

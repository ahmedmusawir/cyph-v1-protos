# QA Lead Review — PROTO-PDF (#5) build scope

**Date:** 2026-12-09
**Issued by:** the QA Lead
**To:** Director, the Architect, the Engineer
**Reviewed:** the Architect's build scope for #5 of 2026-12-09 (pasted text, six points)
**Result:** **Scope accepted with the changes below.** One Director decision is needed before the build (D-P1) and one item must reach me (the design reference, P-16). The Engineer should receive this file and include it unchanged in the package under `QA_RECORDS/`.

## 1. What the scope already gets right

- One selected set of rows drives the detail, the count and all three cards.
- The filter is applied before export and named in the PDF.
- Mixed positive, negative and zero balances with independently expected totals.
- Empty result and multi-page export are both named.
- Labels are drafts and must be easy to change. The audience is recorded as an assumption.
- Local only: no product database, no real pharmacy data, no email.

## 2. Two things to record before the build

**The sign rule already has an owner.** Coach locked it on 20 September: owed is expected minus paid, positive means the pharmacy was paid less and money is still coming, and it is never clamped. On 21 September he asked for a way to view the negatives separately. The scope's note ("Difference equals the estimated Alabama minimum minus the recorded payment") agrees with that ruling. The old desktop demo shows the opposite sign on its Diff column, so this is exactly where a mistake would creep in. P-1 nails it down.

**This is narrower than the prototype planned on 28 November.** That plan was "a report built on the server and stored with access limited to its pharmacy." The scope now proves preview, filter and export on one machine. Storage, access control and whether the PDF engine runs on the product's server are **not** proven by it. The findings must say so (P-15).

## 3. Acceptance criteria changes

### The number and the filters

- **P-1 — One number, one sign rule.** Per claim, in whole cents: difference = estimated Alabama minimum − recorded paid. Positive means paid less than the estimate. "Balance" in the filter names and "Difference vs. Paid" in the column are the same number, and the report says so once. Filters: Positive is difference > 0; Negative is difference < 0; zero is exactly 0.00 and appears under All Claims only.
- **P-2 — Exact money.** Amounts are held and summed as decimal cents. No floating point anywhere. Evidence: a fixture whose float sum would differ from its exact sum by a cent.
- **P-3 — The cards reconcile, under every filter.** Net Difference = Estimated Alabama Minimum − Recorded Paid = the sum of the listed differences, to the cent. Claim count = number of detail rows.
- **P-4 — A filtered total must not read as the whole picture.** Under Positive or Negative, each card and the PDF header state that the figures cover that filter only. Under All Claims the net can hide large underpayments offset by overpayments; record whether the report should also show the two sides separately as an open question for Frank. Do not build it now.

### Claims with no estimate

- **P-5 — Unpriced claims need a rule.** Real results will include claims that could not be priced, where there is no estimate at all. The scope is silent. See D-P1. Whatever is ruled, the fixture includes at least two such claims, they never show as $0.00, and the three cards still reconcile.

### Proof, not eyeballing

- **P-6 — Expected totals are written first and made a different way.** For every filter: count, three totals, and the ordered list of claim identifiers. Produced before the generator runs, by a method that shares no code with it.
- **P-7 — "The PDF matches the preview" is checked by machine.** Text is extracted from the exported PDF and compared, row by row and total by total, with the preview's data and with the expected file. The PDF must therefore contain real text, not a picture of a page.
- **P-8 — Row accounting across pages.** Every expected claim appears exactly once in the PDF. None lost, repeated or split at a page break. Fixtures: three or more pages; a row count that fills the last page exactly; one more than that.
- **P-9 — Planted defects, at least three.** (1) Cards computed from all rows while the table is filtered. (2) A zero balance let into Positive. (3) The sign flipped. Each must fail the suite on named checks; the real code is then restored and the suite passes. Keep a wrong-expectation control as in #4 and #6.

### What the page must show

- **P-10 — Every page carries:** pharmacy name, report title, the active filter, the column headers, "page X of Y", and when it was generated. The cards and totals appear once, in a stated place.
- **P-11 — Signed amounts.** A negative shows a minus sign, never colour alone: the report will be printed in black and white. Zero shows as $0.00 with no sign; "−$0.00" never appears. Two decimals, thousands separators, right-aligned. Test a value of at least $100,000.00 and a negative of the same size.
- **P-12 — Long text.** A long drug name and a long pharmacy name wrap or shorten without overlapping another column or leaving the page.
- **P-13 — Empty result.** Preview and PDF both say plainly that no claims match the filter; count is 0; all three cards show $0.00; the export produces a valid one-page PDF. No crash and no blank page.
- **P-14 — Order.** One stated sort order, the same in preview and PDF, stable when two claims tie.

### Wording, data and the engine

- **P-17 — Wording lives in one place.** All labels and the note sit in one settings file. Evidence: change a label there and both preview and PDF change, with no code edit. "Estimated" stays on the card and on the column.
- **P-18 — No patient information.** Fixtures are plainly invented: pharmacy, claim numbers and dates. The prototype report has no patient-identifying column. Record which columns the real report would need. That answer feeds the open attachment-versus-link decision from #6.
- **P-19 — Offline and repeatable.** No font, script or image is fetched from the network. Fonts are embedded. Page size is US Letter. The generated-on time is supplied to the generator, so two exports of the same input have identical extracted text and page count. Byte-identical files are not required.
- **P-15 — Honest limits.** FINDINGS states: which PDF engine and version was used and whether it can run on the product's server; that storage and per-pharmacy access were not built; that accessibility of the PDF was or was not checked; that wording and audience await Frank; that appeal filing is out of scope.
- **P-20 — Package standard.** As #4 and #6: checksums and sidecar, replay from the ZIP alone, two runs with identical outcome files, runtime versions recorded, a clean-extraction transcript, the sample PDFs for every filter plus the empty and multi-page cases.

### The design reference

- **P-16 — I do not hold the sample.** The "Pharmacy Reimbursement Review" sample is not in the project documents. Send it to me, and include it in the package with its SHA-256. If it contains any real pharmacy or patient detail, it must not go into the ZIP as it is; say so and I will advise. "Follows the design reference" is judged by a short written checklist (logo, colours, header, cards, table columns) and by the Director's eye. It is not an automated check and the findings must not present it as one.

## 4. Decision for the Director

- **D-P1 — Claims with no estimate.** **Recommendation for the prototype:** list them under All Claims only, marked "Not priced" in the estimate and difference columns; leave them out of Positive and Negative; leave them out of all three cards; and print one line under the cards: "N claims not priced, not included in these totals." That keeps the cards reconciling and hides nothing. Frank confirms the product rule later.

## 5. Kept open, outside the prototype's verdict

Final wording of every label and the note. The audience. Any existing template of Frank's. Whether to show underpaid and overpaid totals separately. Columns that would carry patient information. Storage and access control. The server runtime for PDF generation. Attachment versus link. Appeal filing.

## 6. Exit evidence I will grade

1. For each of the three filters and the empty case: count, three totals and claim order equal to the independent expected file, in the preview and in the text extracted from the PDF.
2. Cards reconcile to the cent under every filter, with unpriced claims present.
3. Every claim exactly once across a multi-page PDF, at both page-boundary cases.
4. Every page shows the items in P-10. Signed amounts follow P-11.
5. Three planted defects and the wrong-expectation control caught.
6. A label changed in the settings file appears in preview and PDF.
7. Offline replay and my own run from a clean extraction.

# PROTO-PDF (#5) — CONTRACT v1.0

**How this file was made.** No Architect contract file exists for this prototype. The build order of 2026-12-09 says that the order itself, the Architect's six-point scope quoted in it, and the QA Lead's two files are the contract, and tells the Engineer to transcribe them here. Sections 1 to 8 below are the build order, typed by the Engineer from the pasted text. The two QA Lead files are not retyped: they are in `QA_RECORDS/`, copied unchanged, and they govern over the short summary in section 5.

**Order of authority.** Where the addendum and the review differ, the addendum wins. Where the sample and the scope differ, the scope wins.

| File | SHA-256 | Where |
|---|---|---|
| `QA_LEAD_REVIEW_PROTO_PDF_SCOPE_2026-12-09.md` | `608c7609a8912c953c37a7304e636fa60b2affe55a857e6a2a43ba32eed61b2e` | `QA_RECORDS/` |
| `QA_LEAD_REVIEW_PROTO_PDF_SCOPE_ADDENDUM_01_2026-12-09.md` | `1965579a52cfc855aebebf54803932c632abaa953936883e1611cdb75626f98e` | `QA_RECORDS/` |
| `OWEDBOOK_PHARMACY_REPORT_SAMPLE_BRANDED.pdf` (design reference, fictional data) | `3969cdeb2661e190f9cb65b8ed76e18a39d5631ee0108a1ee249b3786a452147` | `reference/` |

## 1. Issue

Build PROTO-PDF (#5). Issued by the QA Lead on the Director's instruction, 9 Dec 2026.

## 2. The Architect's scope (verbatim)

Use the existing branded Pharmacy Reimbursement Review sample as the design reference. Use synthetic, precomputed claim results. The prototype should demonstrate a local report preview, balance filter, and PDF export.

1. Default to All Claims. Add Positive Balances and Negative Balances. Include zero balances in All Claims only. Filter the preview before export. The PDF should show which filter was active.
2. Use the same selected rows for the claim detail, claim count, and all three summary cards: Recorded Paid, Estimated Alabama Minimum, and Net Difference. Verify that switching filters updates all of them and that the exported PDF matches the preview.
3. Use "Estimated Alabama Minimum" and "Difference vs. Paid" as draft labels. Add this note: "Difference equals the estimated Alabama minimum minus the recorded payment." Keep the wording easy to change after Frank's review.
4. Test mixed positive, negative, and zero balances with independently expected totals. Test every filter, an empty filtered result, and a multi-page export. Check signed amounts, repeated column headers, and readable page breaks.
5. Record the working audience assumption: an owner or bookkeeper reviews the report, and the owner likely files appeals. Frank's confirmation and any existing template are pending. Appeal filing itself is outside scope.
6. Deliver a standalone ZIP with the generator, brand assets, synthetic fixtures, sample PDFs, expected totals, and replay instructions. Keep the prototype local with no product database, real pharmacy data, or email delivery.

## 3. Director decision D-P1 (approved 9 Dec 2026)

Claims with no estimate: listed under All Claims only, marked "Not priced" in the estimate and difference columns; left out of Positive and Negative; left out of all three cards; one line under the cards: "N claims not priced, not included in these totals."

## 4. Boundaries

- Module folder: `LABS/PROTOTYPES/PROTO-PDF/` in `~/NEXTJS/CYBER_PHARMA/cyph-v1-protos`. No git add, commit or push.
- No database of any kind. No network at run time. No env files; do not open the relocated `.env.local`. No gcloud. No email. No real pharmacy or patient data. Do not touch the other prototypes' databases or folders.
- Any preview server binds to 127.0.0.1 only. A static preview file is equally acceptable.
- INSTALL NOTHING WITHOUT THE DIRECTOR. First report which PDF-capable tools and fonts are already on the VM, with versions. If one of them can meet the criteria, use it. If none can, stop and send the Director one specific install request (package, source, why) and wait. Do not fetch fonts or assets from the network.
- Brand assets: use a logo source file only if the Director has placed one in `~/Downloads`. If none is there, use a plain placeholder mark labelled as a placeholder and record it as open. Do not extract the logo from the sample PDF. If the sample's typeface is not installed, use an installed, embeddable typeface and record the difference.

## 5. Acceptance criteria

P-1 to P-20 in the review, as amended by the addendum. In short; the files govern:

- One number, one sign rule, in whole cents: difference = estimated Alabama minimum - recorded paid; positive = paid below the estimate. Positive filter > 0, Negative < 0, zero exactly 0.00 under All only.
- Decimal money everywhere. No floating point. Include a fixture whose float sum would be a cent off.
- Net Difference = Estimated Minimum - Recorded Paid = sum of listed differences, to the cent, under every filter, with unpriced claims present. Claim count = detail rows.
- Under Positive or Negative, each card and the PDF header say the figures cover that filter only.
- Expected results (count, three totals, ordered claim IDs, per filter) written BEFORE the generator runs, by a method sharing no code with it. Say how.
- "PDF matches preview" by machine: read the values from the rendered preview output and from text extracted from the exported PDF, and compare both with the expected file, row by row and total by total. Do not read them from the generator's internal data. PDFs contain real text.
- Every claim exactly once across pages; none lost, repeated or split. Fixtures: three or more pages; a count that fills the last page exactly; one more than that.
- Page 1: full header block and the three cards. Later pages: compact header. Every page: pharmacy name, report title, active filter, column headers, page X of Y, generated-on time.
- Signed amounts: "+" on a positive difference, a minus sign on a negative, "$0.00" with no sign, never "-$0.00"; applies to the Difference column and the Net Difference card only. Two decimals, thousands separators, right-aligned. Colour never carries the meaning alone. Test +/- $100,000.00 or more.
- Fill dates print the year. No drug-name column. No patient column. Long pharmacy name wraps or shortens without overlap.
- Empty result: preview and PDF say no claims match; count 0; cards $0.00; a valid one-page PDF.
- One stated sort order, same in preview and PDF, stable on ties.
- All labels and both note lines in one settings file. Evidence: a changed label appears in preview and PDF with no code edit. Keep the sample's second line as draft wording: "Positive means paid below the estimate. Negative means paid above it."
- Every font embedded (show the font listing). US Letter. Generated-on time supplied to the generator, so two exports of the same input have identical extracted text and page count.
- Controls: wrong-expectation control, plus three planted defects, each run on a temporary copy and each failing on named checks: (1) cards computed from all rows while the table is filtered; (2) a zero balance let into Positive; (3) the sign flipped. Real code restored; suite passes again.
- Fixtures plainly invented. At least two unpriced claims.

## 6. Record, do not build

Whether to show underpaid and overpaid totals separately; the dark page background and printing cost; whether the PDFs are tagged for screen readers; which columns the real report would need and whether any would identify a patient; the audience assumption; wording pending Frank.

## 7. Honest limits (FINDINGS.md)

Which PDF engine and version, and whether it can run on the product's server (untested unless you tested it). Storage and per-pharmacy access not built. "Follows the design reference" is a written checklist plus the Director's eye, not an automated check; do not present it as one.

## 8. Package and return

Package (same standard as #4 and #6): `00_START_HERE.md`, `CONTRACT.md`, `ENGINEERING_REPORT.md`, `FINDINGS.md`, `OPEN_DECISIONS.md`, `PHASE_6_TRANSFER.md`, `DEPENDENCIES.md`, `RESTORE_WITHOUT_REPOSITORY.md`, `QA_RECORDS/`, `reference/`, the generator, settings file, brand assets with hashes, fixtures, expected results, sample PDFs for All, Positive, Negative, empty and multi-page, evidence of two runs with identical outcome files, control logs, `SHA256SUMS.txt`, `INVENTORY.csv`. Offline verification from the ZIP alone. Runtime versions recorded. Report your own mistakes and corrections. Do not claim closure. Closure is the QA Lead's.

Return to the Director, in `~/Downloads`: `PROTO_PDF_HANDOFF_CANDIDATE_v1_0.zip`, `PROTO_PDF_HANDOFF_CANDIDATE_v1_0.zip.sha256`, `PROTO_PDF_HANDOFF_CANDIDATE_v1_0.HANDOFF_VERIFICATION.txt`, and a short chat summary: the engine chosen and why, how the expected results were made independently, assertion counts, how each planted defect was caught, what you could not do, and anything the Director must decide.

## 9. Engineer's readings where the contract is silent

These are the Engineer's choices, not rulings. Each is listed in `OPEN_DECISIONS.md`.

- The "N claims not priced" line is printed under every filter when the file has unpriced claims, because the statement stays true under every filter.
- A third note line says that "Balance" in the filter names is the same number as "Difference vs. Paid", to meet P-1 ("the report says so once").
- The minus sign is the plain hyphen, as on the sample ("-$3.76").
- Sort order: fill date ascending, then claim ID ascending.
- Layout: 12 rows on page 1, 22 rows on each later page; the three note lines are printed at the foot of every page.

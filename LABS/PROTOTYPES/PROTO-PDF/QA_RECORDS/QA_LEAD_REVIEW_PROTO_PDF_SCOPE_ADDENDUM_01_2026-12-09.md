# QA Lead Review — PROTO-PDF (#5) scope, Addendum 01

**Date:** 2026-12-09
**Issued by:** the QA Lead
**To:** Director, the Architect, the Engineer
**Adds to:** `QA_LEAD_REVIEW_PROTO_PDF_SCOPE_2026-12-09.md` (SHA-256 `608c7609a8912c953c37a7304e636fa60b2affe55a857e6a2a43ba32eed61b2e`). That file is unchanged. Include both, unchanged, in the package under `QA_RECORDS/`.

## 1. Director decision recorded

**D-P1 — approved as recommended, 2026-12-09.** Claims with no estimate are listed under All Claims only, marked "Not priced" in the estimate and difference columns. They are left out of Positive and Negative and out of all three cards. One line under the cards reads: "N claims not priced, not included in these totals." This is the prototype rule. Frank confirms the product rule later.

## 2. The design reference, now reviewed (closes P-16)

| Item | Value |
|---|---|
| File | `OWEDBOOK_PHARMACY_REPORT_SAMPLE_BRANDED.pdf` |
| SHA-256 | `3969cdeb2661e190f9cb65b8ed76e18a39d5631ee0108a1ee249b3786a452147` |
| Size | 450,181 bytes, one page, US Letter |

**It is safe to include in the package.** It is marked "DRAFT / FICTIONAL DATA". The pharmacy is "Example Community Pharmacy, Store DEMO-01", the three claims are DEMO-001 to DEMO-003, and there is no patient detail. Include it unchanged with the hash above.

**Its numbers are right and its sign rule agrees with Coach's ruling.** Paid 24.50 + 40.00 + 31.60 = 96.10. Expected 30.00 + 36.24 + 40.10 = 106.34. Differences +5.50, −3.76, +8.50 = +10.24. Difference is expected minus paid; positive means paid below the estimate.

## 3. Where the sample and the scope differ — the scope wins

| On the sample | For the prototype |
|---|---|
| Card "EXPECTED PAYMENT", column "Expected" | "Estimated Alabama Minimum", as the scope says |
| Column "Difference" | "Difference vs. Paid", as the scope says |
| Note: "Difference = expected payment minus recorded paid." | The scope's note: "Difference equals the estimated Alabama minimum minus the recorded payment." |
| Second note line: "Positive means paid below the estimate. Negative means paid above it." | **Keep this line.** The scope's note does not say which way positive points, and this sentence is what stops a reader guessing. It also meets P-1. Draft wording, in the settings file like the rest |

## 4. Changes to my criteria after seeing the sample

- **P-11, amended — show the plus sign too.** The sample prints "+$5.50" and "-$3.76". Do the same: a positive difference shows "+", a negative shows "−", zero shows "$0.00" with no sign. This applies to the Difference column and the Net Difference card. Paid and estimate amounts carry no sign. Colour may be added, as on the sample's green net figure, but never carries the meaning alone.
- **P-12, narrowed.** The sample has no drug-name column. Do not add one. Test the long-text case on the pharmacy name only.
- **P-14 and dates.** The sample prints "Jun 04" with no year. Print the year on every fill date. A report can span a year end.
- **P-10, clarified for pages after the first.** The large header block and the three cards appear on page 1. Later pages carry a compact header with the same required items: pharmacy name, report title, active filter, column headers, page X of Y, generated-on time. The sample shows neither the filter nor a generated-on time; both are required.
- **P-19 — a warning from the sample.** The sample's Inter fonts are embedded, but it also uses Helvetica without embedding it. The prototype's PDFs must have every font embedded. I will check with a font listing.
- **P-18 — confirmed.** The sample's columns are Claim ID, Fill date, Paid, Expected, Difference. None identifies a patient. Keep it that way.

## 5. Two things to record, not to build

- **Printing.** The sample has a dark blue background around the whole page. On a multi-page report that an owner or bookkeeper prints, that is a lot of ink on every sheet. Record it as a design question for the Director and Frank: keep, lighten, or add a print-friendly version. The prototype may follow the sample.
- **Accessibility.** The sample is not a tagged PDF, so a screen reader gets no table structure. State under P-15 whether the prototype's PDFs are tagged. Not a pass condition for the prototype.

## 6. Brand assets

The logo and colours must come to the Engineer as source files from the Director or the Architect, with their hashes recorded in the package. Do not lift the logo out of the sample PDF.

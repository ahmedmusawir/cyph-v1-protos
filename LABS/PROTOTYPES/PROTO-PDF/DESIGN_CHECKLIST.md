# Design reference checklist

**This is a written comparison by the Engineer, looking at page images. It is not an automated check, and it does not replace the Director's eye.** Reference: `reference/OWEDBOOK_PHARMACY_REPORT_SAMPLE_BRANDED.pdf`. Compared with: `samples/mixed/all/report.pdf` and `samples/pages3/all/report.pdf`.

| Item on the sample | Prototype | Same? |
|---|---|---|
| US Letter, dark blue page with a white rounded sheet | Same arrangement | Yes; colours approximate (OP-2, OP-6) |
| Header block: dark blue blend, rounded corners | Same; two-colour blend | Yes, approximate |
| "PHARMACY BOOKS / OWEDBOOK" top left, "DRAFT / FICTIONAL DATA" top right | Same text and places | Yes |
| Logo in a white rounded square | White rounded square reading "LOGO placeholder" | **No: placeholder** (OP-1) |
| Title "Pharmacy Reimbursement Review", bold, white | Same | Yes; typeface differs (OP-3) |
| "Example Community Pharmacy \| Store DEMO-01" | Same on one line; a long name wraps and the store moves to its own line | Yes, with that addition |
| "Report period June 1-30, 2026" | Same | Yes |
| (not on the sample) active filter | "Filter: All Claims" under the report period; filter-only sentence beside it for Positive and Negative | Added, required |
| Three cards in a row, label above a large figure | Same; a small scope line added under each label | Yes, with that addition |
| Card labels RECORDED PAID / EXPECTED PAYMENT / NET DIFFERENCE | RECORDED PAID / ESTIMATED ALABAMA MINIMUM / NET DIFFERENCE | Changed on purpose: the scope wins |
| Net figure in green with "+" | Green with "+" when positive; red with "-" when negative; navy "$0.00" | Yes; red is the Engineer's choice |
| (not on the sample) unpriced line | One grey line under the cards | Added, D-P1 |
| "Claim detail" card with a count at the right ("3 example claims") | "Claim detail" with "12 claims" | Yes; wording differs |
| Table header band, pale blue, navy bold labels | Same | Yes |
| Columns Claim ID, Fill date, Paid, Expected, Difference | Claim ID, Fill date, Paid, Estimated Alabama Minimum, Difference vs. Paid | Changed on purpose: the scope wins |
| Fill date "Jun 04" | "Jun 04, 2026" | Changed on purpose: addendum |
| Amounts right-aligned, difference in bold with a sign | Same | Yes |
| Thin rule under each row; rows about 37 points apart | Thin rule; rows 24 points apart | **Tighter**, to hold 12 and 22 rows a page |
| Two note lines under the table, first in bold | Three note lines, first in bold, at the foot of every page | One line added (OP-13); repeated on each page (OP-20) |
| Footer "Sample for layout and content review", "1 / 1" | "Generated 2026-12-09 15:00 UTC \| Synthetic prototype output", "Page 1 of 1" | Changed on purpose: required items |
| (the sample has one page) later pages | Compact dark header with title, pharmacy, store, filter, period; "Claim detail (continued)"; column headers repeated | Added, required |
| Fonts: Inter embedded, Helvetica not embedded | Liberation Sans Regular and Bold, both embedded | Differs (OP-3); every font embedded |

Not compared by measurement: exact colours, exact sizes, corner radii, shadows (the sample's cards have a soft lower edge; the prototype's have a plain outline).

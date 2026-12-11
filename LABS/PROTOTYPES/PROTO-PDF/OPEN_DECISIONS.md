# Open decisions

Nothing here is decided by this prototype. "Engineer's reading" marks a choice the Engineer made to be able to build; it is not a ruling.

## For the Director

| # | Question | State in the prototype |
|---|---|---|
| OP-1 | **Logo.** No logo source file was in `~/Downloads`. | A plain white square reading "LOGO placeholder". Not taken from the sample. |
| OP-2 | **Brand colours.** No colour source file was supplied. | Approximations read from pixels of a rendering of the sample, in `assets/brand_colors.json`. The red used for a negative net figure is the Engineer's choice; the sample shows no negative net. |
| OP-3 | **Typeface.** The sample uses Inter. Inter is not installed and nothing may be fetched. | Liberation Sans 2.1.5 (installed, SIL Open Font License, embeddable). Letter shapes and widths differ from the sample. |
| OP-4 | **Font files inside the ZIP.** The package carries a copy of the two Liberation Sans files and their licence so that a replay does not depend on the replay machine's fonts. The licence allows it. | Say if the package should not carry font files. |
| OP-5 | **PDF engine for the product.** The prototype uses its own small writer in Python. The product is a Next.js application. Whether the product should use a writer of this kind, a headless browser, or a library is not decided and was not tested. | See `FINDINGS.md` section 4. |
| OP-6 | **Dark page background and printing cost** (addendum section 5). Keep, lighten, or add a print-friendly version. | The prototype follows the sample: a dark blue border on every page. |

## For Frank (through the Director)

| # | Question | State in the prototype |
|---|---|---|
| OP-7 | **All wording.** Every label, the three note lines, "Not priced", the unpriced line, the filter-only lines, the empty message. | Draft wording in `settings/report_settings.json`. |
| OP-8 | **Audience.** Working assumption: an owner or bookkeeper reviews the report, and the owner likely files appeals. Frank's confirmation and any existing template of his are pending. Appeal filing is outside scope. | Recorded only. |
| OP-9 | **Underpaid and overpaid shown separately.** Under All Claims the net can hide large underpayments offset by overpayments. | Not built. In the `stress` fixture the All Claims net is -$753,085.93 while the positive side alone is +$1,334,568.39. |
| OP-10 | **The product rule for claims with no estimate.** D-P1 is the prototype rule. | Built as D-P1. |
| OP-11 | **Which columns the real report needs, and whether any identifies a patient.** The prototype has Claim ID, Fill date, Paid, Estimated Alabama Minimum, Difference vs. Paid. A real report may need a prescription number, a drug name or a payer. A prescription number with a fill date can identify a patient to someone who holds the pharmacy's records. This feeds the attachment-versus-link decision from #6. | No drug column, no patient column. |

## Engineer's readings to confirm

| # | Question | Engineer's reading |
|---|---|---|
| OP-12 | Is the "N claims not priced" line printed under Positive and Negative, where those claims are not listed? | Printed under every filter: the statement stays true and nothing is hidden. |
| OP-13 | P-1 asks the report to say once that "Balance" and "Difference vs. Paid" are the same number. | A third note line: "Balance" in the filter names is the same number as Difference vs. Paid. |
| OP-14 | One unpriced claim: D-P1's sentence reads "N claims". | "1 claim not priced, not included in these totals." |
| OP-15 | Which minus sign. | The plain hyphen, as on the sample. |
| OP-16 | Sort order. | Fill date ascending, then claim ID ascending. |
| OP-17 | The Recorded Paid card leaves out payments on unpriced claims (D-P1: "left out of all three cards"). The card is then lower than everything the pharmacy was paid. | Built as D-P1. In `mixed`, All Claims shows $808.40; the two unpriced claims were paid a further $27.29. |
| OP-18 | An estimate of exactly $0.00 is a priced claim and prints "$0.00". Only a missing estimate is "Not priced". | Built that way (`stress` claim ST-0004). |
| OP-19 | A negative recorded payment (a reversal). | The input rule refuses any amount that is not digits, a point and two decimals. Real data may need negatives. |
| OP-20 | Layout: the three notes at the foot of every page; 12 rows on page 1 and 22 on later pages; one row alone on a last page is allowed; a long pharmacy name wraps to two lines and is then shortened with "..."; the store label moves to its own line when the name is long. | Built that way. |
| OP-21 | The time zone of the generated-on time. | Printed exactly as supplied; the suite supplies UTC. |

## Kept open by the QA Lead's review, not touched here

Storage and per-pharmacy access. The server runtime for PDF generation. Attachment versus link. Appeal filing. Whether the PDFs should be tagged for screen readers (the prototype's are not tagged; not a pass condition).

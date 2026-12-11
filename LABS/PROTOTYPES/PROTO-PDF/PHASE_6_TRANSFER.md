# What Phase 6 gets, and what it must not assume

## What it gets

1. **One sign rule, shown working end to end.** Difference = estimated Alabama minimum minus recorded paid, in whole cents. Positive means paid below the estimate. The Positive filter is difference above zero, Negative is below zero, and an exact zero appears under All Claims only.
2. **One selection feeds everything.** The claim rows, the count and the three cards come from the same selected rows. The suite catches the case where they do not (control 1).
3. **A rule for unpriced claims (D-P1)** that keeps the cards reconciling: listed under All Claims as "Not priced", out of both filters, out of all three cards, with one line saying how many.
4. **A test method that can be reused with any PDF engine.** Expected results come from a second, unrelated method. The suite reads the preview file and the text inside the exported PDF and compares both with the expected file. It never looks inside the generator. A product engine can be put under the same suite by producing the same two outputs.
5. **Fixtures worth keeping:** mixed signs with zeros and unpriced claims; amounts that binary floating point gets wrong; a filter with no result; a file with no claims; amounts of $100,000.00 and more in both signs; a very long pharmacy name; three pages across a year end; a last page filled exactly; one row more than that.
6. **All wording in one file**, shown to change the preview and the PDF with no code edit.

## What it must not assume

1. **That this PDF writer is the product's engine.** It is a prototype writer of 332 lines. It has run on one machine under Python 3.12.3. It has not been run on the product's server. The product is a Next.js application; it would need Python beside it, or a different engine.
2. **That the report can be stored or limited to its pharmacy.** Storage and per-pharmacy access were not built. The plan of 28 November included them; this prototype is narrower.
3. **That the layout fits real data.** Row count per page is fixed at 12 and 22. Claim IDs are at most 20 characters of capitals, digits and hyphens. Amounts were tested up to seven digits before the point. Longer values shrink or are shortened; that was tested for the pharmacy name only.
4. **That the columns are final.** There is no drug, payer or prescription-number column. Which columns a real report needs, and whether any identifies a patient, is open (OP-11).
5. **That the wording is approved.** Every label and note is a draft pending Frank.
6. **That the look is approved.** The logo is a placeholder, the colours are approximations, the typeface is not the sample's. "Follows the design reference" is a written checklist and the Director's eye.
7. **That the PDFs are accessible.** They are not tagged; a screen reader gets no table structure.
8. **That the preview is the product's screen.** It is a static file per filter with links between the three. There is no application, no server and no script in it.
9. **That real inputs look like the fixtures.** Negative payments, missing dates, repeated claim numbers and other real-data problems are refused or untested.
10. **That appeal filing, email delivery or attachment-versus-link are touched.** They are not.

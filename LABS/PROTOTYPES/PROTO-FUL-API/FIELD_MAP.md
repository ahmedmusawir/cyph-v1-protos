# FIELD_MAP — ACA Federal Upper Limits

Basis: five complete publications (calc months 2026-03 to 2026-07, 96,938 rows), the data dictionary (seq 2), the CMS methodology and data elements guide dated 02-24-2016 (seq 39) and the CMS pharmacy-pricing page (seq 4). Counts come from `evidence/reports/EVIDENCE_REPORT.md`.

## 1. Source field to normalised observation

| Source column (API name) | CSV title | Dictionary description (DOCUMENTED) | Observed content | Normalised field | Rule |
|---|---|---|---|---|---|
| `product_group` | Product Group | grouping formed by the FUL methodology | digits only, 1,492–1,522 distinct per month | `product_group_raw` (text) | Grouping key. **Not an NDC. Never placed in `normalized_ndc`.** |
| `ingredient`, `strength`, `dosage`, `route` | same | labelling descriptors | text | kept raw | Descriptive only. Not used to infer units, packages or brand/generic status. |
| `mdr_unit_type` | MDR Unit Type | unit type reported to the Medicaid Drug Rebate Program | `TAB`, `CAP`, `ML`, `TDP`, `GM`, `SUP` | `unit_raw` | Carried as given. Never defaulted. |
| `weighted_average_of_amps` | Weighted Average of AMPs | weighted average of monthly AMPs for the group | decimal string | `weighted_average_of_amps_raw` + scale | Informational. Not a payment rate. |
| `aca_ful` | ACA FUL | calculated FUL for the group | decimal string | `aca_ful_raw`, `aca_ful_decimal`, `aca_ful_scale` | `Decimal(raw)`; raw string kept. No float. |
| `package_size` | Package Size | number of billing units in the package | decimal string | `package_size_raw` + scale | Kept raw. Not used to convert rates. |
| `ndc` | NDC | FDA code with labeler, product and package code | `NNNNN-NNNN-NN` in every row | `raw_ndc`, `normalized_ndc`, `ndc_method`, `ndc_outcome` | See section 2. |
| `arated` | A-Rated | Yes or No | `Yes` about 98.8%, `No` about 1.2% | `a_rated_raw` | Kept raw. See open decision OD-4. |
| `multiplier_greater_than_175_percent_of_weighted_avg_of_amps` | same | `Y` = FUL equals NADAC; `N` = FUL equals 175% of weighted average AMP | `Y` / `N` | `basis_flag_raw` | Kept raw. |
| `year`, `month` | Year, Month | year / month "in which the FUL was calculated" | `2026`, `3`…`7` (month has no leading zero) | `year_raw`, `month_raw`, `calc_period` (`YYYY-MM`) | Text. See section 4. |
| `record_number` (only with `rowIds=true`) | none | not in the dictionary | non-contiguous integers as text | not carried | Datastore row id. Not a version or sequence. |

## 2. Identifier level and NDC normalisation (B-1)

- **The FUL is set per product group and published per NDC.** Every row is one NDC with its group's FUL. In all five months no group had more than one FUL value and no group had more than one unit type; no NDC appeared twice in a month; no NDC changed group between consecutive months (OBSERVED).
- A lookup by NDC therefore needs **no separate crosswalk** to reach the FUL: the published row is the crosswalk from NDC to group and rate. The guide states "All NDC-11s for a FUL Product Group are included in this file" (DOCUMENTED).
- Raw token: hyphenated 5-4-2, 13 characters, 11 digits. All 96,938 rows matched `^[0-9]{5}-[0-9]{4}-[0-9]{2}$`.
- Method `HYPHEN_5_4_2_STRIP`: remove the two hyphens. The result is exactly 11 digits. Nothing is padded, nothing is parsed as an integer, and leading zeros are kept (about 3,000 NDCs per month start with `0`).
- An 11-digit token without hyphens is accepted as `ALREADY_11_DIGITS`. A ten-digit token is `AMBIGUOUS_NDC` and `normalized_ndc` stays NULL. Anything else is `INVALID_NDC`. The FUL source supplied none of these (OBSERVED), so no segment-aware mapping for ten-digit forms was needed or applied.
- To query the API by NDC the hyphenated form must be sent (seq 28).
- **Gap:** an NDC absent from a month's publication has no FUL in that month. The source gives no reason (not multiple-source, group dropped, terminated). About 560–1,150 NDCs left and 600–890 joined between consecutive months. Absence must be reported as "no reference", never as zero and never silently replaced by an older month.

## 3. Unit basis and precision

- **Unit basis:** the row carries `mdr_unit_type`. That `aca_ful` is a price *per one MDR unit* is **INFERRED** from the calculation described in the guide (a weighted average of per-unit AMPs multiplied by 175%, or set equal to the per-unit NADAC) and from the magnitude of the values. Neither the dictionary nor the guide states it in one sentence. Recorded as OD-3.
- **Corroboration by the QA Lead (verdict of 2026-12-07; the label stays INFERRED).** Observed in the five extracts: in all 42,370 rows flagged `N` in the 175% column, the published `aca_ful` equals 1.75 times the published `weighted_average_of_amps`; in all 54,568 rows flagged `Y`, `aca_ful` is higher than 1.75 times that average, consistent with the documented rule that those rows are set to NADAC; `package_size` is a separate column and is not folded into the rate. So the FUL is on the same basis as the weighted average AMP, per MDR unit. The QA Lead ruled that this meets the discovery exit criterion. The engineer's recount on the held extracts gives the same two figures (`scripts/qa_figures_recount.py`). This corroborates the basis of the published rate only. It says nothing about the unit a claim is billed in.
- **Claim-unit crosswalk is not supplied.** The source has six MDR unit types. It does not map them to the unit a claim is billed in. `TDP` and `SUP` have no definition in the dictionary. A unit mismatch must stop the comparison (offline check S08); it must not be converted by guesswork. Recorded as OD-3. **This is an open blocker to math integration, not a retrieval gap.**
- `package_size` is "the number of billing units in the package". It was not used to scale any rate.
- **Decimal places changed inside the required period:**

| Calc month | `aca_ful` decimal places | `weighted_average_of_amps` | `package_size` |
|---|---|---|---|
| 2026-03, 04, 05 | always 6 | always 6 | always 3 |
| 2026-06 | 1 to 6 (6: 6,761 rows; 5: 10,973; 4: 1,102; 3: 98; 1: 8) | 3 to 6 | 0 to 2 |
| 2026-07 | 2 to 6 | 3 to 6 | 0 to 2 |

  From the June publication the source stops padding with trailing zeros. The same NDC shows `30.000` and then `30`; the API still returns `0.365980` for 2026-11 (seq 24), so the format is not stable in either direction. Consequences: store the raw string; compare numerically with `Decimal`; never compare rate strings; never infer precision from one month. Twenty NDCs between 2026-05 and 2026-06 had a different string and an equal value.
- Six decimal places is the greatest observed precision. The source states no rounding rule. Rounding for payment is a downstream policy (OD-9, open). QA finding QF-1: in each month 352 to 479 NDCs have a FUL on an exact five-decimal midpoint, where half-to-even and half-away-from-zero give different rates, so the choice of rule changes results on real FUL data (`FINDINGS.md` section 9).
- Observed range: 0.004510 to 1342.782949. No zero or blank rate in 96,938 rows.

## 4. Date fields

| Concept | Where it comes from | Label |
|---|---|---|
| Calc year / month | `year`, `month` columns in every row | OBSERVED; dictionary: "in which the FUL was calculated" |
| Publication label | "Month"/"Year" columns of the official listing table; each row's link filters the dataset on the same `year`/`month` | OBSERVED (seq 8) |
| Publication date | "Date" column of the listing table, e.g. `2026-04-28`. **Exists only in the listing JSON, not in the dataset.** | OBSERVED (seq 8) |
| Effective date | **No field anywhere.** CMS states values "are effective on the first day of the month following the publication". | DOCUMENTED rule (seq 4, 6); each date is INFERRED by applying it |
| State implementation | "States have up to 30 days after the effective date to implement the FUL." No Alabama date in any source fetched. | DOCUMENTED window; Alabama timing OPEN (OD-1) |
| Download time | `utc_timestamp` in `evidence/requests.csv` | OBSERVED; says nothing about applicability |
| HTTP `Last-Modified` | ledger column `last_modified` | OBSERVED; cache metadata only |
| Dataset `modified` | `2026-11-25T17:36:00+00:00` in metadata | OBSERVED; date of the latest monthly load, not of any earlier month |

Points that follow:

1. Selecting a rate by date needs the listing table as well as the dataset. A consumer that keeps only rows cannot derive effective dates from them.
2. For the six 2026 labels examined the listing Date falls inside the labelled month, so "label month + 1" and "Date month + 1" agree. In 11 of 129 listing rows (2020–2025) the Date falls in the following month (for example "January 2021" dated `2021-02-02`). For those rows the two derivations give different effective dates. None is in the required period. Recorded as OD-2.
3. The guide says the published file "is based on the previous monthly reported data". That is the AMP data period, a third date concept, not carried in any field.
4. The dataset has no version or correction field. A corrected month would replace rows without trace. Only a hash of a retained extract can detect it (hashes of the five extracts are in `HISTORY_COVERAGE.csv`).

## 5. Downstream normalisation requirements

- Keep `raw_ndc` and `normalized_ndc` (text, 11 digits), method and outcome as four fields.
- Keep rates as `NUMERIC`/`Decimal` from the raw string, with the raw string beside them.
- Keep `unit_raw` and refuse a comparison when the claim unit is not proven equivalent.
- Key a stored publication by (`calc_period`, listing publication date, derived effective date, retrieval hash). Do not key by download date.
- Treat "NDC not in the publication in force" as a distinct outcome.

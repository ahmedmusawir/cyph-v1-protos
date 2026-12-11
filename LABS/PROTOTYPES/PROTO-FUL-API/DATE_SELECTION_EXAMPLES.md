# DATE_SELECTION_EXAMPLES

These examples show how a publication would be chosen under stated readings. **They are not a ruling.** "Alabama FUL implementation timing" is **OPEN**, owner Director/Frank (OD-1). Nothing here says Alabama used either reading.

## 1. What the evidence gives

| Label | Statement | Source |
|---|---|---|
| DOCUMENTED | "We update FUL values monthly, and they are effective on the first day of the month following the publication." | CMS pharmacy-pricing page, seq 4 |
| DOCUMENTED | "States have up to 30 days after the effective date to implement the FUL." | same page; also the CMS FUL page, seq 6 |
| OBSERVED | Listing dates: April 2026 `2026-04-28`, May 2026 `2026-05-31`, June 2026 `2026-06-30`, July 2026 `2026-07-29` | listing table, seq 8 |
| INFERRED | Effective dates 2026-05-01, 2026-06-01, 2026-07-01, 2026-08-01 for those four publications | rule applied to the listing dates |
| UNCONFIRMED | Whether "up to 30 days" lets a state keep paying on the previous month's FUL during the window, and what Alabama did | no source fetched says |

## 2. The 2026-06-01 boundary claim, both readings

Synthetic claim line: date of service 2026-06-01, one NDC, unit matching the source.

| Reading | Rule | Publication selected | Why |
|---|---|---|---|
| A. CMS effective date (`lag_days = 0`) | newest publication whose effective date is on or before the claim date | **May 2026** publication (listed 2026-05-31, calc month 5), effective 2026-06-01 | 2026-06-01 ≤ 2026-06-01 |
| B. Illustrative delayed implementation (`lag_days = 1…30`) | newest publication whose effective date plus the lag is on or before the claim date | **April 2026** publication (listed 2026-04-28, calc month 4), effective 2026-05-01 | June publication would be implemented 2026-06-02…2026-07-01, after the claim; the May-effective one was implemented by 2026-05-31 at the latest |

The readings pick different publications for every claim dated inside the lag window and the same publication after it.

Illustration with a public reference record (dataset rows, seq 24; one NDC chosen only because it was the first row of page 1): for NDC `00002-3227-30`, unit `CAP`, reading A gives `0.495924` and reading B gives `0.636731`. The choice of reading changes the benchmark for this line by 0.140807 per unit. This shows the size of the open decision; it is not a statement about any real claim.

## 3. Worked synthetic cases

Fixtures: `fixtures/selection/publications.csv`, `claims.csv`, `expected.csv`. All values are invented. Expected results below were worked by hand from the two rules above and are what `scripts/offline_checks.py` compares against.

Synthetic publications held: effective 2026-05-01 (v1), 2026-06-01 (v1 and a corrected v2), 2026-07-01 (v1), 2026-08-01 (v1). Nothing earlier is held.

Day arithmetic used: 2026-05-01 + 30 days = 2026-05-31; 2026-06-01 + 30 = 2026-07-01; 2026-07-01 + 30 = 2026-07-31; 2026-08-01 + 30 = 2026-08-31.

| Case | Claim date | NDC | Claim unit | Lag | Working | Expected |
|---|---|---|---|---|---|---|
| S01 | 2026-06-01 | 99999000101 | CAP | 0 | In force: May, June. Newest is June; versions 1 and 2 held; highest retained version used | OK, 2026-06-01, v2, `1.310000` |
| S02 | 2026-06-01 | 99999000101 | CAP | 30 | June in force from 2026-07-01, too late. May in force from 2026-05-31 | OK, 2026-05-01, v1, `1.250000` |
| S03 | 2026-06-01 | 99999000101 | CAP | 1 | June in force from 2026-06-02, too late. May in force from 2026-05-02 | OK, 2026-05-01, v1, `1.250000` |
| S04 | 2026-05-31 | 99999000101 | CAP | 0 | Day before the boundary; June not yet effective | OK, 2026-05-01, v1, `1.250000` |
| S05 | 2026-04-30 | 99999000101 | CAP | 0 | Nothing held is effective on or before the claim | NO_PUBLICATION_AVAILABLE, no rate |
| S06 | 2026-05-15 | 99999000101 | CAP | 30 | May publication in force only from 2026-05-31; the April-effective predecessor is needed and not held | NO_PUBLICATION_AVAILABLE, no rate |
| S07 | 2026-06-15 | 00009000301 | TAB | 0 | June v2 is in force and does not list the NDC. May did, but an older month is not substituted | NO_MATCHING_IDENTIFIER, 2026-06-01, v2, no rate |
| S08 | 2026-06-15 | 99999000202 | GM | 0 | June v2 lists the NDC with unit `ML`; claim unit `GM` | UNIT_MISMATCH, no rate |
| S09 | 2026-07-10 | 00009000301 | TAB | 0 | July lists the NDC again; leading zeros intact | OK, 2026-07-01, v1, `11.000000` |
| S10 | 2026-07-31 | 99999000101 | CAP | 0 | August publication exists but is not effective until 2026-08-01 | OK, 2026-07-01, v1, `1.4` |
| S11 | 2026-08-31 | 99999000101 | CAP | 0 | Last day of the validation interval | OK, 2026-08-01, v1, `1.5` |
| S12 | 2026-08-15 | 99999000101 | CAP | 30 | August in force from 2026-08-31, too late. July in force from 2026-07-31 | OK, 2026-07-01, v1, `1.4` |
| S13 | 2026-06-01 | 12345678901 | CAP | 0 | Identifier never published | NO_MATCHING_IDENTIFIER, 2026-06-01, v2, no rate |
| S14 | 2026-06-01 | 99999000101 | CAP | 31 | Lag outside the documented window | refused |

## 4. What the cases show

- **Lower boundary and predecessor.** Under reading A the four required publications cover every claim date from 2026-05-01 to 2026-08-31. Under reading B a claim dated 2026-05-01 to 2026-05-30 can fall on the publication effective **2026-04-01** (March 2026, listed 2026-03-30). That predecessor was retrieved and hashed in this campaign (`HISTORY_COVERAGE.csv`, first row). For the validation interval 2026-06-01 to 2026-08-31 the four required publications suffice under both readings.
- **Corrections.** The source has no version field (FIELD_MAP section 4). S01 uses "highest retained version" only to make the fixture deterministic. Which version governs a claim adjudicated before a correction is not decided here (OD-10).
- **Missing identifier is not zero and not last month's rate** (S07, S13).
- **Unit mismatch stops the comparison** (S08).
- **Future references are excluded** (S10).

## 5. Not decided here

- Which reading applies in Alabama, and with what lag (OD-1).
- Whether date of service, fill date or adjudication date is the claim date to compare (not addressed by any FUL source; project policy).
- How to derive the effective date for a publication whose listing date falls outside its labelled month (OD-2).

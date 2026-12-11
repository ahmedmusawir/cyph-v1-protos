# OPEN_DECISIONS — PROTO-REFDATA

Nothing here is decided by this prototype. Owners marked "proposed" are my suggestion. The first three are the ones the contract names as staying open.

| ID | Decision | What the prototype does meanwhile | Owner |
|---|---|---|---|
| RD-1 | **Alabama's actual FUL implementation timing** (the lag value). Carried from OD-1 of #3 | Takes the lag, 0 to 30 whole days, as an input on every lookup. It holds no default and no Alabama value | Director / Frank |
| RD-2 | **Claim-unit mapping and conversion.** Carried from OD-3 | Returns the published unit with every price. It converts nothing and compares nothing with a claim | Architect / Frank (proposed) |
| RD-3 | **FUL rounding policy.** Carried from OD-9, with QF-1 | Stores the published string and its exact decimal. It never rounds | Architect (proposed) |
| RD-4 | Effective-date rule when a listing date falls outside its label month. Carried from OD-2 | Derives from the publication date. Two releases of a source with the same effective date are refused by the schema. Not exercised | Architect, QA Lead (proposed) |
| RD-5 | How a held release is resolved, and publication of approved corrections | Holds it, records both hashes, keeps serving the published version. There is no approval path | Architect / QA Lead (proposed) |
| RD-6 | Which version governs a claim adjudicated before a correction. Carried from OD-10 | Cannot arise: one release per identity and per effective date | Architect / QA Lead (proposed) |
| RD-7 | Effective-date rule and lag meaning for AAC and WAC | Synthetic assumption: effective on the publication date; lag applied as for FUL | Director / Frank |
| RD-8 | What "content-identical" should compare | Normalized NDC, raw rate string and unit. Descriptive columns are ignored | Architect (proposed) |
| RD-9 | Retention of rejected and held files, and of presented files in general | Stores hashes, sizes, names and reasons. Stores no file bytes | Architect (proposed) |
| RD-10 | Treatment of FUL rows marked not A-rated. Carried from OD-4 | Loads every row of a release; applies no applicability rule | Architect / Frank (proposed) |
| RD-11 | Which claim date is looked up (service, fill or adjudication). Carried from OD-11 | Takes one date as input and does not say which it is | Director / Frank |
| RD-12 | Whether to keep the content of the expected lookups and evidence out of the public repository | I excluded them by ignore file because they repeat slice rows. The contract names only the slice | Director |
| RD-13 | Behaviour when two publications of a source would get the same effective date: same calendar month, or one dated late into the next month (QF-R2). Related to RD-4 | The second cannot publish; the schema refuses it. Not exercised | Architect, QA Lead (proposed) |
| RD-14 | The per-claim record of which release was used, so a late-loaded earlier release does not change what a past claim is shown to have used (QF-R3) | None. The lookup answers "as known now" | Architect (proposed), Phase 5 |
| RD-15 | Which role stages, which publishes, and where validation is enforced; whether the runtime role may write audit and update-check rows (QF-R4) | One runtime role stages and publishes; validation is in Python outside the database. Published tables are sealed (RW-1); staging is trusted | Architect, QA Lead (proposed), Phase 4 |

## Carried forward by the contract, untouched here

- Real AAC permissions (D-1, with Frank and Coach). AAC remains on hold; only synthetic AAC was used.
- Licensed WAC coverage and delivery. Only synthetic WAC was used.
- Production refresh cadence and scheduling.
- Performance and volume, live retrieval, and the 231 MB CMS official file (OD-7).
- Repository visibility and commits: the Director's. Nothing was committed.

# QA_RECORDS — what these files are, and what they are not

This folder holds the QA records for PROTO-FUL-API, copied byte for byte from what the Director supplied on 2026-12-07, and the supplied texts of the execution pack.

**There is no closure record here.** The QA Lead's verdict is DISCOVERY ACCEPTED WITH REWORK. Her replay review ends with "the re-issued final handoff, which I check and then close". That check is of this package and has not happened yet. Neither record is a Gate Q certificate.

## QA records for this discovery

| File | What it is | SHA-256 |
|---|---|---|
| `QA_LEAD_VERDICT_PROTO_FUL_API_2026-12-07.md` | The QA Lead's (Friday's) verdict on the review candidate `4159f1ab…b879c`: rulings, what she verified herself, unit-basis ruling, file-cap ruling, QF-1, QF-2, and rework RW-1 to RW-3 | `a2294da14091ea277ce16cad48d21454988feb1cf9fe05afb3e673b9c45ff15e` |
| `QA_LEAD_REPLAY_REVIEW_PROTO_FUL_API_2026-12-07.md` | The QA Lead's review of the independent replay: RW-1 MET, QF-2 closed, RW-2 NOT FOUND, her OD-8 recommendation, QF-3 | `b9a0e918032e47243eafb60f8eac27431d3814476480a4447080cc150663ee72` |
| `PROTO_FUL_API_QA_REPLAY_2026-12-07.zip` | The QA Executor's (Cody's) replay record, unchanged as delivered: 3 files | `41c6b476b9d3f34459993824dfcecbc866de996c3b90a1752c5356460a45f2a0` |
| `QA_EXECUTOR_REPLAY/REPLAY_REPORT.md` | The same ZIP's report, unpacked for reading | `4185d78a4843eab0ff1f97eff91cacd3938e182200890e7138536a733226619f` |
| `QA_EXECUTOR_REPLAY/requests.csv` | The same ZIP's request log (11 GETs by the QA Executor). This is **not** the engineer's ledger, which is `evidence/requests.csv` | `78d4acd5b403e7d427157313b4442b8689de3f4b21bbd97495cf83fc8b770abc` |
| `QA_EXECUTOR_REPLAY/REPLAY_SHA256SUMS.txt` | The same ZIP's `SHA256SUMS.txt`, renamed so it does not clash with the package's own checksum list. Both of its entries verified on 2026-12-07 | in the package `SHA256SUMS.txt` |

The replay ZIP contains no downloaded data: only the report, the request log and its checksum list. The August 2026 export it describes is not in this package.

Not present: the QA Lead's prompt to the QA Executor (not supplied), and any page she read herself about CMS data policies (she records those as leads, not package evidence).

## Supplied texts from the execution pack (unchanged since the review candidate)

| File | What it is | Honest label |
|---|---|---|
| `REVIEW_CORRECTIONS_APPLIED.md` | The Architect's disposition of the QA Lead's review of the v0.1 **contracts** (A-1…A-6, F-1…F-5, B-1, D-1) | Supplied text from the execution pack, copied byte for byte. It says of itself that the original QA review file was not attached and that it "does not manufacture its original bytes". It is a review of the contract, not of this execution |
| `QA_STATUS_NOTE.md` | The Architect's note to the QA Lead, written before execution | Supplied text from the pack. It speaks of a "review-candidate handoff" because it predates the review |
| `ENGINEER_FUL_EXECUTION_PROMPT.txt` | The engineer's assignment | Supplied text from the pack |
| `PACK_00_START_HERE.md` | The pack's own start file (renamed here to avoid clashing with the handoff's `00_START_HERE.md`) | Supplied text from the pack |
| `SOURCE_PREFLIGHT.md` | The Architect's scoping observations | Supplied text; the pack calls it "historical scoping observations, not current proof" |
| `PACK_SHA256SUMS.txt` | The pack's checksum list (renamed) | Supplied; all seven entries verified against the pack on 2026-12-07. The pack ZIP's own sha256 was `6756a68ffec0150241f5c6e6fa32e817f3334507310b7a7510a558802f8037fe` |

Not present, and not invented: `QA_LEAD_REVIEW_PUBLIC_PRICE_DISCOVERY_READMES_v0_1_2026-12-02.md` (the original contract review; it was not in the pack and is not in the repository).

The Director's execution order and finalize order of 2026-12-07, including the OD-8 decision, were given as pasted text in the engineer's session. They are summarised in `ENGINEERING_REPORT.md` and `RIGHTS_AND_PACKAGING.md`; the original messages are not reproduced as files.

✅ **EXECUTION COMPLETE — PROTO-FUL-API final private handoff (for Friday's closure check; closure not claimed)**

The final private ZIP is built and passes a clean-extraction run outside the repo: integrity 97/97, offline checks 61/61, negative control caught, evidence report 33/33, `RUN_OFFLINE: ALL OK`.

## Deliverables (in `~/Downloads`)

- **ZIP:** `PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0.zip` (2,341,096 bytes)
- **SHA-256:** `aa828f3eb9d1c5e6727792e9b0a4eb25c306d261fa4543d5eceb373a40ce9931` (also in `PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0.zip.sha256`)
- **Clean-extraction verification output:** `PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0.HANDOFF_VERIFICATION.txt`

## Clean-extraction result

Extracted into a new empty directory outside the repo, run from `/` with an emptied environment, no network.

| Check | Result |
|---|---|
| ZIP checksum | OK |
| `SHA256SUMS.txt` | 97 of 97 entries OK; `INVENTORY.csv` lists 96 files |
| Offline synthetic checks | 61 passed, 0 failed |
| Negative control | caught (S02) |
| Evidence report | 33 lines, 0 failed, rebuilt byte for byte |
| Raw extracts | 6 files (five months plus the April repeat), every hash in `HISTORY_COVERAGE.csv` |
| AAC-named, git or env files in the package | 0 |

Same VM as the build; I used no second machine.

## What changed from the review candidate

- **QA records added, unchanged:** Friday's verdict, Friday's replay review, Cody's replay ZIP (also unpacked for reading).
- **RW-3 edits applied:** unit-basis corroboration (label still INFERRED), QF-1, QF-2, QF-3, the independent replay, the third-machine run, the file-cap ruling, the site-terms search and its limits, and the OD-8 decision.
- **QF-1 flagged** at the top of `PHASE_4_5_TRANSFER.md` and in its section 6 as a correction to math-prototype finding A1.
- **Label removed;** new Start Here guide; checksums and inventory rebuilt.
- **One small script added:** `scripts/qa_figures_recount.py`, an offline recount of Friday's figures on the held extracts. It gives her numbers: 42,370 and 54,568 rows, and 386, 352, 385, 431, 479 midpoint rows per month. It is not part of the documented runner.
- **Evidence unchanged:** no network request was sent; `evidence/` is byte for byte what the candidate held.

## Still open

- Alabama FUL implementation timing (OD-1)
- Billed-unit mapping (OD-3)
- FUL rounding policy (OD-9)

## Things to know

- **Raw files and git:** `evidence/raw/.gitignore` now keeps the six raw CSVs out of version control, and that ignore file is left out of the ZIP. `git status` shows none of them as addable.
- **Math docs not updated:** PROTO-MATH-VECTORS still carries the old A1 wording. I left the closed module alone (354 of 354 hashes match); the correction lives in the FUL transfer notes, with a follow-up row for the Architect.
- **OD-8 has no source file:** the decision is recorded from your pasted order, and the documents say so.
- **My live replay script** is still unrun end to end; Friday records Cody's replay as covering that gap.
- **Downloads:** a duplicate `QA_LEAD_REPLAY_REVIEW_… (1).md` is there; it is byte-identical to the first and I left it.

🔔 GIT REMINDER — uncommitted work:
  New and changed: LABS/PROTOTYPES/PROTO-FUL-API/ (final issue), agent_docs/, RECOVERY.md —
  all untracked, on top of the still-uncommitted OwedBook import.
  The raw CMS extracts are git-ignored, so `git add -A` will not pick them up.
Suggested: git add -A && git commit -m "Add PROTO-FUL-API discovery (final handoff docs; raw extracts excluded)"
→ Your call. I will not run it.

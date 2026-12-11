# RESTORE_WITHOUT_REPOSITORY

How to use this package with nothing but the ZIP. No repository, database, product service, credential or `.env` file is needed or read, and it does not depend on the VM that built it.

**This ZIP is private.** It contains five raw CMS extracts that the Director has decided stay out of the public repository (OD-8). Do not unpack it into a public repository or attach it anywhere public.

## 1. Requirements

- Python 3 (tested: 3.12.3 by the engineer, 3.13 by the QA Lead on another machine), standard library only. Nothing to install.
- bash with `sha256sum`, `sed`, `grep`, `mktemp`, `unzip` (tested: Ubuntu 24.04).
- No network for sections 2–4.

## 2. Verify the ZIP and extract

The checksum of the ZIP is in the separate file `PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0.zip.sha256`, delivered beside it.

```
sha256sum -c PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0.zip.sha256
unzip -q PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0.zip -d /some/empty/dir
cd /some/empty/dir/PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0
```

## 3. Verify the contents

```
sha256sum -c SHA256SUMS.txt
```

`SHA256SUMS.txt` lists every file in the package except itself. `INVENTORY.csv` gives path, size and SHA-256 for the same files.

## 4. Run the offline checks

```
bash scripts/run_offline.sh
```

It can be started from any directory; every script finds its inputs relative to its own location. It performs:

1. integrity against `SHA256SUMS.txt`;
2. 61 synthetic checks (`scripts/offline_checks.py`, inputs in `fixtures/`);
3. a negative control that corrupts one expectation in a temporary copy and requires a failure;
4. a rebuild of `evidence/reports/EVIDENCE_REPORT.md` from `evidence/` (33 check lines), compared byte for byte with the packaged copy.

Expected last line: `RUN_OFFLINE: ALL OK`, exit code 0.

Optional, also offline: `python3 -I scripts/qa_figures_recount.py` recounts the figures in the QA Lead's verdict (unit-basis corroboration and QF-1) from `evidence/raw/`. It prints counts and is not part of the runner.

The QA Executor's replay ZIP is kept unchanged at `QA_RECORDS/PROTO_FUL_API_QA_REPLAY_2026-12-07.zip`; its three files are also unpacked in `QA_RECORDS/QA_EXECUTOR_REPLAY/` (its checksum list is renamed `REPLAY_SHA256SUMS.txt` there; check it with `sha256sum -c REPLAY_SHA256SUMS.txt` from inside that folder). Running Python creates `scripts/__pycache__/`; that directory is not in the checksum list and does not affect verification.

## 5. Result of this procedure on the build machine

Recorded in `PROTO_FUL_API_HANDOFF_FINAL_PRIVATE_v1_0.HANDOFF_VERIFICATION.txt` beside the ZIP in Downloads (it cannot be inside the ZIP it verifies). The run was on the Ubuntu VM that built the package, from a fresh extraction directory outside the repository, started from `/` with an emptied environment. **The engineer used no second machine.** The QA Lead ran the same procedure on the review candidate on a third machine (verdict, item 2); her closure check of this final issue is hers to record.

## 6. What cannot be restored offline

| Item | Why | How an authorised person gets it |
|---|---|---|
| Live confirmation of any API behaviour | needs internet and the source as it was | `scripts/live_campaign.sh` (read its header first); a new ledger and a fresh budget |
| The official catalog file (231,221,243 bytes reported) | never downloaded: over the 60 MiB budget | URL in `SOURCE_REGISTER.csv` SR-15; the file name changes monthly and must be re-resolved from dataset metadata |
| Publications other than calc months 2026-03 to 2026-07 | out of scope | one GET per month, pattern in `API_CONTRACT_OBSERVED.md` |
| Scratch downloads | transient; curated copies are in `evidence/` | not needed |

The Director decided on 2026-12-07 to keep `evidence/raw/` in this private ZIP (OD-8). If a later copy has it removed, step 4 of the runner fails for lack of input and must be reported as not run. Steps 1–3 still work once `SHA256SUMS.txt` is regenerated for the reduced package.

## 7. Keeping it

Keep a second private copy of the ZIP and its `.sha256` before treating any repository as disposable. This package does not promise that the source stays available or unchanged.

✅ **EXECUTION COMPLETE — PROTO-REFDATA #4 (candidate for Friday; acceptance not claimed)**

The candidate private ZIP is built and passes a clean extraction against a fresh local database. One ordered item is not done: the R-1 to R-17 mapping, because Friday's review file never reached the VM.

## Deliverables (in `~/Downloads`)

- **ZIP:** `PROTO_REFDATA_HANDOFF_CANDIDATE_PRIVATE_v1_0.zip` (177,587 bytes)
- **SHA-256:** `148cedae4b522fd5431924edcc78fa341b623dc9e297270230e5704dc6f0fa50` (also in the `.zip.sha256` file)
- **Clean-extraction verification output:** `PROTO_REFDATA_HANDOFF_CANDIDATE_PRIVATE_v1_0.HANDOFF_VERIFICATION.txt`

## Before any write

- **Database:** `cyph_proto_refdata`, dedicated and throwaway.
- **Runtime role:** `cyph_prd_runtime`, not a superuser. A second non-superuser role, `cyph_prd_owner`, owns the schema.
- **Guard:** self-test passed, including refusal of `cyph_proto_math_vectors` by name before any connection.
- **Server:** a private throwaway PostgreSQL server under my own OS user, not the system cluster. It needed no sudo and is a different server from the one holding the math database.

## What passed

| Check | Result |
|---|---|
| Campaign 1 from an empty database | 202 of 202 expected results |
| Campaign 2 from an empty database | 202 of 202 |
| Campaigns compared | 8 outcome files identical |
| Control: wrong expectation | caught, exactly case F02 |
| Control: planted fallback to an older release | caught, exactly the 4 missing-NDC cases; real function restored; suite passes again |
| Guard identity control | logged in to another local database, then refused |
| Second-session publication failure | only the prior releases visible before, during and after |
| Runtime UPDATE and DELETE on published prices and releases | all four refused |
| June boundary, NDC 00002-3227-30 on 2026-06-01 | lag 0 gives 0.495924 from May; lag 30 gives 0.636731 from April |
| Clean extraction, fresh server on a local socket | `RUN_ALL: ALL OK`; outcomes identical to the shipped ones |

## Remaining gaps

- **R-1 to R-17 mapping not done.** `QA_LEAD_REVIEW_PROTO_REFDATA_CONTRACT_DRAFT_2026-12-07.md` was never on the VM. The engineering report maps all 23 contract clauses to evidence instead and says so. With the file I can add the R-column and re-issue under a new name.
- **One server version tested:** PostgreSQL 17.12 with the 19.0 `psql` client. No other server version is installed here.
- **System-cluster path untested:** the `sudo` bootstrap for an existing server is written and was not run.
- **Same VM only:** no second machine.
- **Parent source:** the #3 ZIP was no longer on the VM, so I read the three parent extracts from the PROTO-FUL-API working tree. Their hashes match #3.
- **Not tested:** a server crash during publication, competing publishers, volume.

## Failures and fixes while building

The recorded run had no failure. Before it, I fixed three defects of my own:

- a helper script that exited silently;
- a replay that ended with a `psql` error after committing;
- an update-check rule that could never report "no new release".

No expected result was changed after a run. I also rebuilt the ZIP once before delivery to correct a port number in the report; only the second build exists.

## Things to know

- **Kept out of git:** the FUL slice, the evidence and the expected lookups are excluded by ignore files, because they repeat slice rows. The contract names only the slice; the wider exclusion is my call (RD-12).
- **Left on disk:** the throwaway servers are stopped. Their data (about 160 MB) is in `~/.cache/cyph-protos/refdata/`, and two new config files sit beside the math passfile in `~/.config/cyph-protos/`. I did not delete them.
- **Untouched:** the math module (354 of 354 hashes match), its database, PROTO-FUL-API, env files, gcloud, the network, git.

## Paths

Module: `LABS/PROTOTYPES/PROTO-REFDATA/`

- `00_START_HERE.md`
- `ENGINEERING_REPORT.md`
- `FINDINGS.md`
- `OPEN_DECISIONS.md`
- `PHASE_4_5_TRANSFER.md`
- `RESTORE_WITHOUT_REPOSITORY.md`
- `SLICE_RULE.md`
- `evidence/run_2026-12-07/`

🔔 GIT REMINDER — uncommitted work:
  New: LABS/PROTOTYPES/PROTO-REFDATA/ (code, docs, synthetic fixtures), agent_docs/, RECOVERY.md —
  all untracked, on top of the earlier uncommitted work.
  The FUL slice, the evidence and the expected lookups are git-ignored.
Suggested: git add -A && git commit -m "Add PROTO-REFDATA pipeline prototype (candidate; FUL slice and evidence excluded)"
→ Your call. I will not run it.

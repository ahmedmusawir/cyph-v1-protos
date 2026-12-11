✅ **EXECUTION COMPLETE — PROTO-REFDATA rework RW-1 and RW-2 (re-issued; closure not claimed)**

RW-1 and RW-2 are done and the final ZIP passes a clean extraction against a newly initialised local server. Closure is Friday's.

## Deliverables (in `~/Downloads`)

- `PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0.zip` (265,082 bytes)
- `PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0.zip.sha256`: `faf5450d5055b394defe6e5bd4687c369cfbd36e54aa33ac1fb50db25b8c1f94`
- `PROTO_REFDATA_HANDOFF_FINAL_PRIVATE_v1_0.HANDOFF_VERIFICATION.txt`

## Mechanism chosen (RW-1)

- **Privilege:** the runtime role no longer has INSERT on `refdata.release` or `refdata.price`. It has SELECT only on both.
- **One writer:** `refdata.publish_release` is now SECURITY DEFINER. It is owned by `cyph_prd_owner`, which is not a superuser. Its `search_path` is fixed to `pg_catalog, pg_temp`. EXECUTE is revoked from PUBLIC and granted to the runtime role only. Its logic is unchanged, so every publication still writes its audit event.
- **Two triggers that bind the owner role too:**
  - `price_sealed` refuses a price row unless its release was created in the same transaction.
  - `release_complete` checks at commit that a new release holds exactly `row_count` price rows, has exactly one PUBLISHED audit event, and belongs to a stage marked PUBLISHED.

## What changed in the schema

- One GRANT narrowed.
- Two trigger functions and two triggers added.
- One function changed to SECURITY DEFINER, with a fixed `search_path` and an explicit EXECUTE grant.
- No table, column or constraint changed. `refdata.lookup` is unchanged.

## New assertion counts

| | Candidate | Final |
|---|---|---|
| Expected results per campaign | 202 | 218 |
| Assertions | 34 | 41 (A32 to A38 added) |
| Release invariant rows (new file) | 0 | 9 |
| Outcome files compared | 8 | 9 |

- The 202 earlier expectations are unchanged. The 7 outcome files other than assertions are byte-identical to the candidate's in both campaigns, lookups included.
- Both of Friday's probes, run verbatim as the runtime role, are refused with "permission denied". The hash of every published row and both affected lookups are the same before and after.
- Both campaigns pass 218 of 218 and are identical. Both controls are caught: F02, and F14, F16, F18, S06.
- Before the fix, the new checks failed on the candidate's schema: both probes were accepted and 22 checks failed. That run is kept in the ZIP.

## What I could not do

- **PostgreSQL 16 not tested.** RW-1 ran on 17.12 only; no other server is installed here. It needs PostgreSQL 13 or newer.
- **R-1 to R-17 mapping still missing.** The contract-draft review file has not reached the VM, and the verdict does not list the items.
- **I did not repeat Friday's independent checks.** They are summarised and attributed to her.

## Limits of the sealing

- It binds the runtime role. The owner role or a superuser can still drop a trigger or replace the function.
- A publication run inside a savepoint or an EXCEPTION block is refused. The pipeline does neither.
- Staging is still trusted (QF-R4, not changed). The runtime role can still stage invented rows and publish them through the function, and can insert audit and update-check rows directly.

## One slip

I first wrote the new invariant expectations with wrong row counts for the six synthetic releases. I corrected them from the existing `releases.csv` before any run. No expectation was changed after a run.

## RW-2 records

- **Friday's runtime** is in `DEPENDENCIES.md` and `RESTORE_WITHOUT_REPOSITORY.md`.
- **The verdict** is in `QA_RECORDS/`, unchanged, with its SHA-256.
- **Her independent checks** are summarised in `ENGINEERING_REPORT.md` section 11 and `FINDINGS.md` section 7.
- **QF-R1 to QF-R4** are in `FINDINGS.md` section 6 and `PHASE_4_5_TRANSFER.md` section 4.
- I also added RD-13 to RD-15 to `OPEN_DECISIONS.md` for QF-R2 to QF-R4. That was not ordered.

## Left on disk

All throwaway servers are stopped. A new one from this verification is in `~/.cache/cyph-protos/refdata/verify_rw1_173217`. The candidate ZIP in `~/Downloads/_ARCHIVE` is untouched. Math module and PROTO-FUL-API: no file changed.

```
🔔 GIT REMINDER — uncommitted work:
  LABS/PROTOTYPES/PROTO-REFDATA/ (still untracked; now with the RW-1 schema, new checks, QA verdict),
  agent_docs/, RECOVERY.md. The FUL slice, evidence/ and expected lookups stay git-ignored.
Suggested: git add -A && git commit -m "PROTO-REFDATA: seal published tables (RW-1), QA records (RW-2)"
→ Your call. I will not run it.
```

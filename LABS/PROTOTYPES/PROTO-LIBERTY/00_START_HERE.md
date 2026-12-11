**Real Liberty verification: BLOCKED.** A live read-only test was approved and attempted (Part B). The Liberty service could not be reached from the build VM, and no sign-in was attempted. Nothing in this package verifies anything about Liberty.

# 00_START_HERE — PROTO-LIBERTY (#7), local import rehearsal

**Final v1.0, 2026-12-10.** The replacement for the candidate, reworked on the QA Lead's verdict of 2026-12-10 (Part A accepted with rework; Parts B and C blocked before sign-in). For her independent rerun. Closure of Part A is not claimed here; it is hers.

**What changed since the candidate** is listed file by file in `CHANGES_SINCE_CANDIDATE.md`. In short: run ownership no longer rests on a lock a caller can take (RW-1); one bad row no longer stops a page (RW-2); the claim dropped on a restart is tested and stated (RW-3). The candidate's 804 checks and its 414 frozen files are unchanged.

## What this is

It validates **our importer** against a **simulated feed**, with two invented pharmacies and invented claims. Every pharmacy, key, NPI, claim, drug code and amount in the package is made up. The two invented NPIs fail the NPI check digit.

## The three parts

| Part | What | State |
|---|---|---|
| A | The local rehearsal (contract and Addendum 01), with the rework | Complete: 1,092 of 1,092 checks in each of two campaigns (the candidate's 804, unchanged, and 288 new); ten controls caught |
| B | Live read-only discovery against Liberty, one store (Addendum 02) | **BLOCKED**: the service was not reached; 1 of 40 requests used; no sign-in attempted |
| C | The real pages through our importer | **Did not run**: there are no pages |

**The QA Lead cannot rerun Parts B and C and will not be sent the live folder.** Her review of them is of `REQUEST_PLAN.md`, the scripts in `scripts/live/`, `LIBERTY_LIVE_FINDINGS.md`, the ledger and the leak check in `live_results/`.

## Read in this order

1. `FINDINGS.md`: what was shown, what was not, and the list of what needs approved Liberty access.
2. `LIBERTY_LIVE_FINDINGS.md`: why Part B is blocked and how to run it once the service is reachable.
3. `ENGINEERING_REPORT.md`: roles and isolation, run ownership after the rework (section 2a), rows that cannot be stored (2b), the old-versus-new rule, how each failure is produced, how the expected results were made, counts, controls, my mistakes.
4. `FEED_ASSUMPTIONS.md`: every rule of the simulated feed, each marked assumed.
5. `OPEN_DECISIONS.md`: what the Director and the QA Lead must decide or confirm.
6. `PHASE_5_TRANSFER.md`, `DEPENDENCIES.md`, `RESTORE_WITHOUT_REPOSITORY.md`.

## Check it yourself

Without a database, about a minute:

```
bash scripts/verify_offline.sh          # ends: VERIFY_OFFLINE: ALL OK
```

With a newly initialised private server, about twenty minutes (steps in `RESTORE_WITHOUT_REPOSITORY.md`). **A server set up for the candidate must run `scripts/setup_admin.sh` again first:** the bootstrap now makes the owner role a member of the importer role, and without that no run can be opened (`PLB08`).

```
bash scripts/run_all.sh /some/new/folder      # ends: RUN_ALL: ALL OK
```

## The contract

| File | SHA-256 |
|---|---|
| `CONTRACT.md` (the contract v1.0, unchanged) | `9fb743c8485556684cfd5b077a330164e587afd14f90dd1b7546d1e22eae9031` |
| `QA_RECORDS/QA_LEAD_REVIEW_PROTO_LIBERTY_SCOPE_2026-12-09.md` | `ede05cfff9aa65bd9c0038d59900023fda8e8ea4d492dac01ef52786be86ff0c` |
| `QA_RECORDS/CONTRACT_PROTO_LIBERTY_ADDENDUM_01_2026-12-09.md` | `53427a84fec0935822d6432e1b522e90f4858b3a7a91d5378ce3fc580ac03c2c` |
| `QA_RECORDS/CONTRACT_PROTO_LIBERTY_ADDENDUM_02_2026-12-09.md` | `65a406dbde57851ab9dcebc94793056258adff7a8d15943f7efae847e2e4f3ff` |
| `QA_RECORDS/PROTO_LIBERTY_ENGINEER_QUESTIONS_2026-12-09.md` (my questions) | `65a96a426f55edb271ec77ab10c8f1722d5843ca44103aec5b0268d828a97aca` |
| `QA_RECORDS/QA_LEAD_VERDICT_PROTO_LIBERTY_2026-12-10.md` (the verdict on the candidate) | `2726c8d76660f1bf5ad1a4ab2434752a73beddb3309ec2d4485c1222ef44a4b7` |

All six were copied, not retyped. I found no contradiction between the contract and the review.

## What is not in the package

No credential. No real base address, user name, password, key or NPI. No raw response and no row of real data (none exists). None of Frank's three files. No env, endpoint or password file. The database passwords and the endpoint file live under `~/.config/cyph-protos/`, outside the module.

## Boundaries kept

No git add, commit or push. Nothing installed. No env file opened. No gcloud. No product, DEV, QA or production database. The other prototypes' databases are refused by name and were not touched. Part A used no network. Part B opened connections to the one Liberty host only, and none completed. **The rework made no live request and no connection check, and did not open, list, read or change the live folder or the credentials file.** `LIBERTY_LIVE_FINDINGS.md` and `live_results/` are as they were in the candidate.

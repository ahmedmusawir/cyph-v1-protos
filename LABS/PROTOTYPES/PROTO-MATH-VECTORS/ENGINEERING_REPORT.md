# PROTO-MATH-VECTORS — ENGINEERING REPORT

**Engineer:** Claudy · **Date:** 2026-12-01 (Asia/Dhaka) · **Authority:** `CONTRACT.md` v1.0 and the Director's isolation waiver of 2026-12-01.

This is engineering output for Friday's review. It is not an independent QA certification and claims none.

> **Rework addendum, 2026-12-02.** Sections 1–7 are the original submission of 2026-12-01 and are left as submitted (65 assertions per path, 40 rows). Section 8 records Friday's verdict, rework items RW-1 and RW-2, and the current results: **69 of 69 on each path, 42 rows**. Where the two differ, section 8 is current.

## 1. What ran

| Item | Value |
|---|---|
| Machine | `moose-VMware-Ubuntu-1`, Ubuntu 24.04.5 LTS, kernel 7.0.0-43, x86_64, VMware guest |
| Repository | `/home/moose/NEXTJS/CYBER_PHARMA/cyph-v1-protos`; origin `https://github.com/ahmedmusawir/cyph-v1-protos.git`; branch `setup/owedbook-import`; commit `39acaab`; dirty (26 untracked top-level entries, nothing staged; this module is untracked) |
| Module | `LABS/PROTOTYPES/PROTO-MATH-VECTORS/` |
| PostgreSQL server | 17.12 (Ubuntu 17.12-1.pgdg24.04+1), native, cluster `17/main`, `listen_addresses = localhost`, UTF8 |
| Client | `psql` 19.0 |
| Database / role | `cyph_proto_math_vectors` / `cyph_pmv_runtime`, non-superuser, loopback TCP |
| DEV PostgreSQL | **DEV version not confirmed** |
| Reference documentation | PostgreSQL 17 numeric types: https://www.postgresql.org/docs/17/datatype-numeric.html |

Campaign command: `./scripts/campaign.sh` (log `evidence/CAMPAIGN_20261201T080019Z.log`, exit 0).

## 2. Results

### 2.1 Settled assertions — both paths, both runs

| Category | Row-wise NUMERIC | Set-based NUMERIC |
|---|---|---|
| Settled (GRADED) field assertions | 65 of 65 PASS | 65 of 65 PASS |

The 65 are field assertions, not vectors: 19 expected amounts, 11 owed amounts, 18 rounded rates, 9 methods, 4 WAC truncations, 2 raw rates and 2 statuses. The full list is in `REPORT.md` of either run. Open observations and not-applicable fields are not in this count.

| Other checks | Result |
|---|---|
| Half-to-even helper controls | 10 of 10 PASS |
| Integrity and structural checks | 13 of 13 PASS |
| Row-wise versus set-based agreement | 360 of 360 case-field comparisons agree, NULL-safe; 40 rows each; 0 missing, 0 extra, 0 duplicate IDs |
| Open observations recorded (not graded) | 36 fields |
| Not-applicable fields | 22 |
| Fixture rows / vectors | 40 scenario rows / 28 vectors |

### 2.2 HARNESS-FAIL-CONTROL-01 (R3)

`./scripts/run.sh --control fixtures/control/HARNESS-FAIL-CONTROL-01.csv` — the same runner, grading SQL and exit rule as a normal run. One value was overridden inside the grading session only: V-11 expected 118.64 → 118.65.

- Reported: `ASSERTION FAIL (2 failing checks)` — the one altered assertion failing on each of the two paths (actual 118.64 against wrong expected 118.65). Graded 64 of 65 on each path.
- **Process exit code: 1.** The run completed; it was not a launch or syntax error.
- Canonical fixture files re-verified against `fixtures/FIXTURES_SHA256.txt` afterwards: 4 of 4 OK. The canonical expectation table was never written.
- Evidence: `evidence/control/PMV-20261201T080020Z-control/`. It is outside every normal count.

### 2.3 Reset and repeat (criterion 8)

Schema `pmv` was dropped, rebuilt and reloaded between the runs. `scripts/compare_runs.sh` found all ten result files byte-identical between run 1 and run 2, including the float8 file, plus identical fixture file hashes and identical in-database fixture digests. No float8 or environmental difference appeared.

### 2.4 NUMERIC versus float8

Three one-cent differences and one representation difference; all others zero. Details and traces in `FINDINGS.md` §4.

| Case | NUMERIC | float8 |
|---|---|---|
| SUP-DIVERGENCE-01 | 644.67 | 644.66 |
| SUP-MIDPOINT-01 | 134.08 | 134.07 |
| V-10 historical brand-default (ungraded) | 68.24 | 68.23 |
| V-15 | no money, `TAKE_ACTION` | 0 |

## 3. Engineering walkthrough (criterion 9)

Values below are from `evidence/PMV-20261201T080022Z-normal`.

1. **Source loading.** `source_hashes.txt`: ledger `b3d2763f…eb19` OK, 11 of 11 originals OK from `SOURCE_ORIGINALS/`, bundle manifest 3 of 3 OK, supplied contract OK. `fixture_hashes.txt`: 4 of 4 fixture files OK before grading. `sql/50_load.sql` uses `\copy` into NUMERIC and text columns; `integrity.csv` shows 40 cases loaded and every required vector ID present; `db_fixture_digest.txt` is identical in both runs.
2. **Half-to-even helper.** `sql/10_half_even.sql` scales the magnitude by 100000, splits integer and fraction, keeps below one half, steps above, and on exactly one half adds `mod(integer, 2)`. `helper_controls.csv`: 0.123445 → 0.12344, 0.123455 → 0.12346, −0.123445 → −0.12344, −0.123455 → −0.12346, zero, and four ordinary below/above values, all PASS. The same file shows built-in `round()` returning ±0.12345 on the two even-neighbour ties.
3. **V-06 WAC stages.** 892.34 × 100000 = 89234000; divided by 30: quotient 2974466, remainder 20 (`wac_boundary.csv`) → per-unit 29.74466 (truncated, not 29.74467) → × 0.96 = 28.5548736 → half-to-even 28.55487 → × 30 = 856.6461 → + 10.64 = 867.2861 → floor 867.28 → owed 67.28. Each stage is a graded field and passes on both paths. The row-wise path truncates with `div()`, the set-based path with the remainder identity; neither forms a rounded quotient.
4. **V-16, all three.** 0.1522224 → 0.15222 → 24.33; 0.1232246 → 0.12322 → 21.72; 0.086888 → 0.08689 → 18.46. All PASS on both paths. Unrounded-rate diagnostic: 24.34, 21.73, 18.45.
5. **Midpoint control.** SUP-MIDPOINT-01: rate 0.12344, expected 134.08, PASS on both paths. Half-away diagnostic: 134.09.
6. **Divergence trace.** SUP-DIVERGENCE-01: NUMERIC 634.03 + 10.64 = 644.67 exactly, floor 644.67, PASS. float8 scaled intermediate 64466.99999999999, result 644.66, difference +0.01.
7. **Open-rule report.** The OBSERVED section of `REPORT.md` lists all 36 observed fields with the reference value where the ledger gives one. Summary in `FINDINGS.md` §3.

## 4. How the contract points were met

- **Two paths (R1).** `pmv.calc_row` is a procedural function; `pmv.calc_set` is one relational statement. Check `STRUCT-SET-INDEPENDENT` confirms the view's definition does not reference the function. They share only `pmv.half_even`.
- **No float on graded paths.** `STRUCT-NUMERIC-OUTPUTS`: all 14 numeric output columns are type numeric. `STRUCT-NO-FLOAT-IN-GRADED-CODE`: no float, double precision or real token in the helper, the function or either view. Fixture columns are unconstrained NUMERIC.
- **Expected values.** Copied from the ledger and contract; none came from the implementation. No expectation was changed after the first execution. The first execution passed; no implementation defect was found by the vectors.
- **Exit status.** 0 / 1 / 2 / 3 as in `README.md`; a completed run with open observations exits 0 and says so.
- **Connection guard (waiver).** `scripts/guard_selftest.sh`, 4 of 4 cases PASS, in the campaign log: hostile inherited variables discarded; constants not overridable; a different database refused with exit 3; no `.env` loading and no gcloud command in the module's code.

## 5. Changes made after the first execution

Between the first execution (`PMV-20261201T075927Z-normal`) and the campaign, three harness changes were made, none to fixtures or calculations: trailing zeros trimmed in printed tables; the preserved Python script's output captured per run; the guard self-test added. Results are the same in all three normal runs.

## 6. Limits and incomplete items

1. **DEV version not confirmed.** Contract §4 says environment evidence must not be claimed complete without it. It is not claimed complete.
2. **Isolation.** Criterion 3 asks for no product checkouts or credentials. That is not true of this VM; the run relies on the Director's waiver instead.
3. **Repository origin** is recorded with limits (Appendix E.6): new repository, no inherited history, earlier GitHub rewrites not knowable locally.
4. **Not exercised:** as-of-date lookups (no vector supplies dates), V-19 cash classification, V-20 Medicare classification (structural check only).
5. **Judgement calls for Friday:** method graded only where the ledger states one; "valid rate" read as greater than zero; default behaviour for non-positive quantity and blank classification is "not priced, flagged open", with alternatives as separate observation rows.
6. **Vectors are synthetic.** They are 28 examples, not a search. Agreement between two paths written by the same engineer is a consistency check, not independent verification.
7. **Git.** Nothing added, committed or pushed. The repository is public; the Director decides visibility and the OwedBook import separately.

## 7. Reproduce

```bash
cd ~/NEXTJS/CYBER_PHARMA/cyph-v1-protos/LABS/PROTOTYPES/PROTO-MATH-VECTORS
./scripts/campaign.sh
```

Evidence: `evidence/README.md`. Readable results, current fixtures: `evidence/PMV-20261202T034331Z-normal/REPORT.md` (original submission: `evidence/PMV-20261201T080022Z-normal/REPORT.md`).

## 8. Rework RW-1 and RW-2 (2026-12-02)

**Authority.** QA Lead verdict dated 2026-12-01, relayed by the Director: ARITHMETIC PASS; prototype exit accepted with RW-1 and RW-2 pending; not a Gate Q certificate. Same contract, same six waiver conditions. This section reports the rework for Friday's review and claims neither closure nor certification.

**Disposition.** RW-1 implemented and run. RW-2 implemented and run. Both await Friday's review.

### 8.1 Final campaign results

`./scripts/campaign.sh`, log `evidence/CAMPAIGN_20261202T034326Z.log`, exit 0, PostgreSQL 17.12.

| Check | Row-wise NUMERIC | Set-based NUMERIC |
|---|---|---|
| Settled (GRADED) field assertions, run 1 | 69 of 69 PASS | 69 of 69 PASS |
| Settled (GRADED) field assertions, run 2 | 69 of 69 PASS | 69 of 69 PASS |

| Check | Result |
|---|---|
| Path agreement | 378 of 378 case-field comparisons agree, NULL-safe; 42 rows on each path; 0 missing, 0 extra, 0 duplicate IDs |
| Half-to-even helper controls | 10 of 10 PASS |
| Integrity and structural checks | 13 of 13 PASS |
| Open observations / not applicable | 36 / 22 fields (unchanged) |
| Guard self-test | 4 of 4 PASS |
| Reset, reload, repeat | All ten result files byte-identical between run 1 and run 2; fixture hashes identical |
| Fixture integrity after the controls | 4 of 4 OK |
| NUMERIC versus float8 | Unchanged: the same four rows differ as in section 2.4. Both new rows give 36.24 on float8 as well |

The 69 are the original 65 plus four: expected and owed on each new row.

### 8.2 RW-1 — the two priced-path rows

Inputs for both: qty 90, AAC 0.28450, FUL 0.31000, generic, fee 10.64. Both have `calc_kind = priced`, so they run the ladder, half-to-even, floor and owed steps, not the subtraction-only branch.

| Row | Paid operand (supplied) | Method | Rate | qty × rate + fee | Expected (both paths) | Owed (both paths) | Verdict |
|---|---|---|---|---|---|---|---|
| `V-13#priced-path` | 27.10 | AAC | 0.28450 | 36.245 | 36.24 | 9.14 | PASS / PASS |
| `V-13b#priced-path` | 40.00 | AAC | 0.28450 | 36.245 | 36.24 | −3.76 | PASS / PASS |

Fixture change: two rows added to `cases.csv`, four to `expect.csv`, nothing else altered. The original files and manifest are kept in `fixtures/history/2026-12-01_original_submission/`, and the change record with old and new hashes is in `fixtures/README.md`. Method and rate were not added as graded fields, to keep to the four assertions ordered; they are covered by V-02 with the same inputs. The definition of paid stays open.

### 8.3 RW-1 — clamp mutation control (MUT-CLAMP-OWED-01)

`scripts/mutation_control.sh`. Evidence: `evidence/control/MUT-CLAMP-OWED-01-20261202T034328Z/` and the graded mutated run `evidence/control/PMV-20261202T034329Z-mutation/`.

- **Mutation.** One line in each priced path, generated as copies in the evidence directory (`mutation_20.diff`, `mutation_30.diff`): owed becomes `CASE WHEN expected − paid < 0 THEN 0 ELSE expected − paid END`. The files in `sql/` are never edited.
- **Installed for real.** Server-side digests of `calc_row` and `calc_set` changed (`bb750405…` → `678bfd94…`; `a23f2474…` → `754385cb…`); two clamp comparisons found in the installed code, one per path.
- **Graded with the normal runner and canonical expectations.** `ASSERTION FAIL (2 failing checks)`, exit **1**: `V-13b#priced-path` owed returned 0 against expected −3.76 on the row-wise path and on the set-based path. Graded 68 of 69 on each.
- **What still passed under the mutation.** All 65 original assertions, including subtraction-only `V-13b` (−3.76), and `V-13#priced-path` (9.14). The original fixture set could not have caught this defect.
- **Restoration.** Schema rebuilt from canonical `sql/`. `sql/20_calc_row.sql` and `sql/30_calc_set.sql` hashes unchanged; installed code digests identical to before the mutation; zero clamp comparisons in the installed code; fixture hashes 4 of 4 OK. Normal run 2 then passed 69 of 69 on both paths and matched run 1 byte for byte.
- **Restore on every exit path.** The script reinstalls the canonical code on success, failure and interruption.

`run.sh` gained one option, `--mutation <id>`. It changes only the label and the output directory (`evidence/control/`); grading SQL, expectations and exit rule are the normal ones.

### 8.4 RW-2 — successful wrong-database login control (GUARD-IDENTITY-CONTROL-01)

`scripts/guard_identity_control.sh`. Evidence: `evidence/control/GUARD-IDENTITY-CONTROL-01-20261202T034326Z/control.log`.

| Step | Output | Result |
|---|---|---|
| A. Normal passfile, database `postgres` | `fe_sendauth: no password supplied` → `GUARD REFUSAL: cannot connect to the prototype database`, exit 3 | The existing fail-closed check, preserved |
| B. Temporary wildcard passfile, read-only session | `authenticated session: database=postgres session_user=cyph_pmv_runtime server=127.0.0.1:5432 backend_pid=… transaction_read_only=on`; own `pg_stat_activity` row shows `datname=postgres`; psql exit 0 | Login succeeded |
| C. Unmodified `pmv_guard_post` on that connection | `GUARD REFUSAL: unexpected server identity: postgres|cyph_pmv_runtime|cyph_pmv_runtime|f|127.0.0.1|5432|17` | Exit **3**; message present; identity string read from the server after login |
| D. Normal guard afterwards | `pmv_guard` accepted the fixed target; `guard.sh` hash recorded | Guard unchanged |

- The temporary passfile was created in `~/.config/cyph-protos/` (outside the repo) with mode 0600, never printed, and removed; an EXIT/INT/TERM/HUP trap covers failure and interruption. A leak check confirms the credential is absent from the log.
- No database was created or written; both sessions ran with `default_transaction_read_only=on`.
- `guard.sh` was not edited. The control has no arguments, the wrong database is a constant, and no runtime script calls it. The relocated env file was not opened.

### 8.5 Wrong-expectation control, rerun

HARNESS-FAIL-CONTROL-01 unchanged (V-11 expected 118.64 → 118.65 in the grading session only): `ASSERTION FAIL (2 failing checks)`, exit **1**, graded 68 of 69 on each path. Evidence `evidence/control/PMV-20261202T034328Z-control/`. Outside the normal counts.

### 8.6 What changed in this rework

| File | Change |
|---|---|
| `fixtures/cases.csv`, `fixtures/expect.csv`, `fixtures/FIXTURES_SHA256.txt` | Two rows / four expectations added; manifest regenerated |
| `fixtures/history/2026-12-01_original_submission/` | Original fixtures and manifest preserved |
| `scripts/mutation_control.sh`, `scripts/guard_identity_control.sh` | New controls |
| `scripts/run.sh` | `--mutation <id>` label option |
| `scripts/campaign.sh` | Runs the two new controls and requires them |
| `README.md`, `FINDINGS.md`, `fixtures/README.md`, `evidence/README.md`, `CONTRACT.md` Appendix E.8, this section | Documentation |

Not changed: every file in `sql/`, `scripts/guard.sh`, `scripts/reset.sh`, every existing fixture row and expectation, and all 2026-12-01 evidence.

### 8.7 Notes for the reviewer

1. **Two rework campaigns exist.** The first (log `CAMPAIGN_20261202T034251Z.log`, also exit 0 and 69/69) planted the clamp with `GREATEST(x, 0)`. In the set-based path that also turned NULL owed into 0, so the mutated run showed a third failure, path agreement with 16 disagreements. I rewrote the mutation to leave NULL alone so the control shows the new row doing the catching by itself, and reran. Both are kept; `evidence/README.md` marks the final one.
2. **One discarded directory.** The very first invocation of the RW-2 control had a shell bug (it exited before writing its exit code and checksum). Its log showed the same PASS result. I removed that incomplete directory before any campaign ran. No other evidence was removed.
3. **Limits from section 6 still stand**, including "DEV version not confirmed". Friday's reproduction on PostgreSQL 16.15 and 17.12 is Friday's verification (FINDINGS F-RW-3); my runs are 17.12 only.
4. **Git.** Nothing added, committed or pushed. Repository visibility and the OwedBook import are untouched.

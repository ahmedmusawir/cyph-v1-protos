# PROTO-MATH-VECTORS run report

Engineering output only. It is not a QA verdict; Friday reviews this evidence independently.

## Run

```
run_id: PMV-20261201T075927Z-normal
mode: normal
started_local: 2026-12-01T13:59:27+0600 (+06; system timezone Asia/Dhaka)
started_utc: 2026-12-01T07:59:27Z
hostname: moose-VMware-Ubuntu-1
os: Ubuntu 24.04.5 LTS; kernel 7.0.0-43-generic; arch x86_64; virtualization vmware
repo_path: /home/moose/NEXTJS/CYBER_PHARMA/cyph-v1-protos
repo_origin: https://github.com/ahmedmusawir/cyph-v1-protos.git
repo_branch: setup/owedbook-import
repo_commit: 39acaab1e9700729ac3cb87033d5a5e31f8be94e
repo_dirty_state: 26 untracked/modified top-level entries; module LABS/ is untracked (nothing in this module is committed; Director retains git authority)
module_path: LABS/PROTOTYPES/PROTO-MATH-VECTORS
psql_client: psql (PostgreSQL) 19.0 (Ubuntu 19.0-2.pgdg24.04+1)
database_endpoint: 127.0.0.1:5432 database=cyph_proto_math_vectors role=cyph_pmv_runtime (password not recorded)
dev_postgresql_version: DEV version not confirmed
```

## PostgreSQL

```
server_version: PostgreSQL 17.12 (Ubuntu 17.12-1.pgdg24.04+1) on x86_64-pc-linux-gnu, compiled by gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, 64-bit
server_version_num: 170012
current_database: cyph_proto_math_vectors; current_user: cyph_pmv_runtime; superuser: false
server_address: 127.0.0.1:5432
listen_addresses: localhost
server_encoding: UTF8; lc_numeric: en_US.UTF-8; lc_collate: en_US.UTF-8
extra_float_digits (session default): 1
integer_datetimes: on; TimeZone: UTC
postmaster_start: 2026-12-01 07:20:26.065156+00
schema_objects: 12
```

## Counts by category

| category | path | total | pass | fail |
|---|---|---|---|---|
| settled field assertions (GRADED) | row-wise NUMERIC | 65 | 65 | 0 |
| settled field assertions (GRADED) | set-based NUMERIC | 65 | 65 | 0 |
| half-to-even helper controls | shared primitive | 10 | 10 | 0 |
| integrity and structural checks | both | 13 | 13 | 0 |
| path agreement comparisons (case x field) | row-wise vs set-based | 360 | 360 | 0 |
| open observations (OBSERVED, not graded) | both | 36 |  |  |
| not applicable fields | both | 22 |  |  |
| fixture scenario rows | both | 40 |  |  |
| distinct vectors | both | 28 |  |  |

Open observations and not-applicable fields are never counted as passes.

## Integrity and structural checks

| check_id | verdict | detail |
|---|---|---|
| COVERAGE-ROW | PASS | fixture cases 40; row-wise rows 40; missing 0; extra 0 |
| COVERAGE-SET | PASS | fixture cases 40; set-based rows 40; missing 0; extra 0 |
| EXPECTATION-COVERAGE | PASS | cases with no expectation row 0; priced/owed cases lacking an expected or owed row 0 |
| NONEMPTY | PASS | 40 fixture cases loaded |
| PATH-AGREEMENT | PASS | 360 case-field comparisons; 0 disagreements (NULL-safe) |
| REQUIRED-VECTORS | PASS | all required vector IDs present |
| STRUCT-NO-FLOAT-IN-GRADED-CODE | PASS | 0 float/double/real tokens in pmv.half_even, pmv.calc_row, pmv.calc_row_all, pmv.calc_set |
| STRUCT-NUMERIC-OUTPUTS | PASS | 14 numeric output columns checked on both paths; 0 not of type numeric |
| STRUCT-SET-INDEPENDENT | PASS | pmv.calc_set definition does not reference pmv.calc_row or pmv.calc_row_all |
| STRUCT-V20 | PASS | 0 references to payer/contract/Medicare/Tricare in either graded calculation; fixture table has no payer-type column. Limitation: this shows the arithmetic has no payer input; it does not test Medicare classification |
| UNIQUE-IDS | PASS | duplicate IDs: row-wise 0; set-based 0 (fixture IDs are a primary key) |
| V-16-SUBCASES | PASS | 3 V-16 sub-cases |
| WAC-BOUNDARY | PASS | 8 WAC cases: q*d <= wac*100000 < (q+1)*d holds and both paths equal q/100000 |

## Half-to-even helper controls

| control_id | kind | input | expected | half_even_result | verdict | builtin_round_result | builtin_round_note |
|---|---|---|---|---|---|---|---|
| HE-ABOVE-NEG | negative above tie | -0.1234451 | -0.12345 | -0.12345 | PASS | -0.12345 | same |
| HE-ABOVE-POS | ordinary above tie | 0.1234451 | 0.12345 | 0.12345 | PASS | 0.12345 | same |
| HE-BELOW-NEG | negative below tie | -0.1234449 | -0.12344 | -0.12344 | PASS | -0.12344 | same |
| HE-BELOW-POS | ordinary below tie | 0.1234449 | 0.12344 | 0.12344 | PASS | 0.12344 | same |
| HE-EXACT-5DP | already five decimals | 4.15230 | 4.15230 | 4.15230 | PASS | 4.15230 | same |
| HE-TIE-EVEN-NEG | negative tie; even neighbour kept | -0.123445 | -0.12344 | -0.12344 | PASS | -0.12345 | DIFFERS (built-in round is not half-to-even) |
| HE-TIE-EVEN-POS | tie; even neighbour kept | 0.123445 | 0.12344 | 0.12344 | PASS | 0.12345 | DIFFERS (built-in round is not half-to-even) |
| HE-TIE-ODD-NEG | negative tie; odd neighbour steps to even | -0.123455 | -0.12346 | -0.12346 | PASS | -0.12346 | same |
| HE-TIE-ODD-POS | tie; odd neighbour steps to even | 0.123455 | 0.12346 | 0.12346 | PASS | 0.12346 | same |
| HE-ZERO | zero | 0 | 0.00000 | 0.00000 | PASS | 0.00000 | same |

## Settled (GRADED) field assertions — both paths

| case | field | fixture | row-wise | row verdict | set-based | set verdict | source |
|---|---|---|---|---|---|---|---|
| S-02 | expected | 26.70 | 26.7 | PASS | 26.7 | PASS | L7 S-02 |
| S-02 | method | AAC | AAC | PASS | AAC | PASS | L7 S-02 |
| S-02 | owed | 6.70 | 6.7 | PASS | 6.7 | PASS | L7 S-02 |
| S-02 | rate_rounded | 0.37800 | 0.378 | PASS | 0.378 | PASS | L7 S-02 |
| SUP-DIVERGENCE-01 | expected | 644.67 | 644.67 | PASS | 644.67 | PASS | C5.3: 76 x 8.34250 = 634.03000; + 10.64 = 644.67000 |
| SUP-MIDPOINT-01 | expected | 134.08 | 134.08 | PASS | 134.08 | PASS | C5.3: 1000 x 0.12344 = 123.44; + 10.64 = 134.08 |
| SUP-MIDPOINT-01 | rate_rounded | 0.12344 | 0.12344 | PASS | 0.12344 | PASS | C5.3 hand derivation: 12344.5 ties to even 12344 |
| V-01 | expected | 135.20 | 135.2 | PASS | 135.2 | PASS | L3 V-01 |
| V-01 | method | AAC | AAC | PASS | AAC | PASS | L3 V-01 |
| V-01 | owed | 17.20 | 17.2 | PASS | 17.2 | PASS | L3 V-01 |
| V-01 | rate_rounded | 4.15230 | 4.1523 | PASS | 4.1523 | PASS | L3 V-01 (rate 4.1523) |
| V-02 | expected | 36.24 | 36.24 | PASS | 36.24 | PASS | L3 V-02 |
| V-02 | method | AAC | AAC | PASS | AAC | PASS | L3 V-02 (row 4: FUL > AAC to AAC) |
| V-02 | rate_rounded | 0.28450 | 0.2845 | PASS | 0.2845 | PASS | L3 V-02 |
| V-03 | expected | 27.92 | 27.92 | PASS | 27.92 | PASS | L3 V-03 |
| V-03 | method | FUL | FUL | PASS | FUL | PASS | L3 V-03 |
| V-03 | owed | 2.92 | 2.92 | PASS | 2.92 | PASS | L3 V-03 |
| V-03 | rate_rounded | 0.19200 | 0.192 | PASS | 0.192 | PASS | L3 V-03 |
| V-04 | expected | 25.64 | 25.64 | PASS | 25.64 | PASS | L3 V-04 |
| V-04 | rate_rounded | 0.25000 | 0.25 | PASS | 0.25 | PASS | L3 V-04 |
| V-05 | expected | 55.19 | 55.19 | PASS | 55.19 | PASS | L3 V-05 |
| V-05 | method | GWAC | GWAC | PASS | GWAC | PASS | L3 V-05 |
| V-05 | owed | 5.19 | 5.19 | PASS | 5.19 | PASS | L3 V-05 |
| V-05 | rate_rounded | 1.48500 | 1.485 | PASS | 1.485 | PASS | L3 V-05 |
| V-05 | wac_unit_trunc | 1.48500 | 1.485 | PASS | 1.485 | PASS | L3 V-05 (per-unit trunc5 = 1.485) |
| V-06 | expected | 867.28 | 867.28 | PASS | 867.28 | PASS | L3 V-06 |
| V-06 | method | BWAC | BWAC | PASS | BWAC | PASS | L3 V-06 |
| V-06 | owed | 67.28 | 67.28 | PASS | 67.28 | PASS | L3 V-06 |
| V-06 | rate_rounded | 28.55487 | 28.55487 | PASS | 28.55487 | PASS | L3 V-06 |
| V-06 | raw_rate | 28.5548736 | 28.5548736 | PASS | 28.5548736 | PASS | L3 V-06 (29.74466 x 0.96) |
| V-06 | wac_unit_trunc | 29.74466 | 29.74466 | PASS | 29.74466 | PASS | L3 V-06 |
| V-07 | expected | 29.14 | 29.14 | PASS | 29.14 | PASS | L3 V-07 |
| V-07 | method | FUL | FUL | PASS | FUL | PASS | L3 V-07 |
| V-07 | owed | 3.14 | 3.14 | PASS | 3.14 | PASS | L3 V-07 |
| V-07 | rate_rounded | 0.18500 | 0.185 | PASS | 0.185 | PASS | L3 V-07 |
| V-07 | wac_unit_trunc | 0.24900 | 0.249 | PASS | 0.249 | PASS | L3 V-07 (24.90/100/1 to 0.249) |
| V-08 | expected | 35.54 | 35.54 | PASS | 35.54 | PASS | L3 V-08 |
| V-08 | rate_rounded | 0.24900 | 0.249 | PASS | 0.249 | PASS | L3 V-08 |
| V-09 | expected | 442.64 | 442.64 | PASS | 442.64 | PASS | L3 V-09 |
| V-09 | method | BWAC | BWAC | PASS | BWAC | PASS | L3 V-09 |
| V-09 | rate_rounded | 7.20000 | 7.2 | PASS | 7.2 | PASS | L3 V-09 |
| V-09 | raw_rate | 7.2 | 7.2 | PASS | 7.2 | PASS | L3 V-09 (7.5 x 0.96) |
| V-09 | wac_unit_trunc | 7.50000 | 7.5 | PASS | 7.5 | PASS | L3 V-09 (450/60/1 to 7.5) |
| V-11 | expected | 118.64 | 118.64 | PASS | 118.64 | PASS | L4 V-11 |
| V-11 | owed | 18.64 | 18.64 | PASS | 18.64 | PASS | L4 V-11 |
| V-11 | rate_rounded | 1.20000 | 1.2 | PASS | 1.2 | PASS | L4 V-11 |
| V-12 | expected | 36.24 | 36.24 | PASS | 36.24 | PASS | L4 V-12 |
| V-12 | owed | 14.14 | 14.14 | PASS | 14.14 | PASS | L4 V-12 |
| V-12 | rate_rounded | 0.28450 | 0.2845 | PASS | 0.2845 | PASS | L3 V-12 |
| V-13 | owed | 9.14 | 9.14 | PASS | 9.14 | PASS | L4 V-13; contract 6: 36.24 - 27.10 |
| V-13b | owed | -3.76 | -3.76 | PASS | -3.76 | PASS | L4 V-13b; contract 6: 36.24 - 40.00 |
| V-15 | status | TAKE_ACTION | TAKE_ACTION | PASS | TAKE_ACTION | PASS | L3 V-15; contract 6: explicit unpriceable/Take Action status |
| V-16a | expected | 24.33 | 24.33 | PASS | 24.33 | PASS | L3 V-16 |
| V-16a | rate_rounded | 0.15222 | 0.15222 | PASS | 0.15222 | PASS | L3 V-16 |
| V-16b | expected | 21.72 | 21.72 | PASS | 21.72 | PASS | L3 V-16 |
| V-16b | rate_rounded | 0.12322 | 0.12322 | PASS | 0.12322 | PASS | hand: 0.1232246 x 100000 = 12322.46; fraction below one half; keep 12322 |
| V-16c | expected | 18.46 | 18.46 | PASS | 18.46 | PASS | L3 V-16 |
| V-16c | rate_rounded | 0.08689 | 0.08689 | PASS | 0.08689 | PASS | hand: 0.086888 x 100000 = 8688.8; fraction above one half; step to 8689 |
| V-17 | expected | 10.85 | 10.85 | PASS | 10.85 | PASS | L3 V-17 |
| V-17 | rate_rounded | 0.07000 | 0.07 | PASS | 0.07 | PASS | L3 V-17 (rate 0.07) |
| V-18 | status | MATCH | MATCH | PASS | MATCH | PASS | L3 V-18: 004146 matched on BIN only |
| V-21 | expected | 36.24 | 36.24 | PASS | 36.24 | PASS | L4 V-21 |
| V-21 | method | AAC | AAC | PASS | AAC | PASS | L4 V-21: reference says brand; ladder row 2 |
| V-21 | owed | 11.24 | 11.24 | PASS | 11.24 | PASS | L4 V-21 |
| V-21 | rate_rounded | 0.28450 | 0.2845 | PASS | 0.2845 | PASS | L4 V-21 |

## Open observations (OBSERVED — not graded, no approval implied)

| case | field | row-wise | set-based | reference value | versus reference | open topic | source |
|---|---|---|---|---|---|---|---|
| S-01#uc-fee-on-uc | expected | 40.64 | 40.64 | 40.64 | equals reference | U&C fee leg | L7 S-01 Frank-summary reading |
| S-01#uc-fee-on-uc | owed | 10.64 | 10.64 | 10.64 | equals reference | U&C fee leg | L7 S-01 Frank-summary reading |
| S-01#uc-statute | expected | 35 | 35 | 35.00 | equals reference | U&C fee leg | L7 S-01 statute reading |
| S-01#uc-statute | owed | 5 | 5 | 5.00 | equals reference | U&C fee leg | L7 S-01 statute reading |
| S-03#rate-0.02977 | expected | 13.31 | 13.31 | 13.31 | equals reference | display precision | L7 S-03 informational |
| S-03#rate-0.02977 | owed | 9.32 | 9.32 |  |  | display precision | L7 S-03 gives no owed for this candidate |
| S-03#rate-0.02978 | expected | 13.32 | 13.32 | 13.32 | equals reference | display precision | L7 S-03 informational |
| S-03#rate-0.02978 | owed | 9.33 | 9.33 | 9.33 | equals reference | display precision | L7 S-03 demo screen |
| S-03#rate-0.02979 | expected | 13.32 | 13.32 | 13.32 | equals reference | display precision | L7 S-03 informational |
| S-03#rate-0.02979 | owed | 9.33 | 9.33 | 9.33 | equals reference | display precision | L7 S-03 demo screen |
| S-03#rate-0.0298 | expected | 13.32 | 13.32 | 13.32 | equals reference | display precision | L7 S-03 informational |
| S-03#rate-0.0298 | owed | 9.33 | 9.33 | 9.33 | equals reference | display precision | L7 S-03 demo screen |
| SUP-ZERO-QTY-01 | expected |  |  |  |  | negative/zero quantity | C6 |
| SUP-ZERO-QTY-01 | status | OPEN_NONPOSITIVE_QTY | OPEN_NONPOSITIVE_QTY |  |  | negative/zero quantity | C6; L6H: whether zero quantity is Take Action is open |
| SUP-ZERO-QTY-01#mechanical-formula | expected | 10.64 | 10.64 | 10.64 | equals reference | negative/zero quantity | L6H: formula gives expected = fee when rate > 0 |
| V-04 | method | TIE(AAC=FUL) | TIE(AAC=FUL) | FUL | differs from reference | tie label | L3 V-04 desktop label; proposed FUL on tie; not ruled |
| V-08 | method | TIE(GWAC=FUL) | TIE(GWAC=FUL) |  |  | tie label | L3 V-08: Path A FUL and Path B GWAC; proposed FUL; not ruled |
| V-09 | owed | 12.64 | 12.64 |  |  |  | ledger row supplies total_paid 430.00 but states no owed figure; none invented |
| V-10 | expected |  |  |  |  | blank-indicator fallback | L3 V-10 |
| V-10 | status | OPEN_BLANK_CLASSIFICATION | OPEN_BLANK_CLASSIFICATION |  |  | blank-indicator fallback | L3 V-10; contract 6: nothing graded that depends on the fallback |
| V-10#historical-brand-default | expected | 68.24 | 68.24 | 68.24 | equals reference | blank-indicator fallback | MATH_SPEC-07 as written; ledger erratum E-1 gives 68.23 in binary64 |
| V-10#historical-brand-default | method | BWAC | BWAC | BWAC | equals reference | blank-indicator fallback | L3 V-10 Path D (historical) |
| V-10#historical-brand-default | rate_rounded | 0.576 | 0.576 | 0.57600 | equals reference | blank-indicator fallback | L3 V-10 Path D (historical) |
| V-10#proposed-fallback-claim-flag | expected | 70.64 | 70.64 | 70.64 | equals reference | blank-indicator fallback | L4 V-10 proposed corrected expectation; no approval implied |
| V-10#proposed-fallback-claim-flag | method | GWAC | GWAC | GWAC | equals reference | blank-indicator fallback | L3 V-10 Path A/B |
| V-10#proposed-fallback-claim-flag | rate_rounded | 0.6 | 0.6 | 0.60000 | equals reference | blank-indicator fallback | L4 V-10 |
| V-14 | expected |  |  |  |  | negative/zero quantity | L5: no rule; recommendation is not to price |
| V-14 | owed |  |  |  |  | negative/zero quantity | L3 V-14: must not silently yield +7.13 |
| V-14 | status | OPEN_NONPOSITIVE_QTY | OPEN_NONPOSITIVE_QTY |  |  | negative/zero quantity | L3 V-14; L5 |
| V-14#mechanical-formula | expected | -14.97 | -14.97 | -14.97 | equals reference | negative/zero quantity | L3 V-14 extracted desktop result |
| V-14#mechanical-formula | owed | 7.13 | 7.13 | 7.13 | equals reference | negative/zero quantity | L3 V-14 extracted desktop result |
| V-15 | expected |  |  | 0.00 | differs from reference | NULL versus 0 representation | L3 V-15 desktop 0.00; proposed NULL with status |
| V-15 | owed |  |  | 0.00 | differs from reference | NULL versus 0 representation | L3 V-15 desktop 0.00; proposed NULL with status |
| V-18 | method | 4146 | 4146 | 4146 | equals reference | key format proposal | L3 V-18 extracted lstrip gives 4146; web key representation is proposed |
| V-18-CONTAM | status | NO_MATCH | NO_MATCH | NO_MATCH | equals reference | apostrophe normalization proposal | L3 V-18 extracted: contaminated value does not match |
| V-18-CONTAM#proposed-normalizer | status | MATCH | MATCH | MATCH | equals reference | apostrophe normalization proposal | L4 V-18 proposed normalizer |

## Not applicable fields

| case | field | open topic | reason |
|---|---|---|---|
| SUP-DIVERGENCE-01 | owed |  | C5.3: no owed assertion without a supplied paid amount |
| SUP-MIDPOINT-01 | owed |  | no paid amount supplied |
| SUP-ZERO-QTY-01 | owed |  | no paid amount supplied |
| SUP-ZERO-QTY-01#mechanical-formula | owed |  | no paid amount supplied |
| V-02 | owed | definition of paid | ledger row gives no owed figure; total_paid and payment both present |
| V-04 | owed |  | no paid amount in the ledger row |
| V-08 | owed |  | no paid amount in the ledger row |
| V-10 | owed |  | no paid amount in the ledger row |
| V-10#historical-brand-default | owed |  | no paid amount in the ledger row |
| V-10#proposed-fallback-claim-flag | owed |  | no paid amount in the ledger row |
| V-13 | expected |  | expected 36.24 is a supplied operand here |
| V-13b | expected |  | expected 36.24 is a supplied operand here |
| V-16a | owed |  | no paid amount in the ledger row |
| V-16b | owed |  | no paid amount in the ledger row |
| V-16c | owed |  | no paid amount in the ledger row |
| V-17 | owed |  | no paid amount in the ledger row |
| V-19 | expected | cash override | no money in this vector |
| V-19 | owed | cash override | no money in this vector |
| V-19 | status | cash override | non-arithmetic; both behaviours recorded in the case row |
| V-20 | expected |  | no money change in this vector |
| V-20 | owed |  | no money change in this vector |
| V-20 | status | Medicare reference source | non-arithmetic; see integrity check STRUCT-V20 |

## Per-vector comparison: row-wise NUMERIC, set-based NUMERIC, float8

| case | origin | status | method | WAC unit (trunc 5) | raw rate | rate (half-even 5) | qty x rate | fee | before floor | fixture expected | grade mode | row expected | row vs fixture | set expected | set vs fixture | row - set | paths agree | float8 expected | row - float8 | set - float8 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S-01#uc-fee-on-uc | original | PRICED | AAC |  | 1 | 1.00000 | 30 | 10.64 | 40.64 | 40.64 | OBSERVED | 40.6400000000000000 | OBSERVED | 40.6400000000000000 | OBSERVED | 0.0000000000000000 | AGREE | 40.64 | 0.0000000000000000 | 0.0000000000000000 |
| S-01#uc-statute | original | PRICED | AAC |  | 1 | 1.00000 | 30 | 10.64 | 40.64 | 35.00 | OBSERVED | 35.00 | OBSERVED | 35.00 | OBSERVED | 0.00 | AGREE | 35 | 0.00 | 0.00 |
| S-02 | original | PRICED | AAC |  | 0.378 | 0.37800 | 16.065 | 10.64 | 26.705 | 26.70 | GRADED | 26.7000000000000000 | PASS | 26.7000000000000000 | PASS | 0.0000000000000000 | AGREE | 26.7 | 0.0000000000000000 | 0.0000000000000000 |
| S-03#rate-0.02977 | original | PRICED | SUPPLIED |  | 0.02977 | 0.02977 | 2.6793 | 10.64 | 13.3193 | 13.31 | OBSERVED | 13.3100000000000000 | OBSERVED | 13.3100000000000000 | OBSERVED | 0.0000000000000000 | AGREE | 13.31 | 0.0000000000000000 | 0.0000000000000000 |
| S-03#rate-0.02978 | original | PRICED | SUPPLIED |  | 0.02978 | 0.02978 | 2.6802 | 10.64 | 13.3202 | 13.32 | OBSERVED | 13.3200000000000000 | OBSERVED | 13.3200000000000000 | OBSERVED | 0.0000000000000000 | AGREE | 13.32 | 0.0000000000000000 | 0.0000000000000000 |
| S-03#rate-0.02979 | original | PRICED | SUPPLIED |  | 0.02979 | 0.02979 | 2.6811 | 10.64 | 13.3211 | 13.32 | OBSERVED | 13.3200000000000000 | OBSERVED | 13.3200000000000000 | OBSERVED | 0.0000000000000000 | AGREE | 13.32 | 0.0000000000000000 | 0.0000000000000000 |
| S-03#rate-0.0298 | original | PRICED | SUPPLIED |  | 0.0298 | 0.02980 | 2.682 | 10.64 | 13.322 | 13.32 | OBSERVED | 13.3200000000000000 | OBSERVED | 13.3200000000000000 | OBSERVED | 0.0000000000000000 | AGREE | 13.32 | 0.0000000000000000 | 0.0000000000000000 |
| SUP-DIVERGENCE-01 | supplemental | PRICED | SUPPLIED |  | 8.3425 | 8.34250 | 634.03 | 10.64 | 644.67 | 644.67 | GRADED | 644.6700000000000000 | PASS | 644.6700000000000000 | PASS | 0.0000000000000000 | AGREE | 644.66 | 0.0100000000000000 | 0.0100000000000000 |
| SUP-MIDPOINT-01 | supplemental | PRICED | AAC |  | 0.123445 | 0.12344 | 123.44 | 10.64 | 134.08 | 134.08 | GRADED | 134.0800000000000000 | PASS | 134.0800000000000000 | PASS | 0.0000000000000000 | AGREE | 134.07 | 0.0100000000000000 | 0.0100000000000000 |
| SUP-ZERO-QTY-01 | supplemental | OPEN_NONPOSITIVE_QTY |  |  |  |  |  | 10.64 |  |  | OBSERVED |  | OBSERVED |  | OBSERVED |  | AGREE |  |  |  |
| SUP-ZERO-QTY-01#mechanical-formula | supplemental | PRICED | SUPPLIED |  | 0.2845 | 0.28450 | 0 | 10.64 | 10.64 | 10.64 | OBSERVED | 10.6400000000000000 | OBSERVED | 10.6400000000000000 | OBSERVED | 0.0000000000000000 | AGREE | 10.64 | 0.0000000000000000 | 0.0000000000000000 |
| V-01 | original | PRICED | AAC |  | 4.1523 | 4.15230 | 124.569 | 10.64 | 135.209 | 135.20 | GRADED | 135.2000000000000000 | PASS | 135.2000000000000000 | PASS | 0.0000000000000000 | AGREE | 135.2 | 0.0000000000000000 | 0.0000000000000000 |
| V-02 | original | PRICED | AAC |  | 0.2845 | 0.28450 | 25.605 | 10.64 | 36.245 | 36.24 | GRADED | 36.2400000000000000 | PASS | 36.2400000000000000 | PASS | 0.0000000000000000 | AGREE | 36.24 | 0.0000000000000000 | 0.0000000000000000 |
| V-03 | original | PRICED | FUL |  | 0.192 | 0.19200 | 17.28 | 10.64 | 27.92 | 27.92 | GRADED | 27.9200000000000000 | PASS | 27.9200000000000000 | PASS | 0.0000000000000000 | AGREE | 27.92 | 0.0000000000000000 | 0.0000000000000000 |
| V-04 | original | PRICED | TIE(AAC=FUL) |  | 0.25 | 0.25000 | 15 | 10.64 | 25.64 | 25.64 | GRADED | 25.6400000000000000 | PASS | 25.6400000000000000 | PASS | 0.0000000000000000 | AGREE | 25.64 | 0.0000000000000000 | 0.0000000000000000 |
| V-05 | original | PRICED | GWAC | 1.485 | 1.485 | 1.48500 | 44.55 | 10.64 | 55.19 | 55.19 | GRADED | 55.1900000000000000 | PASS | 55.1900000000000000 | PASS | 0.0000000000000000 | AGREE | 55.19 | 0.0000000000000000 | 0.0000000000000000 |
| V-06 | original | PRICED | BWAC | 29.74466 | 28.5548736 | 28.55487 | 856.6461 | 10.64 | 867.2861 | 867.28 | GRADED | 867.2800000000000000 | PASS | 867.2800000000000000 | PASS | 0.0000000000000000 | AGREE | 867.28 | 0.0000000000000000 | 0.0000000000000000 |
| V-07 | original | PRICED | FUL | 0.249 | 0.185 | 0.18500 | 18.5 | 10.64 | 29.14 | 29.14 | GRADED | 29.1400000000000000 | PASS | 29.1400000000000000 | PASS | 0.0000000000000000 | AGREE | 29.14 | 0.0000000000000000 | 0.0000000000000000 |
| V-08 | original | PRICED | TIE(GWAC=FUL) | 0.249 | 0.249 | 0.24900 | 24.9 | 10.64 | 35.54 | 35.54 | GRADED | 35.5400000000000000 | PASS | 35.5400000000000000 | PASS | 0.0000000000000000 | AGREE | 35.54 | 0.0000000000000000 | 0.0000000000000000 |
| V-09 | original | PRICED | BWAC | 7.5 | 7.2 | 7.20000 | 432 | 10.64 | 442.64 | 442.64 | GRADED | 442.6400000000000000 | PASS | 442.6400000000000000 | PASS | 0.0000000000000000 | AGREE | 442.64 | 0.0000000000000000 | 0.0000000000000000 |
| V-10 | original | OPEN_BLANK_CLASSIFICATION |  | 0.6 |  |  |  | 10.64 |  |  | OBSERVED |  | OBSERVED |  | OBSERVED |  | AGREE |  |  |  |
| V-10#historical-brand-default | original | PRICED | BWAC | 0.6 | 0.576 | 0.57600 | 57.6 | 10.64 | 68.24 | 68.24 | OBSERVED | 68.2400000000000000 | OBSERVED | 68.2400000000000000 | OBSERVED | 0.0000000000000000 | AGREE | 68.23 | 0.0100000000000000 | 0.0100000000000000 |
| V-10#proposed-fallback-claim-flag | original | PRICED | GWAC | 0.6 | 0.6 | 0.60000 | 60 | 10.64 | 70.64 | 70.64 | OBSERVED | 70.6400000000000000 | OBSERVED | 70.6400000000000000 | OBSERVED | 0.0000000000000000 | AGREE | 70.64 | 0.0000000000000000 | 0.0000000000000000 |
| V-11 | original | PRICED | GWAC |  | 1.2 | 1.20000 | 108 | 10.64 | 118.64 | 118.64 | GRADED | 118.6400000000000000 | PASS | 118.6400000000000000 | PASS | 0.0000000000000000 | AGREE | 118.64 | 0.0000000000000000 | 0.0000000000000000 |
| V-12 | original | PRICED | AAC |  | 0.2845 | 0.28450 | 25.605 | 10.64 | 36.245 | 36.24 | GRADED | 36.2400000000000000 | PASS | 36.2400000000000000 | PASS | 0.0000000000000000 | AGREE | 36.24 | 0.0000000000000000 | 0.0000000000000000 |
| V-13 | original | SUBTRACTION_ONLY |  |  |  |  |  |  |  |  | NOT-APPLICABLE |  | NOT-APPLICABLE |  | NOT-APPLICABLE |  | AGREE |  |  |  |
| V-13b | original | SUBTRACTION_ONLY |  |  |  |  |  |  |  |  | NOT-APPLICABLE |  | NOT-APPLICABLE |  | NOT-APPLICABLE |  | AGREE |  |  |  |
| V-14 | original | OPEN_NONPOSITIVE_QTY |  |  |  |  |  | 10.64 |  |  | OBSERVED |  | OBSERVED |  | OBSERVED |  | AGREE |  |  |  |
| V-14#mechanical-formula | original | PRICED | SUPPLIED |  | 0.2845 | 0.28450 | -25.605 | 10.64 | -14.965 | -14.97 | OBSERVED | -14.9700000000000000 | OBSERVED | -14.9700000000000000 | OBSERVED | 0.0000000000000000 | AGREE | -14.97 | 0.0000000000000000 | 0.0000000000000000 |
| V-15 | original | TAKE_ACTION |  |  |  |  |  | 10.64 |  | 0.00 | OBSERVED |  | OBSERVED |  | OBSERVED |  | AGREE | 0 |  |  |
| V-16a | original | PRICED | SUPPLIED |  | 0.1522224 | 0.15222 | 13.6998 | 10.64 | 24.3398 | 24.33 | GRADED | 24.3300000000000000 | PASS | 24.3300000000000000 | PASS | 0.0000000000000000 | AGREE | 24.33 | 0.0000000000000000 | 0.0000000000000000 |
| V-16b | original | PRICED | SUPPLIED |  | 0.1232246 | 0.12322 | 11.0898 | 10.64 | 21.7298 | 21.72 | GRADED | 21.7200000000000000 | PASS | 21.7200000000000000 | PASS | 0.0000000000000000 | AGREE | 21.72 | 0.0000000000000000 | 0.0000000000000000 |
| V-16c | original | PRICED | SUPPLIED |  | 0.086888 | 0.08689 | 7.8201 | 10.64 | 18.4601 | 18.46 | GRADED | 18.4600000000000000 | PASS | 18.4600000000000000 | PASS | 0.0000000000000000 | AGREE | 18.46 | 0.0000000000000000 | 0.0000000000000000 |
| V-17 | original | PRICED | SUPPLIED |  | 0.07 | 0.07000 | 0.21 | 10.64 | 10.85 | 10.85 | GRADED | 10.8500000000000000 | PASS | 10.8500000000000000 | PASS | 0.0000000000000000 | AGREE | 10.85 | 0.0000000000000000 | 0.0000000000000000 |
| V-18 | original | MATCH | 4146 |  |  |  |  |  |  |  |  |  |  |  |  |  | AGREE |  |  |  |
| V-18-CONTAM | original | NO_MATCH | '004146 |  |  |  |  |  |  |  |  |  |  |  |  |  | AGREE |  |  |  |
| V-18-CONTAM#proposed-normalizer | original | MATCH | 4146 |  |  |  |  |  |  |  |  |  |  |  |  |  | AGREE |  |  |  |
| V-19 | original | NOT_APPLICABLE |  |  |  |  |  |  |  |  | NOT-APPLICABLE |  | NOT-APPLICABLE |  | NOT-APPLICABLE |  | AGREE |  |  |  |
| V-20 | original | NOT_APPLICABLE |  |  |  |  |  |  |  |  | NOT-APPLICABLE |  | NOT-APPLICABLE |  | NOT-APPLICABLE |  | AGREE |  |  |  |
| V-21 | original | PRICED | AAC |  | 0.2845 | 0.28450 | 25.605 | 10.64 | 36.245 | 36.24 | GRADED | 36.2400000000000000 | PASS | 36.2400000000000000 | PASS | 0.0000000000000000 | AGREE | 36.24 | 0.0000000000000000 | 0.0000000000000000 |

### Owed

| case | paid operand | fixture owed | grade mode | row owed | row vs fixture | set owed | set vs fixture | row - set | float8 owed | row - float8 | set - float8 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S-01#uc-fee-on-uc | 30.00 | 10.64 | OBSERVED | 10.6400000000000000 | OBSERVED | 10.6400000000000000 | OBSERVED | 0.0000000000000000 | 10.64 | 0.0000000000000000 | 0.0000000000000000 |
| S-01#uc-statute | 30.00 | 5.00 | OBSERVED | 5.00 | OBSERVED | 5.00 | OBSERVED | 0.00 | 5 | 0.00 | 0.00 |
| S-02 | 20.00 | 6.70 | GRADED | 6.7000000000000000 | PASS | 6.7000000000000000 | PASS | 0.0000000000000000 | 6.7 | 0.0000000000000000 | 0.0000000000000000 |
| S-03#rate-0.02977 | 3.99 |  | OBSERVED | 9.3200000000000000 | OBSERVED | 9.3200000000000000 | OBSERVED | 0.0000000000000000 | 9.32 | 0.0000000000000000 | 0.0000000000000000 |
| S-03#rate-0.02978 | 3.99 | 9.33 | OBSERVED | 9.3300000000000000 | OBSERVED | 9.3300000000000000 | OBSERVED | 0.0000000000000000 | 9.33 | 0.0000000000000000 | 0.0000000000000000 |
| S-03#rate-0.02979 | 3.99 | 9.33 | OBSERVED | 9.3300000000000000 | OBSERVED | 9.3300000000000000 | OBSERVED | 0.0000000000000000 | 9.33 | 0.0000000000000000 | 0.0000000000000000 |
| S-03#rate-0.0298 | 3.99 | 9.33 | OBSERVED | 9.3300000000000000 | OBSERVED | 9.3300000000000000 | OBSERVED | 0.0000000000000000 | 9.33 | 0.0000000000000000 | 0.0000000000000000 |
| V-01 | 118.00 | 17.20 | GRADED | 17.2000000000000000 | PASS | 17.2000000000000000 | PASS | 0.0000000000000000 | 17.2 | 0.0000000000000000 | 0.0000000000000000 |
| V-03 | 25.00 | 2.92 | GRADED | 2.9200000000000000 | PASS | 2.9200000000000000 | PASS | 0.0000000000000000 | 2.92 | 0.0000000000000000 | 0.0000000000000000 |
| V-05 | 50.00 | 5.19 | GRADED | 5.1900000000000000 | PASS | 5.1900000000000000 | PASS | 0.0000000000000000 | 5.19 | 0.0000000000000000 | 0.0000000000000000 |
| V-06 | 800.00 | 67.28 | GRADED | 67.2800000000000000 | PASS | 67.2800000000000000 | PASS | 0.0000000000000000 | 67.28 | 0.0000000000000000 | 0.0000000000000000 |
| V-07 | 26.00 | 3.14 | GRADED | 3.1400000000000000 | PASS | 3.1400000000000000 | PASS | 0.0000000000000000 | 3.14 | 0.0000000000000000 | 0.0000000000000000 |
| V-09 | 430.00 |  | OBSERVED | 12.6400000000000000 | OBSERVED | 12.6400000000000000 | OBSERVED | 0.0000000000000000 | 12.64 | 0.0000000000000000 | 0.0000000000000000 |
| V-11 | 100.00 | 18.64 | GRADED | 18.6400000000000000 | PASS | 18.6400000000000000 | PASS | 0.0000000000000000 | 18.64 | 0.0000000000000000 | 0.0000000000000000 |
| V-12 | 22.10 | 14.14 | GRADED | 14.1400000000000000 | PASS | 14.1400000000000000 | PASS | 0.0000000000000000 | 14.14 | 0.0000000000000000 | 0.0000000000000000 |
| V-13 | 27.10 | 9.14 | GRADED | 9.14 | PASS | 9.14 | PASS | 0.00 | 9.14 | 0.00 | 0.00 |
| V-13b | 40.00 | -3.76 | GRADED | -3.76 | PASS | -3.76 | PASS | 0.00 | -3.76 | 0.00 | 0.00 |
| V-14#mechanical-formula | -22.10 | 7.13 | OBSERVED | 7.1300000000000000 | OBSERVED | 7.1300000000000000 | OBSERVED | 0.0000000000000000 | 7.13 | 0.0000000000000000 | 0.0000000000000000 |
| V-15 | 45.00 | 0.00 | OBSERVED |  | OBSERVED |  | OBSERVED |  | -45 |  |  |
| V-21 | 25.00 | 11.24 | GRADED | 11.2400000000000000 | PASS | 11.2400000000000000 | PASS | 0.0000000000000000 | 11.24 | 0.0000000000000000 | 0.0000000000000000 |

### float8 intermediates (diagnostic, never graded)

| case | f8 WAC unit | f8 raw rate | f8 rate | f8 qty x rate | f8 (base+fee)x100 | f8 expected | NUMERIC before floor | NUMERIC expected |
|---|---|---|---|---|---|---|---|---|
| S-01#uc-fee-on-uc |  | 1 | 1 | 30 | 4064 | 40.64 | 40.64 | 40.6400000000000000 |
| S-01#uc-statute |  | 1 | 1 | 30 | 4064 | 35 | 40.64 | 35.00 |
| S-02 |  | 0.378 | 0.378 | 16.065 | 2670.5 | 26.7 | 26.705 | 26.7000000000000000 |
| S-03#rate-0.02977 |  | 0.02977 | 0.02977 | 2.6793 | 1331.93 | 13.31 | 13.3193 | 13.3100000000000000 |
| S-03#rate-0.02978 |  | 0.02978 | 0.02978 | 2.6802 | 1332.02 | 13.32 | 13.3202 | 13.3200000000000000 |
| S-03#rate-0.02979 |  | 0.02979 | 0.02979 | 2.6811000000000003 | 1332.1100000000001 | 13.32 | 13.3211 | 13.3200000000000000 |
| S-03#rate-0.0298 |  | 0.0298 | 0.0298 | 2.682 | 1332.2 | 13.32 | 13.322 | 13.3200000000000000 |
| SUP-DIVERGENCE-01 |  | 8.3425 | 8.3425 | 634.03 | 64466.99999999999 | 644.66 | 644.67 | 644.6700000000000000 |
| SUP-MIDPOINT-01 |  | 0.123445 | 0.12344 | 123.44 | 13407.999999999998 | 134.07 | 134.08 | 134.0800000000000000 |
| SUP-ZERO-QTY-01#mechanical-formula |  | 0.2845 | 0.2845 | 0 | 1064 | 10.64 | 10.64 | 10.6400000000000000 |
| V-01 |  | 4.1523 | 4.1523 | 124.56900000000002 | 13520.9 | 135.2 | 135.209 | 135.2000000000000000 |
| V-02 |  | 0.2845 | 0.2845 | 25.604999999999997 | 3624.4999999999995 | 36.24 | 36.245 | 36.2400000000000000 |
| V-03 |  | 0.192 | 0.192 | 17.28 | 2792 | 27.92 | 27.92 | 27.9200000000000000 |
| V-04 |  | 0.25 | 0.25 | 15 | 2564 | 25.64 | 25.64 | 25.6400000000000000 |
| V-05 | 1.485 | 1.485 | 1.485 | 44.550000000000004 | 5519.000000000001 | 55.19 | 55.19 | 55.1900000000000000 |
| V-06 | 29.74466 | 28.554873599999997 | 28.55487 | 856.6461 | 86728.61 | 867.28 | 867.2861 | 867.2800000000000000 |
| V-07 | 0.249 | 0.185 | 0.185 | 18.5 | 2914 | 29.14 | 29.14 | 29.1400000000000000 |
| V-08 | 0.249 | 0.249 | 0.249 | 24.9 | 3554 | 35.54 | 35.54 | 35.5400000000000000 |
| V-09 | 7.5 | 7.199999999999999 | 7.2 | 432 | 44264 | 442.64 | 442.64 | 442.6400000000000000 |
| V-10#historical-brand-default | 0.6 | 0.576 | 0.576 | 57.599999999999994 | 6823.999999999999 | 68.23 | 68.24 | 68.2400000000000000 |
| V-10#proposed-fallback-claim-flag | 0.6 | 0.6 | 0.6 | 60 | 7064 | 70.64 | 70.64 | 70.6400000000000000 |
| V-11 |  | 1.2 | 1.2 | 108 | 11864 | 118.64 | 118.64 | 118.6400000000000000 |
| V-12 |  | 0.2845 | 0.2845 | 25.604999999999997 | 3624.4999999999995 | 36.24 | 36.245 | 36.2400000000000000 |
| V-14#mechanical-formula |  | 0.2845 | 0.2845 | -25.604999999999997 | -1496.4999999999995 | -14.97 | -14.965 | -14.9700000000000000 |
| V-15 |  | 0 | 0 | 0 | 1064 | 0 |  |  |
| V-16a |  | 0.1522224 | 0.15222 | 13.6998 | 2433.98 | 24.33 | 24.3398 | 24.3300000000000000 |
| V-16b |  | 0.1232246 | 0.12322 | 11.0898 | 2172.98 | 21.72 | 21.7298 | 21.7200000000000000 |
| V-16c |  | 0.086888 | 0.08689 | 7.820099999999999 | 1846.01 | 18.46 | 18.4601 | 18.4600000000000000 |
| V-17 |  | 0.07 | 0.07 | 0.21000000000000002 | 1085.0000000000002 | 10.85 | 10.85 | 10.8500000000000000 |
| V-21 |  | 0.2845 | 0.2845 | 25.604999999999997 | 3624.4999999999995 | 36.24 | 36.245 | 36.2400000000000000 |

### NUMERIC versus float8 — nonzero differences

| case_id | row_expected | set_expected | f8_expected | row_minus_float8_expected | row_owed | f8_owed | row_minus_float8_owed | f8_rate | f8_base | f8_scaled_pre_floor | row_amount_before_floor |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SUP-DIVERGENCE-01 | 644.6700000000000000 | 644.6700000000000000 | 644.66 | 0.0100000000000000 |  |  |  | 8.3425 | 634.03 | 64466.99999999999 | 644.67 |
| SUP-MIDPOINT-01 | 134.0800000000000000 | 134.0800000000000000 | 134.07 | 0.0100000000000000 |  |  |  | 0.12344 | 123.44 | 13407.999999999998 | 134.08 |
| V-10#historical-brand-default | 68.2400000000000000 | 68.2400000000000000 | 68.23 | 0.0100000000000000 |  |  |  | 0.576 | 57.599999999999994 | 6823.999999999999 | 68.24 |
| V-15 |  |  | 0 |  |  | -45 |  | 0 | 0 | 1064 |  |

### Rounding-mode and precision diagnostics (not graded)

| case | raw rate | half-even rate | expected (half-even) | expected if built-in round (half away) | expected if rate not rounded |
|---|---|---|---|---|---|
| S-02 | 0.378 | 0.37800 | 26.7000000000000000 | 26.7000000000000000 | 26.7000000000000000 |
| S-03#rate-0.02977 | 0.02977 | 0.02977 | 13.3100000000000000 | 13.3100000000000000 | 13.3100000000000000 |
| S-03#rate-0.02978 | 0.02978 | 0.02978 | 13.3200000000000000 | 13.3200000000000000 | 13.3200000000000000 |
| S-03#rate-0.02979 | 0.02979 | 0.02979 | 13.3200000000000000 | 13.3200000000000000 | 13.3200000000000000 |
| S-03#rate-0.0298 | 0.0298 | 0.02980 | 13.3200000000000000 | 13.3200000000000000 | 13.3200000000000000 |
| SUP-DIVERGENCE-01 | 8.3425 | 8.34250 | 644.6700000000000000 | 644.6700000000000000 | 644.6700000000000000 |
| SUP-MIDPOINT-01 | 0.123445 | 0.12344 | 134.0800000000000000 | 134.0900000000000000 | 134.0800000000000000 |
| V-01 | 4.1523 | 4.15230 | 135.2000000000000000 | 135.2000000000000000 | 135.2000000000000000 |
| V-02 | 0.2845 | 0.28450 | 36.2400000000000000 | 36.2400000000000000 | 36.2400000000000000 |
| V-03 | 0.192 | 0.19200 | 27.9200000000000000 | 27.9200000000000000 | 27.9200000000000000 |
| V-04 | 0.25 | 0.25000 | 25.6400000000000000 | 25.6400000000000000 | 25.6400000000000000 |
| V-05 | 1.485 | 1.48500 | 55.1900000000000000 | 55.1900000000000000 | 55.1900000000000000 |
| V-06 | 28.5548736 | 28.55487 | 867.2800000000000000 | 867.2800000000000000 | 867.2800000000000000 |
| V-07 | 0.185 | 0.18500 | 29.1400000000000000 | 29.1400000000000000 | 29.1400000000000000 |
| V-08 | 0.249 | 0.24900 | 35.5400000000000000 | 35.5400000000000000 | 35.5400000000000000 |
| V-09 | 7.2 | 7.20000 | 442.6400000000000000 | 442.6400000000000000 | 442.6400000000000000 |
| V-11 | 1.2 | 1.20000 | 118.6400000000000000 | 118.6400000000000000 | 118.6400000000000000 |
| V-12 | 0.2845 | 0.28450 | 36.2400000000000000 | 36.2400000000000000 | 36.2400000000000000 |
| V-16a | 0.1522224 | 0.15222 | 24.3300000000000000 | 24.3300000000000000 | 24.3400000000000000 |
| V-16b | 0.1232246 | 0.12322 | 21.7200000000000000 | 21.7200000000000000 | 21.7300000000000000 |
| V-16c | 0.086888 | 0.08689 | 18.4600000000000000 | 18.4600000000000000 | 18.4500000000000000 |
| V-17 | 0.07 | 0.07000 | 10.8500000000000000 | 10.8500000000000000 | 10.8500000000000000 |
| V-21 | 0.2845 | 0.28450 | 36.2400000000000000 | 36.2400000000000000 | 36.2400000000000000 |

## Non-arithmetic and open-scenario notes

| case | kind | declared scenario assumption | open topics | N/A reason | note |
|---|---|---|---|---|---|
| S-01#uc-fee-on-uc | priced | uc_fee_on_uc | U&C fee leg |  | observation scenario only; fee on the U&C leg is open |
| S-01#uc-statute | priced | uc_statute | U&C fee leg |  | observation scenario only; fee on the U&C leg is open |
| S-03#rate-0.02977 | priced |  | display precision |  | informational; displayed 2 dp rate is not an input |
| S-03#rate-0.02978 | priced |  | display precision |  | informational |
| S-03#rate-0.02979 | priced |  | display precision |  | informational |
| S-03#rate-0.0298 | priced |  | display precision |  | informational |
| SUP-ZERO-QTY-01 | priced |  | negative/zero quantity |  | inputs invented for the probe; negative/zero quantity rule is open |
| SUP-ZERO-QTY-01#mechanical-formula | priced | mechanical_nonpositive_qty | negative/zero quantity |  | observation scenario only |
| V-02 | priced |  | definition of paid |  | total_paid and payment both supplied and no owed figure in the ledger row: no paid operand set (owed continues in V-13) |
| V-04 | priced |  | tie label |  | desktop label on tie was FUL; label not ruled |
| V-08 | priced |  | tie label |  | desktop Path A label FUL and Path B label GWAC; label not ruled |
| V-10 | priced |  | blank-indicator fallback |  | blank-indicator fallback is open; this row applies none |
| V-10#historical-brand-default | priced | blank_default_brand | blank-indicator fallback |  | superseded desktop behaviour kept as history: 68.24 as written in MATH_SPEC-07, 68.23 in binary64 |
| V-10#proposed-fallback-claim-flag | priced | blank_fallback_claim_flag | blank-indicator fallback |  | observation scenario only; proposal not approved |
| V-14 | priced |  | negative/zero quantity |  | negative/zero quantity rule is open; this row applies none |
| V-14#mechanical-formula | priced | mechanical_nonpositive_qty | negative/zero quantity |  | observation scenario only; reproduces the extracted desktop arithmetic |
| V-15 | priced |  | NULL versus 0 representation |  | NULL-versus-0 representation is open |
| V-18 | bin_probe |  | key format proposal |  | minimal synthetic probe; key representation is a proposal |
| V-18-CONTAM | bin_probe |  | apostrophe normalization proposal |  | no normalizer applied |
| V-18-CONTAM#proposed-normalizer | bin_probe | bin_strip_nondigits | apostrophe normalization proposal |  | observation scenario only; proposal not approved |
| V-19 | non_arithmetic |  | cash override | no arithmetic; payer classification is outside this proof. Extracted: blank insurance text demotes a BIN+PCN match to Cash. Proposed: a valid match wins. Open; owner Director/Coach |  |
| V-20 | non_arithmetic |  | Medicare reference source | no arithmetic; the ledger records no money change. Medicare reference source and classification are outside this proof |  |

## WAC truncation cross-check

| case_id | wac_package | denom | quotient | remainder | row_value | set_value | ok |
|---|---|---|---|---|---|---|---|
| V-05 | 148.50 | 100 | 148500.0000000000000000 | 0.0000000000000000 | 1.4850000000000000 | 1.4850000000000000 | t |
| V-06 | 892.34 | 30 | 2974466.0000000000000000 | 20.0000000000000000 | 29.7446600000000000 | 29.7446600000000000 | t |
| V-07 | 24.90 | 100 | 24900.00000000000000000000 | 0.00000000000000000000 | 0.24900000000000000000 | 0.24900000000000000000 | t |
| V-08 | 24.90 | 100 | 24900.00000000000000000000 | 0.00000000000000000000 | 0.24900000000000000000 | 0.24900000000000000000 | t |
| V-09 | 450 | 60 | 750000.0000000000000000 | 0.0000000000000000 | 7.5000000000000000 | 7.5000000000000000 | t |
| V-10 | 60 | 100 | 60000.00000000000000000000 | 0.00000000000000000000 | 0.60000000000000000000 | 0.60000000000000000000 | t |
| V-10#historical-brand-default | 60 | 100 | 60000.00000000000000000000 | 0.00000000000000000000 | 0.60000000000000000000 | 0.60000000000000000000 | t |
| V-10#proposed-fallback-claim-flag | 60 | 100 | 60000.00000000000000000000 | 0.00000000000000000000 | 0.60000000000000000000 | 0.60000000000000000000 | t |

Findings: see `FINDINGS.md` in the module root.

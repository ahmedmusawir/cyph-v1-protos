# SLICE_RULE — the FUL fixture slice

The slice is cut by `scripts/build_ful_slice.py` from three parent extracts of the private PROTO-FUL-API handoff (#3). The parents are **not** in this package. The script refuses any parent whose SHA-256 differs from the values below.

## Parents (by hash)

| Calc period | Parent file in the #3 handoff | SHA-256 | Rows |
|---|---|---|---|
| 2026-04 | `evidence/raw/ful_api_download_2026_04.csv` | `b0f6711f54685a45ee9e4291ba51e099bf35d739308aeef40d2ebfb9579a41c4` | 19,728 |
| 2026-05 | `evidence/raw/ful_api_download_2026_05.csv` | `f2f510e932c0edb3a3f54a69e570d1e53730f19a0c0e792e34f656fc570a2b8d` | 19,385 |
| 2026-06 | `evidence/raw/ful_api_download_2026_06.csv` | `71e7836427d102a379fd8a75a1c6120f9e016d38e2ebac339d7cac05e6962424` | 18,942 |

These three hashes were reproduced by the QA Executor's independent replay and profiled by the QA Lead in the #3 review ("verified"). The #3 ZIP itself was not on the VM when this slice was cut; the files were read from the PROTO-FUL-API working tree and matched these hashes.

Listing parent: `evidence/meta/ful_listing_table.json` of the #3 handoff, SHA-256 `ba23babcd441f83a016981f25e9c2740c054b173ea2259189a02fea8bf15b92c`. `scripts/build_listing_fixtures.py` copies its March to June 2026 rows unchanged into the three local listing fixtures.

## Rule

"First" always means lowest NDC in plain byte-wise ascending order of the published hyphenated string.

| Rule | Selects | Contract item |
|---|---|---|
| R1 | NDC `00002-3227-30` | named NDC |
| R2 | the first 3 NDCs of each month that begin with `0` | leading-zero NDCs |
| R3 | the first 2 NDCs in April and not in May; the first 2 in May and not in June | disappearance between successive releases |
| R4 | the first 2 NDCs in May and not in April; the first 2 in June and in neither earlier month | later first appearance |
| R5 | the first 2 NDCs present in all three months with three pairwise different rates | changed rate |
| R6 | the first 3 NDCs in May and June whose FUL is equal as a decimal and different as text | equal rate, different published string |
| R7 | for each month, the first 3 NDCs whose FUL has six decimals, a sixth decimal of 5 and an even fifth decimal | exact five-decimal midpoints (9 picks; half-to-even and half-away-from-zero differ on each) |
| R8 | for each month and each unit type present, the first 2 NDCs with that unit | every unit type (CAP, GM, ML, SUP, TAB, TDP) |

The selected set is the union: **33 NDCs**. Each slice file is the parent's header line followed by every parent line of that month whose NDC is selected, in parent order, bytes unchanged. `fixtures/ful_slice/SLICE_SELECTION.csv` lists each NDC with the rules that selected it and its rate in each month.

## Result

| Calc period | Slice file | Rows | SHA-256 |
|---|---|---|---|
| 2026-04 | `ful_slice_2026_04.csv` | 29 | `17956e94d626cb306dec6b52e6ad0f33c718f2966c3ec4a8849471478533671d` |
| 2026-05 | `ful_slice_2026_05.csv` | 29 | `853cacbe6876be6f64aba9c0b89b16a17161e00aee81cea185b0e1369ec818f1` |
| 2026-06 | `ful_slice_2026_06.csv` | 29 | `b5a21a53d2946a8f430bca74c5e74d813ea301839f695b8aeae24b888749b795` |

All three slices happen to have 29 rows. That is a property of the rule on these parents, not a design choice, and it is used as the "equal row counts, different content" case.

Also written by the script: `ful_slice_2026_05_TAMPERED.csv` (SHA-256 `f3f139696ba31602fcbb711e806ac3d98a311559e0d257cd0f0606005bf9201f`), the May slice with the rate of `00002-3227-30` replaced by the invented value `9.999999`. It is test input for "different bytes under an existing identity" and is not CMS data.

All fixture hashes are in `fixtures/FIXTURES_SHA256.txt` (35 files; 34 in the candidate, plus `expected/release_invariants.csv` added by RW-1; `expected/assertions.csv` gained 7 rows).

## Reproduce

With the three parent files in one directory:

```
python3 -I scripts/build_ful_slice.py /path/to/parents /tmp/slice_check
diff -r /tmp/slice_check fixtures/ful_slice
bash scripts/verify_offline.sh /path/to/parents      # does the same as step 6
```

The engineer ran this on 2026-12-07: the slice is reproduced byte for byte.

# Fixtures

| Directory | What | Real or synthetic |
|---|---|---|
| `ful_slice/` | Three FUL slice files, the selection table, the manifest and one tampered May file | **Real CMS FUL rows** cut from the #3 parent extracts by `SLICE_RULE.md`. The tampered file carries one invented rate. Private ZIP only |
| `listing/ful_listing_through_2026_0[456].json` | Local listing fixtures: publication dates for March to June 2026 | Rows copied unchanged from the official listing table saved in the #3 handoff |
| `listing/http_403_forbidden.html` | Body used with a simulated HTTP 403 | **Synthetic.** Not a saved response |
| `listing/synthetic_*_listing.json` | Publication dates for the synthetic AAC and WAC releases | **Synthetic.** Invented dates |
| `synthetic/aac_synthetic_*.csv`, `synthetic/wac_synthetic_*.csv` | Three AAC and three WAC releases on different dates | **Synthetic.** Invented NDCs (labelers `99999` and `00009`), names, units and prices. Not AAC or WAC data. `wac_synthetic_2026_07.csv` is a byte copy of the June file on purpose |
| `rejects/r01…r08` | Eight files that must be rejected as a whole | **Synthetic.** FUL-shaped, invented content |
| `expected/` | Expected results, written by hand before the first run. RW-1 added 7 rows to `assertions.csv` (A32–A38) and the file `release_invariants.csv` (9 rows); nothing else changed | `lookups.csv` quotes published FUL rates taken from `SLICE_SELECTION.csv`; the hashes in `releases.csv` were taken with `sha256sum` |
| `FIXTURES_SHA256.txt` | SHA-256 of every fixture file | |

No pharmacy file, claim, patient data or real AAC/WAC record is here.
